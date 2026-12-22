#!/usr/bin/env python3
"""Keeps a project's deepfind/ folder in order: numbers the plans, names the drafts, finds everything, notices damage.

    deepfind_folder.py new-plan "<question>" <short-slug>     make the next plan's folder; prints its path
    deepfind_folder.py new-draft <plan number> <short-slug>   prints the file path for a new failed attempt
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
    "plan.md": "# Plan {n:03d}: {q}\n\nState: open\n\n## Map\n\n### Ruled out, as tested\n\n### Tried, not settled\n\n"
               "### Open (your AI's judgement)\n\n### Unexplored\n\n## Proposals\n",
    "from-deepfind.md": "# Records for plan {n:03d}\n\nEach line: ID, link, used or rejected, why for this plan, date last read.\n\n"
                        "## Used\n\n## Rejected\n\n## From this project's other plans\n\n## From earlier projects\n",
    "dropped.md": "# Ideas dropped in plan {n:03d}, before running\n"}


class Problem(Exception):
    pass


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
    """a draft's content, however it is laid out in the file"""
    return hashlib.sha256(json.dumps(load(path), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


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

    def new_draft(self, number, name):
        d = self.plan(number) / "failed-attempts"; have = {i for i, *_ in self.drafts()}
        while True:
            i = f"DRAFT-{dt.date.today():%Y%m%d}-{secrets.token_hex(3)}"
            if i not in have: return i, d / f"{i}-{slug(name)}.json"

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
        all_[draft] = {"deepfind_id": df, "version": int(version), "content": content(path), "noted": now()}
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


def main(argv):
    root = None
    if "--root" in argv:
        k = argv.index("--root"); root = argv[k + 1]; argv = argv[:k] + argv[k + 2:]
    if not argv: raise Problem(__doc__)
    F = Folder(find_root(root)); cmd, a = argv[0], argv[1:]
    want = {"new-plan": 2, "new-draft": 2, "list": 0, "check": 0, "use-project": 1, "deposited": 3}
    if cmd not in want or len(a) != want[cmd]: raise Problem(__doc__)
    if cmd == "new-plan": print(F.new_plan(*a))
    elif cmd == "new-draft":
        if not a[0].isdigit(): raise Problem("give the plan's number")
        i, f = F.new_draft(int(a[0]), a[1]); print(f"{i}\n{f}")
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
    try: sys.exit(main(sys.argv[1:]))
    except Problem as e: sys.exit(str(e))
