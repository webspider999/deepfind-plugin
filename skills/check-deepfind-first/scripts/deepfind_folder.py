#!/usr/bin/env python3
"""Keeps a project's deepfind/ folder in order: numbers the plans, names the drafts, finds everything, notices damage.

    deepfind_folder.py start <file.json>                      plan, records and map in one call, for a one-line request
    deepfind_folder.py new-plan "<question>" <short-slug>     make the next plan's folder; prints its path
    deepfind_folder.py new-draft <plan number> <short-slug>   prints the file path for a new failed attempt
    deepfind_folder.py bring-in <plan number> <file.json>     a draft from another chat, a file or a doc, so its card can be shown
    deepfind_folder.py set-map <plan number> <file.json>      put the plan's map and next experiment in its folder
    deepfind_folder.py records <plan number> <file.json>      note the records used and rejected for the plan in from-deepfind.md
    deepfind_folder.py drop <plan number> <file.json>         log an idea that a DeepFind record rules out
    deepfind_folder.py answer <plan number> <run|change|reject> [note]   what the person answered in the chat
    deepfind_folder.py finish <plan number>                   the person is done with this plan
    deepfind_folder.py keep-notes <file>                      keep notes the person gave in the chat; prints their notes ID
    deepfind_folder.py found <notes ID> <file.json>           the failed attempts found in notes the person gave
    deepfind_folder.py answers                                what the person answered or gave you in the cards
    deepfind_folder.py list                                   every plan and failed attempt this project can use
    deepfind_folder.py check                                  say what is missing, renamed, out of place or unreadable
    deepfind_folder.py use-project <path>                     bring in an earlier project's failed attempts, all plans
    deepfind_folder.py deposited <draft ID> <DeepFind ID> <version>   note that a draft was submitted

Add --root <folder> to say where the project is; otherwise its git repository's top folder, or the current folder.
It never deletes, renames or renumbers anything, and sends nothing anywhere. Standard library only."""
import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLAN = re.compile(r"^plan-(\d{3,})-([a-z0-9]+(?:-[a-z0-9]+)*)$")
DRAFT = re.compile(r"^(DRAFT-\d{8}-[0-9a-f]{6})-[a-z0-9]+(?:-[a-z0-9]+)*\.json$")
DRAFT_ID = re.compile(r"^DRAFT-\d{8}-[0-9a-f]{6}$")
FILES = {
    "plan.md": "# Plan {n:03d}: {q}\n\nState: open\n\n" + "<!-- map: the script writes this part from map.json -->\n## Map\n\nNo routes yet.\n<!-- end of map -->\n\n## Notes\n",
    "from-deepfind.md": "# Records for plan {n:03d}\n\nEach line: ID, link, used or rejected, why for this plan, date last read.\n\n"
                        "## Used\n\n## Rejected\n\n## From this project's other plans\n\n## From earlier projects\n",
    "dropped.md": "# Ideas dropped in plan {n:03d}, before running\n"}


DF = re.compile(r"^DF(?!9)\d{12}$")
STATES = {"met": "Met its bar", "check_done": "Fact-finding, not an attempt", "open": "Open (your AI's judgement)", "unexplored": "Unexplored", "tried": "Tried, not settled",
          "ruled_out": "Ruled out, as tested"}
KNOWN = {"reported": "Already reported by others", "not_found": "No earlier report found in a quick search", "not_checked": "Not checked against published work"}
MARK = re.compile(r"<!-- map: .*?-->\n.*?<!-- end of map -->", re.S)
CALLS = {"counts_against_claim": ("yes", "unclear", "no"),
         "failure_type": ("null_result", "opposite_result", "failed_replication", "failed_reproduction", "stopped_early", "method_dead_end", "abandoned"),
         "failure_layer": ("implementation", "communication", "method", "hypothesis", "measurement"),
         "transferability": ("broad", "setup_bound", "sample_bound", "unknown")}


class Problem(Exception):
    pass


def known_words(r):
    """what a met route's line says about earlier work; a map from before 0.2.6 says nothing, so it was not checked"""
    just = f" Only just: {r['only_just']}" if r.get("only_just") else ""
    if r["state"] != "met" or "known" not in r: return just
    k = r["known"]; return just + f" {KNOWN[k['status']]}: {k['note']}" + (f" ({k['link']})" if k["link"] else "")


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def slug(t):
    s = "-".join(re.findall(r"[a-z0-9]+", t.lower()))[:50].strip("-")
    if not s: raise Problem("the short name needs at least one letter or number")
    return s


def save(path, obj):
    """whole or not at all, so a stopped session never leaves half a file"""
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix="." + path.name)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def load(path):
    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Problem(f"{path} cannot be read: {e}")
    if not isinstance(d, dict): raise Problem(f"{path} is not what it should be")
    return d


def find_root(given):
    if given: return Path(given).resolve()
    try:
        r = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip(): return Path(r.stdout.strip()).resolve()
    except OSError:
        pass
    return Path.cwd().resolve()


def content(path):
    """a draft's content, however it is laid out in the file; which calls the person ticked is not part of it"""
    d = load(path)
    if isinstance(d.get("draft"), dict): d["draft"] = {k: v for k, v in d["draft"].items() if k == "why"}
    return hashlib.sha256(json.dumps(d, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def text(d, key, where, need=True, most=2000):
    v = d.get(key, "")
    if not isinstance(v, str) or len(v) > most: raise Problem(f"{where}: {key} must be text, {most} characters at most")
    v = " ".join(v.split())
    if need and not v: raise Problem(f"{where}: {key} is missing")
    if "<!--" in v or "-->" in v: raise Problem(f"{where}: {key} may not hold <!-- or -->")
    return v


@contextlib.contextmanager
def only_one(top):
    """One session changes the folder at a time. The system lets go of the lock when a session ends, however it ends."""
    top.mkdir(parents=True, exist_ok=True)
    f = open(top / ".lock", "a+b")
    try:
        end = time.monotonic() + 60
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except (BlockingIOError, PermissionError):
                if time.monotonic() > end: raise Problem("another session is changing this folder; nothing was changed. Try again.")
                time.sleep(0.02)
        yield
    finally:
        f.close()


ANSWERS = {"run": "Run it", "change": "Change it", "reject": "Not this one"}
NOTES = re.compile(r"^NOTES-\d{8}-[0-9a-f]{6}$")


def said(d):
    """what a failed attempt says, field by field, to tell what the person changed in it"""
    part = lambda k, q="description": (d.get(k) or {}).get(q) or ""; out = part("outcome"); m = re.search(r"^Failure layer: *(.*)$", out, re.M)
    return {"counts_against_claim": d.get("counts_against_claim") or "", "failure_type": d.get("failure_type") or "", "failure_layer": m[1].strip() if m else "",
            "transferability": part("transferability", "scope"), "the one-line summary": d.get("summary") or "", "the claim": d.get("claim") or "",
            "what it was tested on": part("tested_on"), "the method": part("method"), "the outcome": re.sub(r"^Failure layer:.*$", "", out, flags=re.M)}


class Folder:
    def __init__(self, root):
        self.top = root / "deepfind"; self.plans_dir = self.top / "plans"; self.file = self.top / "project.json"

    def project(self, make=False):
        if self.file.exists(): return load(self.file)
        if self.plans_dir.exists() and any(self.plans_dir.iterdir()):
            raise Problem(f"{self.file} is missing but there are plans. Restore it (git history has it if it was committed); "
                          "nothing was changed.")
        if not make: raise Problem(f"no deepfind/ folder in {self.top.parent} yet; new-plan makes it")
        self.plans_dir.mkdir(parents=True, exist_ok=True)
        p = {"project": "PROJECT-" + secrets.token_hex(4), "name": self.top.parent.name, "created": now(), "last_plan": 0}
        save(self.file, p)
        return p

    def plans(self):
        out = []
        for d in sorted(self.plans_dir.iterdir()) if self.plans_dir.exists() else []:
            m = PLAN.match(d.name)
            if m and d.is_dir(): out.append((int(m[1]), d))
        return sorted(out)

    def plan(self, number):
        hit = [d for n, d in self.plans() if n == number]
        if len(hit) != 1: raise Problem(f"there {'is no' if not hit else 'is more than one'} plan {number:03d}")
        return hit[0]

    def new_plan(self, question, name):
        name = slug(name); question = " ".join(question.split())
        if not question: raise Problem("a plan needs its question")
        with only_one(self.top):
            p = self.project(make=True)
            n = max([p["last_plan"]] + [k for k, _ in self.plans()]) + 1
            p["last_plan"] = n; save(self.file, p)      # first, so a number is spent even if this stops halfway
            d = self.plans_dir / f"plan-{n:03d}-{name}"
            new = Path(tempfile.mkdtemp(dir=self.plans_dir, prefix=f".new-{n:03d}-")); os.chmod(new, 0o755)
            (new / "failed-attempts").mkdir()
            (new / "failed-attempts" / ".gitkeep").touch()
            save(new / "plan.json", {"plan": n, "project": p["project"], "question": question, "created": now()})
            for f, t in FILES.items(): save(new / f, t.format(n=n, q=question.replace("{", "(").replace("}", ")")))
            os.rename(new, d)                           # the plan appears whole or not at all
            self.index()
        return d

    def start(self, path):
        """a plan, its records and its map in one call, for a one-line request (27 Dec 2026: these were three calls and a check)"""
        x = load(Path(path))
        if set(x) - {"question", "name", "records", "map"}: raise Problem("start takes only question, name, records and map")
        if not isinstance(x.get("question"), str) or not isinstance(x.get("name"), str): raise Problem("start needs the question and a short name")
        if self.file.exists():
            bad = self.check()
            if bad: raise Problem("nothing was made; the folder has problems, tell the person first:\n" + "\n".join(bad))
        if not isinstance(x.get("map"), dict): raise Problem("start needs the map, with what will count as failure")
        with tempfile.TemporaryDirectory() as t:
            a, b = Path(t) / "records.json", Path(t) / "map.json"
            save(a, {"records": x.get("records") or []}); save(b, x["map"])
            # tried first in a throwaway copy, so a mistake in the file never spends a plan number
            trial = Folder(Path(t))
            if self.top.exists(): shutil.copytree(self.top, trial.top, ignore=shutil.ignore_patterns(".lock"))
            for F in (trial, self):
                d = F.new_plan(x["question"], x["name"]); n = int(PLAN.match(d.name)[1])
                if x.get("records"): F.records(n, a)
                F.set_map(n, b)
        return n, d

    def new_draft(self, number, name):
        d = self.plan(number) / "failed-attempts"; have = {i for i, *_ in self.drafts()}
        while True:
            i = f"DRAFT-{dt.date.today():%Y%m%d}-{secrets.token_hex(3)}"
            if i not in have: self.mark(number, written=i); return i, d / f"{i}-{slug(name)}.json"

    def bring_in(self, number, path):
        """copies a draft written elsewhere into a plan as it stands; one that is here already is not copied twice"""
        x = load(Path(path)); d = self.plan(number)
        if not isinstance(x, dict) or not all(isinstance(x.get(k), str) and x[k].strip() for k in ("summary", "claim")):
            raise Problem("that file is not one failed attempt in DeepFind's format: it needs at least a summary and a claim")
        if x.get("id"): raise Problem(f"that is the record {x['id']}, not a draft: open it with deepfind_get_record")
        m = DRAFT.match(Path(path).name)
        with only_one(self.top):
            for i, f, w in self.drafts():
                if content(f) == content(Path(path)): return i, f, True
                if m and i == m[1]: raise Problem(f"{i} is already in {w} with other words; ask the person which one is right")
            if m: i, f = m[1], d / "failed-attempts" / Path(path).name; self.mark(number, written=i)
            else: i, f = self.new_draft(number, x["claim"])
            save(f, x)
        return i, f, False

    # what the card needs to tell new from old: when each draft was made, when the person last answered, whether they are done
    def marks(self, number):
        f = self.plan(number) / "card.json"
        return {"written": {}, "answered": "", "finished": "", **(load(f) if f.exists() else {})}

    def mark(self, number, written=None, **k):
        x = self.marks(number); t = dt.datetime.now(dt.timezone.utc).isoformat(timespec="microseconds")
        if written: x["written"][written] = t
        for a, on in k.items(): x[a] = t if on else ""
        save(self.plan(number) / "card.json", x)

    def finish(self, number, on=True):
        with only_one(self.top): self.mark(number, finished=on)

    def set_answer(self, number, answer, answered):
        """puts an earlier answer back, or none: undo"""
        d = self.plan(number)
        with only_one(self.top):
            m = self.read_map(d); m["answer"] = answer; self._put_map(d, m)
            save(d / "card.json", {**self.marks(number), "answered": answered})

    def drafts(self):
        """(ID, file, where) for every failed attempt this project can use: its plans first, then earlier projects"""
        out = []
        for n, d in self.plans():
            for f in sorted((d / "failed-attempts").glob("*.json")):
                m = DRAFT.match(f.name)
                if m: out.append((m[1], f, f"plan {n:03d}"))
        for q in sorted((self.top / "earlier-projects").glob("*/")):
            for f in sorted(q.glob("plan-*/*.json")):
                m = DRAFT.match(f.name)
                if m: out.append((m[1], f, f"{q.name}, {f.parent.name}"))
        return out

    def deposits(self):
        f = self.top / "deposits.json"
        return load(f) if f.exists() else {}

    def deposited(self, draft, df, version):
        if not DRAFT_ID.match(draft): raise Problem(f"{draft} is not a draft ID")
        if not re.match(r"^DF\d{12}$", df) or df.startswith("DF9"): raise Problem(f"{df} is not an issued DeepFind ID")
        if not version.isdigit() or int(version) < 1: raise Problem("the version is a number, 1 or more")
        f = [p for i, p, w in self.drafts() if i == draft and w.startswith("plan ")]
        if not f: raise Problem(f"{draft} is not in any plan of this project")
        with only_one(self.top): self._note(draft, df, version, f[0])

    def _note(self, draft, df, version, path):
        all_ = self.deposits()
        for i, x in all_.items():
            if (i == draft) != (x["deepfind_id"] == df): raise Problem(f"{i} is already noted as {x['deepfind_id']}")
        all_[draft] = {"deepfind_id": df, "version": int(version), "content": content(path), "as_deposited": load(path), "noted": now()}
        save(self.top / "deposits.json", all_)

    def state(self, draft, path, where):
        """where a draft stands: here only, on DeepFind, or changed since"""
        if not where.startswith("plan "): return "from an earlier project"
        x = self.deposits().get(draft)
        if not x: return "only here, not on DeepFind"
        s = f"on DeepFind as {x['deepfind_id']}, version {x['version']}"
        return s if content(path) == x["content"] else s + "; CHANGED HERE SINCE: the update is not on DeepFind yet"

    def use_project(self, path):
        other = Folder(Path(path).resolve())
        if other.top.resolve() == self.top.resolve(): raise Problem("that is this project")
        with only_one(self.top):
            q = other.project(); p = self.project(make=True)
            if q["project"] == p["project"]: raise Problem("that is a copy of this project, not another one")
            bad = other.check()
            to = self.top / "earlier-projects" / f"{slug(q['name'])}-{q['project'][-8:]}"; n = 0
            for k, d in other.plans():
                for f in sorted((d / "failed-attempts").glob("DRAFT-*.json")):
                    if not DRAFT.match(f.name): continue
                    content(f); t = to / d.name; t.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, t / f.name); n += 1
            if n: save(to / "from.json", {"project": q["project"], "name": q["name"], "path": str(other.top.parent), "brought_in": now()})
            return n, to, bad

    def ids(self, given, where):
        """IDs a map or a proposal rests on: this project's own drafts, or issued DeepFind records"""
        mine = {i: f for i, f, _ in self.drafts()}
        if not isinstance(given, list): raise Problem(f"{where}: ids must be a list")
        for i in given:
            if isinstance(i, str) and i not in mine and any(i in self.marks(n)["written"] for n, _ in self.plans()):
                raise Problem(f"{where}: {i} has its ID, but its file is not written yet. Start the failure-curator with the path new-draft gave, wait until it has written the draft, then run set-map again")
            if not isinstance(i, str) or not (DF.match(i) or i in mine): raise Problem(f"{where}: {i} is neither a failed attempt of this project nor an issued DeepFind ID")
        return mine

    def read_map(self, d):
        f = d / "map.json"
        return load(f) if f.exists() else {"routes": [], "next": None, "answer": None}

    @staticmethod
    def known(k, w):
        """whether others already reported what a met route found: said before anyone is congratulated on it (26 Dec 2026)"""
        if not isinstance(k, dict) or set(k) - {"status", "note", "link"} or k.get("status") not in KNOWN:
            raise Problem(f"{w}: it met its bar, so say whether that is already published: known is {{status, note, link}}, and status is one of {', '.join(KNOWN)}")
        r = {"status": k["status"], "note": text(k, "note", f"{w}, known", most=400), "link": text(k, "link", f"{w}, known", need=k["status"] == "reported", most=300)}
        if r["link"] and not re.fullmatch(r"https://[^\s\"'<>]+", r["link"]): raise Problem(f"{w}, known: the link is an https address")
        return r

    def records(self, number, path):
        """notes in from-deepfind.md which records this plan used or rejected; a record noted before gets its line replaced"""
        rows = load(Path(path)).get("records"); d = self.plan(number); f = d / "from-deepfind.md"; mine = {i: w for i, _, w in self.drafts()}; new = []
        if not isinstance(rows, list) or not rows: raise Problem('give {"records": [{id, link, decision, why}, ...]}')
        for k, x in enumerate(rows, 1):
            w = f"record {k}"
            if not isinstance(x, dict) or set(x) - {"id", "link", "decision", "why"}: raise Problem(f"{w}: only id, link, decision and why")
            i, by = text(x, "id", w), x.get("decision")
            if by not in ("used", "rejected"): raise Problem(f"{w}: decision is used or rejected")
            if DF.match(i):
                if not re.fullmatch(rf"https://deepfind\.com/r/{i}(/v\d+)?", text(x, "link", w)): raise Problem(f"{w}: the link is the one in the record's Cite: line")
                part = "## Used" if by == "used" else "## Rejected"
            elif i in mine: part = "## From this project's other plans" if mine[i].startswith("plan ") else "## From earlier projects"
            else: raise Problem(f"{w}: {i} is neither a failed attempt of this project nor an issued DeepFind ID")
            new.append((part, i, f"- {i}, {x.get('link') or mine.get(i)}, {by}: {text(x, 'why', w, most=600)} (read {dt.date.today():%Y-%m-%d})"))
        with only_one(self.top):
            t = f.read_text(encoding="utf-8")
            for part, i, line in new:
                t = re.sub(rf"(?m)^- {i}\b.*\n?", "", t)
                if part not in t: t = t.rstrip("\n") + f"\n\n{part}\n"
                a, b = t.split(part, 1); head, sep, rest = b.partition("\n## "); t = a + part + "\n\n" + "\n".join([z for z in head.split("\n") if z.strip()] + [line]) + "\n" + ("\n## " + rest if sep else "")
            tmp = f.with_name("." + f.name + ".new"); tmp.write_text(t, encoding="utf-8"); os.replace(tmp, f)
        return f

    def set_map(self, number, path):
        new = load(Path(path)); d = self.plan(number); routes = []; nexts = 0
        if set(new) - {"routes", "next", "finding"} or not isinstance(new.get("routes"), list) or not new["routes"]: raise Problem("the map needs routes (a list) and next (the proposal, or null), may have finding (one or two sentences), and nothing else")
        for k, x in enumerate(new["routes"], 1):
            w = f"route {k}"
            if not isinstance(x, dict) or set(x) - {"group", "name", "state", "ids", "why", "next", "known", "only_just"}: raise Problem(f"{w}: only group, name, state, ids, why, next, known and only_just")
            y = {"group": text(x, "group", w, most=120), "name": text(x, "name", w, most=200), "state": x.get("state"), "ids": x.get("ids", []), "why": text(x, "why", w, most=600), "next": x.get("next", False)}
            if y["state"] not in STATES: raise Problem(f"{w}: state is one of {', '.join(STATES)}")
            mine = self.ids(y["ids"], w)
            if y["state"] in ("ruled_out", "tried") and not y["ids"]: raise Problem(f"{w}: '{STATES[y['state']]}' needs the ID it rests on")
            if y["state"] == "ruled_out":
                for i in y["ids"]:
                    if i in mine and load(mine[i]).get("counts_against_claim") != "yes": raise Problem(f"{w}: {i} does not count against its claim, so it cannot rule a route out")
            if y["state"] in ("met", "check_done") and not re.search(r"\d", y["why"]): raise Problem(f"{w}: say the numbers " + ("that met the bar" if y["state"] == "met" else "the run found"))
            if y["state"] == "met": y["known"] = self.known(x.get("known"), w)
            elif "known" in x: raise Problem(f"{w}: known is only for a route that met its bar")
            if x.get("only_just"):          # nobody is congratulated on a result that another fair choice undoes (29 Dec 2026)
                if y["state"] not in ("met", "ruled_out"): raise Problem(f"{w}: only_just is only for a route that met its bar or is ruled out")   # a no can be as narrow as a yes (31 Dec 2026)
                y["only_just"] = text(x, "only_just", w, most=300)
            if y["next"] is not False:
                if y["next"] is not True or y["state"] not in ("open", "unexplored", "tried"): raise Problem(f"{w}: next is true or false, and never on a route that is ruled out, met its bar or is fact-finding already done")
                nexts += 1
            routes.append(y)
        if nexts > 1: raise Problem("only one route is next")
        finding = text(new, "finding", "the map", most=400) if new.get("finding") else ""
        p = new.get("next")
        if p is not None:
            if not isinstance(p, dict) or set(p) - {"title", "what", "used", "rejected", "fails_if", "needs"}: raise Problem("the proposal has only title, what, used, rejected, fails_if and needs")
            q = {k: text(p, k, "the proposal") for k in ("title", "what", "fails_if")}
            if p.get("needs"): q["needs"] = text(p, "needs", "the proposal", most=300)
            for k in ("used", "rejected"):
                rows = p.get(k, [])
                if not isinstance(rows, list) or any(not isinstance(z, dict) or set(z) != {"id", "why"} for z in rows): raise Problem(f"the proposal: {k} is a list of id and why")
                self.ids([z["id"] for z in rows], f"the proposal, {k}"); q[k] = [{"id": z["id"], "why": text(z, "why", f"the proposal, {k}")} for z in rows]
            p = q
        with only_one(self.top):
            old = self.read_map(d)
            m = {"routes": routes, "next": p, "answer": old["answer"] if p and p == old["next"] else None, "written": now()}
            if new.get("finding"): m["finding"] = finding
            self._put_map(d, m)
            if p and p != old["next"] and self.marks(number)["finished"]: self.mark(number, finished=False)
        return d / "plan.md"

    def _put_map(self, d, m):
        f = d / "plan.md"; t = f.read_text(encoding="utf-8") if f.exists() else ""; part = self.map_text(m)
        save(d / "map.json", {**m, "text_sha256": hashlib.sha256(part.encode()).hexdigest()})
        save(f, MARK.sub(lambda _: part, t, count=1) if MARK.search(t) else t.rstrip("\n") + "\n\n" + part + "\n")

    @staticmethod
    def map_text(m):
        o = ["<!-- map: the script writes this part from map.json -->", "## Map", ""]
        if m.get("finding"): o += [f"**The plan's question, so far (your AI's reading):** {m['finding']}", ""]
        for s, name in STATES.items():
            rs = [x for x in m["routes"] if x["state"] == s]
            if rs: o += [f"### {name}", ""] + [f"- {x['group']}: {x['name']}{' (next)' if x['next'] else ''}{' [' + ', '.join(x['ids']) + ']' if x['ids'] else ''}. {x['why']}{known_words(x)}" for x in rs] + [""]
        if not m["routes"]: o += ["No routes yet."]
        p = m["next"]
        if p:
            o += ["## Next experiment, proposed by your AI (not from DeepFind)", "", f"**{p['title']}**", "", p["what"], ""]
            for k in ("used", "rejected"): o += [f"- {k.capitalize()}: {z['id']}: {z['why']}" for z in p[k]]
            o += [f"- Fails if: {p['fails_if']}"]
            if p.get("needs"): o += [f"- Cannot run until: {p['needs']}"]
            if m["answer"]: o += [f"- Your answer, {m['answer']['at']}: {ANSWERS[m['answer']['choice']]}" + (f": {m['answer']['note']}" if m["answer"]["note"] else "")]
        return "\n".join(o).rstrip("\n") + "\n<!-- end of map -->"

    def answer(self, number, title, choice, note):
        """the person's answer to a proposal, given in the card"""
        d = self.plan(number)
        if choice not in ANSWERS: raise Problem("that is not one of the answers")
        note = text({"note": note}, "note", "your answer", need=choice == "change")
        with only_one(self.top):
            m = self.read_map(d)
            if not m["next"] or m["next"]["title"] != title: raise Problem("your AI has changed the proposal since. Reload to see it.")
            m["answer"] = {"choice": choice, "note": note, "at": now()}; self._put_map(d, m)
            self.mark(number, answered=True)

    def read_dropped(self, d):
        f = d / "dropped.json"
        return load(f)["ideas"] if f.exists() else []

    def drop(self, number, path):
        x = load(Path(path)); d = self.plan(number); w = "the dropped idea"
        keys = ("idea", "on", "id", "link", "their_method", "their_on", "found", "advice", "reading")
        if set(x) - {*keys, "waiting"}: raise Problem(f"{w}: only {', '.join(keys)} and waiting")
        y = {k: text(x, k, w, need=k != "advice") for k in keys}
        if not DF.match(y["id"]): raise Problem(f"{w}: {y['id']} is not an issued DeepFind ID")
        if not re.fullmatch(re.escape(f"https://deepfind.com/r/{y['id']}") + r"(/v\d+)?", y["link"]): raise Problem(f"{w}: link is the one in the record's Cite line")
        if x.get("waiting", False) not in (True, False): raise Problem(f"{w}: waiting is true or false")
        y.update(state="waiting" if x.get("waiting") else "dropped", at=now())
        with only_one(self.top):
            ideas = self.read_dropped(d)
            if any(z["idea"] == y["idea"] and z["id"] == y["id"] for z in ideas): raise Problem("this idea is already logged in this plan")
            save(d / "dropped.json", {"ideas": ideas + [y]})
            if y["state"] == "dropped": self._drop_line(d, y)
        return d / "dropped.md"

    def _drop_line(self, d, y, how=""):
        f = d / "dropped.md"; t = f.read_text(encoding="utf-8") if f.exists() else ""
        save(f, t.rstrip("\n") + f"\n\nDropped: {y['idea']} — DeepFind {y['id']} ({y['link']}): {y['found']}{how}\n")

    def answer_dropped(self, number, k, choice):
        d = self.plan(number)
        if choice not in ("drop", "run"): raise Problem("that is not one of the answers")
        with only_one(self.top):
            ideas = self.read_dropped(d)
            if not 0 <= k < len(ideas): raise Problem("that idea is not in the plan")
            y = ideas[k]; old = y["state"]
            if choice == "drop":
                if old == "dropped": return
                y["state"] = "dropped"; self._drop_line(d, y)
            else:
                y["state"] = "run_anyway"
                f = d / "dropped.md"
                if old == "dropped": save(f, f.read_text(encoding="utf-8").rstrip("\n") + f"\n\nTo be run anyway, by your decision of {now()}: {y['idea']}\n")
            y["answered"] = now(); save(d / "dropped.json", {"ideas": ideas})

    def give_notes(self, body):
        if not isinstance(body, str) or not body.strip(): raise Problem("the notes are empty")
        if len(body) > 2_000_000: raise Problem("the notes are too long for the card; tell your AI where the file is")
        i = f"NOTES-{dt.date.today():%Y%m%d}-{secrets.token_hex(3)}"
        with only_one(self.top):
            self.project(make=True); (self.top / "notes").mkdir(exist_ok=True); save(self.top / "notes" / f"{i}.txt", body)
        return i

    def notes(self):
        out = []
        for f in sorted((self.top / "notes").glob("NOTES-*.txt")):
            g = f.with_suffix(".found.json"); out.append((f.stem, f, load(g) if g.exists() else None))
        return out

    def found(self, notes, path):
        f = self.top / "notes" / f"{notes}.txt"
        if not NOTES.match(notes) or not f.is_file(): raise Problem(f"there are no notes {notes}")
        given = load(Path(path)); items = given.get("found"); plan = given.get("plan")
        if plan is not None: self.plan(plan)
        if not isinstance(items, list): raise Problem("found must be a list")
        out = []
        for k, x in enumerate(items, 1):
            w = f"attempt {k}"; keys = ("name", "claim", "tested_on", "method", "outcome", "field", "year")
            if not isinstance(x, dict) or set(x) - {*keys, *CALLS, "performed_by"}: raise Problem(f"{w}: only {', '.join((*keys, *CALLS, 'performed_by'))}")
            y = {q: text(x, q, w, need=q == "name", most=20000) for q in keys}
            for q, ok in {**CALLS, "performed_by": ("humans", "ai_agent", "mixed")}.items():
                y[q] = x.get(q) or ""
                if y[q] and y[q] not in ok: raise Problem(f"{w}: {q} is one of {', '.join(ok)}, or empty when the notes do not say")
            out.append(y)
        with only_one(self.top): save(f.with_suffix(".found.json"), {"found": out, "added": [], "plan": plan})

    def answers(self):
        o = []
        for n, d in self.plans():
            m = self.read_map(d); a = m["answer"]
            if self.marks(n)["finished"]: o.append(f"plan {n:03d}: the person is done with it")
            if a: o.append(f"plan {n:03d}, \"{m['next']['title']}\": {ANSWERS[a['choice']]}" + (f": {a['note']}" if a["note"] else "") + f" ({a['at']})")
            for y in self.read_dropped(d):
                if y["state"] == "waiting": o.append(f"plan {n:03d}, waiting for the person: {y['idea']} ({y['id']})")
                elif y.get("answered"): o.append(f"plan {n:03d}, {y['idea']} ({y['id']}): {'drop it' if y['state'] == 'dropped' else 'run it anyway'} ({y['answered']})")
        # 23 Dec 2026 (Web's Windows run): he had checked a draft in full, and his AI said "if you haven't checked it yet"
        log = self.top / "from-cards.json"; first = {}
        for x in (load(log) if log.exists() else {}).values():
            if x.get("do") == "save_draft" and "text" in x.get("was", {}): first.setdefault(x["on"]["id"], x["was"]["text"])
        for i, f, w in self.drafts():
            if not w.startswith("plan "): continue
            d = load(f); done = (d.get("draft") or {}).get("checked") or {}
            now = said(d); was = said(json.loads(first[i])) if i in first else now
            new = [f"{k} is now {now[k] or 'empty'} (was {was[k] or 'empty'})" if k in CALLS else f"{k} was reworded" for k in now if now[k] != was[k]]
            if done or new: o.append(f"{w}, {i}: the person checked {len(done)} of 4 judgement calls" + ("; changed: " + "; ".join(new) if new else "; changed nothing"))
        for i, f, g in self.notes():
            if g is None: o.append(f"{i}: notes to read, {f}")
        return o

    def index(self):
        p = self.project()
        rows = "".join(f"| {n:03d} | {load(d / 'plan.json')['question'].replace('|', '/')} | [{d.name}](plans/{d.name}/plan.md) |\n" for n, d in self.plans())
        save(self.top / "README.md", f"# {p['name']}: plans\n\nKept by DeepFind's plugin. One folder per plan, numbered in the order "
             f"they were made. Numbers and folder names never change.\n\n| Plan | Question | Folder |\n|---|---|---|\n{rows}")

    def check(self):
        p = self.project(); bad = []; seen = {}
        plans = self.plans()
        for d in sorted(self.plans_dir.iterdir()):
            if d.name.startswith(".new-"): bad.append(f"plans/{d.name}: a session stopped while making this plan; it was never used")
            elif not PLAN.match(d.name): bad.append(f"plans/{d.name}: not a plan's folder name; it may have been renamed")
        nums = [n for n, _ in plans]
        for n in range(1, max(nums + [p["last_plan"]], default=0) + 1):
            if nums.count(n) == 0: bad.append(f"plan {n:03d} is missing: it was made, and its folder is gone or renamed")
            if nums.count(n) > 1: bad.append(f"plan {n:03d} exists twice (two branches made one each?); both are read, tell the person")
        for n, d in plans:
            try:
                x = load(d / "plan.json")
                if x.get("plan") != n: bad.append(f"{d.name}: its plan.json says plan {x.get('plan')}; the folder was renumbered")
                if x.get("project") != p["project"]: bad.append(f"{d.name}: belongs to another project ({x.get('project')}); do not use it here")
            except Problem as e: bad.append(str(e))
            for f in FILES:
                if not (d / f).is_file(): bad.append(f"{d.name}/{f} is missing")
            try:
                self.read_dropped(d)
                if (d / "map.json").exists() and (d / "plan.md").is_file():
                    k = MARK.search((d / "plan.md").read_text(encoding="utf-8"))
                    # a map written by an earlier version of this plugin, whose headings read otherwise, was not changed by hand
                    m = self.read_map(d); mine = k and (k[0] == self.map_text(m) or hashlib.sha256(k[0].encode()).hexdigest() == m.get("text_sha256"))
                    if not mine: bad.append(f"{d.name}/plan.md: its map was changed by hand. Read the change, and put it in with set-map, or it is lost at the next one")
            except (Problem, KeyError, TypeError) as e: bad.append(f"{d.name}: {e}")
            for f in sorted((d / "failed-attempts").glob("*.json")) if (d / "failed-attempts").is_dir() else []:
                if not DRAFT.match(f.name): bad.append(f"{d.name}/failed-attempts/{f.name}: no draft ID in its name; it is not being used")
        for i, f, w in self.drafts():
            try: content(f)
            except Problem as e: bad.append(str(e))
            if w.startswith("plan "):
                if i in seen: bad.append(f"{i} is in {seen[i]} and in {w}")
                seen[i] = w
        for i, x in self.deposits().items():
            if i not in seen: bad.append(f"{i} was deposited as {x['deepfind_id']} and its file is gone; it is still on DeepFind")
        return bad


NO = re.compile(r"\W*(no\b(?! (?:clear|firm|sure|settled|verdict|answer))|it does not|they do not)", re.I)
NOT_YES = re.compile(r"\W*(no\b|not settled|can(?:no|'|\u2019)t tell|cannot tell|unclear|leaning no|it does not|they do not)", re.I)


def reminders(m):
    """lines for the AI after a map is written (30 Dec 2026: 4 of 33 chats fixed no rule first, 4 ended in "no" or "can't tell" and kept nothing)"""
    o = []; p = m.get("next")
    if p and not p.get("needs"):
        o.append("Before it runs: is one row one person, do the labels fit the data, does fails_if say how the interval is worked out, is the whole rule one function that came out right on made-up numbers, side checks on a yes and on a no alike, has the person been told that rule and how often each answer would come out, can each answer come out at all, and does something with a known answer come out right first? A check added after the result is marked so.")
    kept = any(DRAFT_ID.match(i) for r in m["routes"] if r["state"] in ("tried", "ruled_out") for i in r["ids"])
    if NOT_YES.match(m.get("finding", "")) and not kept:
        o.append("The plan's answer is no or not settled, and no failed attempt of this plan is on the map. If this run tested the question, draft it (record-failed-attempt) and put its ID on the route.")
    f = m.get("finding", "")
    if NO.match(f) and kept and not any(r["state"] == "ruled_out" for r in m["routes"]):
        o.append("The plan's answer says no, and every failed attempt on the map is not settled. Say the same in both: \"can't tell\" in the answer, or say which part is ruled out.")
    return o


def main(argv):
    root = None
    if "--root" in argv:
        k = argv.index("--root"); root = argv[k + 1]; argv = argv[:k] + argv[k + 2:]
    if not argv: raise Problem(__doc__)
    F = Folder(find_root(root)); cmd, a = argv[0], argv[1:]
    want = {"start": 1, "new-plan": 2, "new-draft": 2, "bring-in": 2, "set-map": 2, "records": 2, "drop": 2, "found": 2, "keep-notes": 1, "finish": 1, "answers": 0, "list": 0, "check": 0, "use-project": 1, "deposited": 3}
    if cmd == "answer" and len(a) in (2, 3) and a[0].isdigit():
        n = int(a[0]); p = F.read_map(F.plan(n))["next"]
        if not p: raise Problem("this plan has no proposal to answer")
        F.answer(n, p["title"], a[1], a[2] if len(a) == 3 else ""); print("Noted."); return 0
    if cmd not in want or len(a) != want[cmd]: raise Problem(__doc__)
    if cmd in ("list", "check", "answers") and not F.file.exists() and not (F.plans_dir.exists() and any(F.plans_dir.iterdir())):
        print(f"No deepfind/ folder in {F.top.parent} yet: nothing was tried here before. That is no fault; start or new-plan makes it."); return 0   # 27 Dec 2026: apps show an exit code of 1 in red as "Failed"
    if cmd == "new-plan": print(F.new_plan(*a))
    elif cmd == "start":
        n, d = F.start(a[0]); print("\n".join([f"plan {n:03d}", str(d), *reminders(F.read_map(d))]))
        old = [(i, f, w) for i, f, w in F.drafts()]
        if old: print("Failed attempts already in this project; read any that bear on this plan:")
        for i, f, w in old: print(f"{i} [{w}] {load(f).get('summary', 'no summary')}\n  {f}")
    elif cmd == "new-draft":
        if not a[0].isdigit(): raise Problem("give the plan's number")
        with only_one(F.top): i, f = F.new_draft(int(a[0]), a[1])
        print(f"{i}\n{f}\nNext: the failure-curator writes this file. Only then can set-map use this ID.")
    elif cmd == "bring-in":
        if not a[0].isdigit(): raise Problem("give the plan's number")
        i, f, had = F.bring_in(int(a[0]), a[1])
        print(f"{i}\n{f}\n" + ("It was here already. " if had else "") + f"Next: show it as its card (deepfind_cards.py draft {i}), never as code.")
    elif cmd in ("set-map", "drop", "records"):
        if not a[0].isdigit(): raise Problem("give the plan's number")
        print({"set-map": F.set_map, "drop": F.drop, "records": F.records}[cmd](int(a[0]), a[1]))
        for line in reminders(F.read_map(F.plan(int(a[0])))) if cmd == "set-map" else []: print(line)
    elif cmd == "found": F.found(*a); print("Ready for the person to check.")
    elif cmd == "finish":
        if not a[0].isdigit(): raise Problem("give the plan's number")
        F.finish(int(a[0])); print("Noted. Make the plan's card again: it now asks for the failed attempts.")
    elif cmd == "keep-notes": print(F.give_notes(Path(a[0]).read_text(encoding="utf-8")))
    elif cmd == "answers": print("\n".join(F.answers()) or "Nothing from the person yet.")
    elif cmd == "list":
        p = F.project(); print(f"{p['name']} ({p['project']})")
        for n, d in F.plans(): print(f"plan {n:03d}: {load(d / 'plan.json')['question']}\n  {d}")
        for i, f, w in F.drafts():
            try: s = f"{F.state(i, f, w)}: {load(f).get('summary', 'no summary')}"
            except Problem as e: s = str(e)
            print(f"{i} [{w}] {s}\n  {f}")
    elif cmd == "check":
        bad = F.check(); print("\n".join(bad) if bad else "Everything is in place."); return 1 if bad else 0
    elif cmd == "use-project":
        n, to, bad = F.use_project(a[0])
        print(f"{n} failed attempts brought in from every plan of that project" + (f", in {to}" if n else ""))
        if bad: print("That project's folder has problems, so some may be missing:\n" + "\n".join(bad))
    else: F.deposited(*a); print("Noted.")
    return 0


if __name__ == "__main__":
    for out in (sys.stdout, sys.stderr): out.reconfigure(encoding="utf-8", errors="replace")   # Windows prints in its own code page otherwise
    try: sys.exit(main(sys.argv[1:]))
    except Problem as e: sys.exit(str(e))
