#!/usr/bin/env python3
"""Opens a project's deepfind/ folder as DeepFind's cards: in the browser of this computer, as a page, or as text.

    deepfind_cards.py plan <number>        the plan's map, the next experiment, its failed attempts
    deepfind_cards.py draft <draft ID>     one failed attempt, to read, correct and check
    deepfind_cards.py dropped <number>     ideas a DeepFind record rules out, and those waiting for an answer
    deepfind_cards.py add                  add a failed attempt from elsewhere
    deepfind_cards.py notes <notes ID>     the failed attempts your AI found in notes, to check
    deepfind_cards.py changed              submitted attempts that changed here since

Three ways to show each of these:
    (nothing)              the live card, in this computer's browser; it saves by itself
    --page <file.html>     one page with everything in it, for a private link or a file; the person's answers come back as a
                           message they paste in the chat
    --text                 plain words, for the chat, a terminal or a screen reader

    deepfind_cards.py apply <file>         save the message a person pasted from a page (the whole message, unchanged)

Add --root <folder> to say where the project is, and --no-open to print the link only. The live card listens on 127.0.0.1 at a random
port and a secret address, reads and writes the deepfind/ folder, and makes no outside request. It keeps
running after this command ends, and closes after 30 minutes without use. Standard library only."""
import base64
import datetime as dt
import hashlib
import hmac
import html
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deepfind_folder as ff  # noqa: E402
from deepfind_folder import CALLS, Problem  # noqa: E402

IDLE = 30 * 60
OPEN = False         # submitting to DeepFind. While it is closed, no card asks for it (26 Dec 2026); cards.html has the same switch
TEXTS = ("summary", "claim", "tested_on", "method", "outcome", "reproducibility")
TAIL = re.compile(r"\s*\n?Failure layer: *(\w+)\.?\s*Reproducibility: *(.*)\Z", re.S)
FIELDS = ("Biology", "Chemistry", "Computer Science", "Economics", "Engineering", "Environmental Science", "Materials Science", "Mathematics",
          "Medicine", "Neuroscience", "Physics", "Psychology", "Other")


def split(d):
    """A draft as the card shows it. The outcome's last two lines are fields of their own until format 0.2."""
    g = lambda k, q="description": (d.get(k) or {}).get(q) or ""
    out = g("outcome"); m = TAIL.search(out)
    return {"summary": d.get("summary") or "", "claim": d.get("claim") or "", "tested_on": g("tested_on"), "method": g("method"),
            "outcome": out[:m.start()] if m else out, "reproducibility": m[2].strip() if m else "",
            "counts_against_claim": d.get("counts_against_claim") or "", "failure_type": d.get("failure_type") or "",
            "failure_layer": m[1] if m else "", "transferability": g("transferability", "scope")}


SHOWN = {"summary", "claim", "tested_on.description", "method.description", "outcome.description", "counts_against_claim", "failure_type",
         "transferability.scope", "draft.why", "draft.checked", "draft.files_read", "draft.curator"}      # drawn in a place of their own
REST = {"transferability.does_not_apply_when": "Does not apply when", "tested_on.sample_size": "Sample size", "tested_on.sample_unit": "Counted in",
        "dates.result": "Date of the result", "field": "Field", "performed_by": "Who ran it", "origin": "Where it comes from",
        "links.tested_work": "Work it tested", "links.data": "Data", "links.code": "Code", "depositor.kind": "Kind of depositor",
        "depositor.name": "Depositor", "depositor.id": "Depositor's name or model", "format_version": "Format version"}


def rest(d):
    """Everything the draft holds that the card shows nowhere else, as [name, value]: no field is ever left out without a word."""
    out = []

    def walk(x, p):
        if p in SHOWN: return
        if isinstance(x, dict) and x:
            for k, y in x.items(): walk(y, f"{p}.{k}" if p else str(k))
        elif isinstance(x, list) and any(isinstance(y, (dict, list)) for y in x):
            for n, y in enumerate(x, 1): walk(y, f"{p} {n}")
        elif x not in (None, "", [], {}):
            out.append((p, ", ".join(map(str, x)) if isinstance(x, list) else x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)))
    walk(d, ""); order = list(REST)
    out.sort(key=lambda z: order.index(z[0]) if z[0] in REST else len(order))
    return [[REST.get(p) or p.replace(".", ", ").replace("_", " ").capitalize(), v] for p, v in out]


def join(d, v):
    """Puts the card's values back. Every other field of the draft stays as it was."""
    d = json.loads(json.dumps(d)); old = split(d)
    if v == old: return d
    d["summary"], d["claim"] = v["summary"], v["claim"]
    for k in ("tested_on", "method"):
        if v[k] or d.get(k): d[k] = {**(d.get(k) or {}), "description": v[k]}
    if v["reproducibility"] and not v["failure_layer"]: raise Problem("say where it failed before saving how often it was seen")
    tail = f"\nFailure layer: {v['failure_layer']}\nReproducibility: {v['reproducibility']}" if v["failure_layer"] else ""
    d["outcome"] = {**(d.get("outcome") or {}), "description": v["outcome"] + tail}
    for k in ("counts_against_claim", "failure_type"):
        if v[k]: d[k] = v[k]
    if v["transferability"]: d["transferability"] = {**(d.get("transferability") or {}), "scope": v["transferability"]}
    why = (d.get("draft") or {}).get("why")
    if isinstance(why, dict):          # a reason was given for the answer it stood beside; a new answer does not inherit it
        for k in CALLS:
            if v[k] != old[k]: why.pop(k, None)
    return d


def check_values(new, old):
    if not isinstance(new, dict) or set(new) != set(old): raise Problem("the card sent fields this draft does not have")
    for k, x in new.items():
        if not isinstance(x, str) or len(x) > 20000: raise Problem(f"{k}: not text, or too long")
    for k, ok in CALLS.items():
        if new[k] not in ok and new[k] != old[k]: raise Problem(f"{k}: not one of the format's values")
    if not new["claim"].strip() or not new["summary"].strip(): raise Problem("the claim and the one-line summary cannot be empty")
    if len(new["summary"]) > 300 and new["summary"] != old["summary"]: raise Problem(f"the one-line summary is {len(new['summary'])} characters; 300 at most")
    return new


class Cards:
    def __init__(self, root):
        self.F = ff.Folder(root); self.F.project()

    # what the cards show
    def view(self, i, f, where, deposits):
        raw = f.read_bytes(); d = json.loads(raw); v = split(d); x = d.get("draft") if isinstance(d.get("draft"), dict) else {}
        ticks = x.get("checked") if isinstance(x.get("checked"), dict) else {}; why = x.get("why") if isinstance(x.get("why"), dict) else {}
        dep = deposits.get(i); out = None
        if dep and where.startswith("plan "):
            was = split(dep["as_deposited"]) if isinstance(dep.get("as_deposited"), dict) else None
            changed = ff.content(f) != dep["content"]
            out = {"id": dep["deepfind_id"], "version": dep["version"], "changed": changed,
                   "fields": [k for k in v if was and v[k] != was[k]] if changed else []}
        files = x.get("files_read")
        return {"plan": int(where[5:]) if where.startswith("plan ") else None, "where": where, "file": f.name, "seen": hashlib.sha256(raw).hexdigest(),
                "values": v, "ticks": {k: True for k in CALLS if v[k] and ticks.get(k) == v[k]}, "why": {k: str(why.get(k) or "") for k in CALLS},
                "limit": str((d.get("transferability") or {}).get("does_not_apply_when") or ""), "deposit": out,
                "by": "you" if (d.get("depositor") or {}).get("kind") == "person" else str((d.get("depositor") or {}).get("id") or "an AI agent"),
                "files_read": [str(z) for z in files] if isinstance(files, list) else [], "curator": str(x.get("curator") or ""), "rest": rest(d)}

    def state(self):
        F = self.F; dep = F.deposits(); drafts, unreadable = {}, []
        for i, f, w in F.drafts():
            try: drafts[i] = self.view(i, f, w, dep)
            except (OSError, ValueError, Problem, AttributeError, TypeError, KeyError) as x: unreadable.append(f"{i}: {x}")
        plans = []
        for n, d in F.plans():
            m = F.read_map(d); k = F.marks(n); R = m["routes"]
            plans.append({"n": n, "question": ff.load(d / "plan.json")["question"], "map": m, "dropped": F.read_dropped(d),
                          "finished": bool(k["finished"]), "done": bool(k["finished"]) or bool(R) and not m["next"] and not any(r["state"] in ("open", "unexplored") for r in R)})
            # new: written since the person last answered in this plan, and not checked by them yet
            for i, v in drafts.items():
                if v["plan"] == n:
                    v["written"] = k["written"].get(i, ""); v["new"] = bool(v["written"] > k["answered"] and v["by"] != "you" and not v["deposit"] and len(v["ticks"]) < 4)
        found = {i: {"items": g["found"], "added": g["added"], "plan": g.get("plan")} for i, _, g in F.notes() if g}
        last = max([F.project()["last_plan"]] + [p["n"] for p in plans])
        return {"plans": plans, "drafts": drafts, "found": found, "unreadable": unreadable, "next_plan": last + 1, "fields": FIELDS,
                "year": dt.date.today().year}

    # what the person does
    def save_draft(self, b):
        i = b["id"]; hit = [(f, w) for k, f, w in self.F.drafts() if k == i]
        if len(hit) != 1 or not hit[0][1].startswith("plan "): raise Problem("this failed attempt is not in one of this project's plans")
        f = hit[0][0]
        with ff.only_one(self.F.top):
            raw = f.read_bytes()
            if hashlib.sha256(raw).hexdigest() != b["seen"]: raise Problem("the file changed since this card was opened. Reload to see it.")
            d = json.loads(raw)
            if d.get("id"): raise Problem("this has a DeepFind ID: it is not a draft")
            old = split(d); v = check_values({**old, **b["values"]}, old); n = join(d, v)
            if split(n) != v: raise Problem("this text would not read back the same")
            ticks = {k: v[k] for k in CALLS if isinstance(b["ticks"], dict) and b["ticks"].get(k) is True and v[k]}
            if ticks or (n.get("draft") or {}).get("checked"): n["draft"] = {**(n.get("draft") or {}), "checked": ticks}
            if n != d: ff.save(f, n)
        return {}

    def new_plan(self, b):
        q = ff.text(b, "question", "the plan", most=500); d = self.F.new_plan(q, "-".join(re.findall(r"[a-z0-9]+", q.lower())[:6]) or "plan")
        return {"plan": int(ff.PLAN.match(d.name)[1])}

    def make(self, x, given=None):
        """one failed attempt from elsewhere, as a draft in format 0.1"""
        t = {k: ff.text(x, k, "your answers", most=20000) for k in ("claim", "tested_on", "method", "outcome", "field", "year")}
        for k, ok in {**CALLS, "performed_by": ("humans", "ai_agent", "mixed")}.items():
            if x.get(k) not in ok: raise Problem(f"your answers: {k} is missing")
        if not re.fullmatch(r"(19|20)\d\d(-\d\d(-\d\d)?)?", t["year"]): raise Problem("your answers: the year is not a year")
        s = t["outcome"]
        if len(s) > 300 or len(s) < 20:
            s = f"Tested: {t['claim']}" if len(t["claim"]) <= 280 else "A failed attempt added from elsewhere. Its one-line summary is still to be written."
        # the person's own answers count as checked; what their AI filled in is still theirs to check, on the draft's card
        me = [k for k in CALLS if given is None or given[k] != x[k]]
        return {"format_version": "0.1", "summary": s, "claim": t["claim"], "tested_on": {"description": t["tested_on"]}, "method": {"description": t["method"]},
                "outcome": {"description": f"{t['outcome']}\nFailure layer: {x['failure_layer']}\nReproducibility: as told above by the person who added it."},
                "failure_type": x["failure_type"], "counts_against_claim": x["counts_against_claim"], "transferability": {"scope": x["transferability"]},
                "field": t["field"], "origin": "deposit", "performed_by": x["performed_by"], "depositor": {"kind": "person"}, "dates": {"result": t["year"]},
                "draft": {"checked": {k: x[k] for k in me}, "curator": "filled in by the person's AI from their notes" if given else "answered by the person"}}

    def _write(self, plan, items):
        out = []
        for name, d in items:
            i, f = self.F.new_draft(plan, name); ff.save(f, d); out.append(i)
        return out

    def add(self, b):
        d = self.make(b["attempt"]); name = "-".join(re.findall(r"[a-z0-9]+", d["claim"].lower())[:6]) or "attempt"
        self.F.plan(b["plan"])
        with ff.only_one(self.F.top): return {"ids": self._write(b["plan"], [(name, d)])}

    def add_found(self, b):
        self.F.plan(b["plan"]); i = b["notes"]; hit = [(f, g) for k, f, g in self.F.notes() if k == i and g]
        if not hit: raise Problem("those notes are gone")
        was = hit[0][1]["found"]
        if not was or len(b["attempts"]) != len(was): raise Problem("these are not the attempts that were found")
        made = [("-".join(re.findall(r"[a-z0-9]+", o["name"].lower())[:6]) or "attempt", self.make(x, o)) for x, o in zip(b["attempts"], was)]
        with ff.only_one(self.F.top):
            g = ff.load(hit[0][0].with_suffix(".found.json"))
            if g["added"]: raise Problem("these were added already")
            ids = self._write(b["plan"], made); g["added"] = ids; ff.save(hit[0][0].with_suffix(".found.json"), g)
        return {"ids": ids}

    def notes(self, b): return {"notes": self.F.give_notes(b["text"])}
    def answer(self, b):
        if b["choice"] == "clear": self.F.set_answer(b["plan"], None, self.F.marks(b["plan"])["answered"]); return {}
        self.F.answer(b["plan"], b["title"], b["choice"], b["note"])
        return {}
    def finish(self, b): self.F.finish(b["plan"], b.get("on", True) is True); return {}
    def answer_dropped(self, b): self.F.answer_dropped(b["plan"], b["index"], b["choice"]); return {}

    DO = {"save_draft": save_draft, "new_plan": new_plan, "add": add, "add_found": add_found, "notes": notes, "answer": answer, "finish": finish, "answer_dropped": answer_dropped}
    LABELS = {"save_draft": "changes to {id}", "answer": "your answer on plan {plan}", "finish": "whether you are done with plan {plan}", "notes": "your notes",
              "answer_dropped": "your answer on a dropped idea in plan {plan}", "new_plan": "the new plan", "add": "a failed attempt",
              "add_found": "the failed attempts from your notes", "undo": "what you took back"}

    # everything a person does in a card is noted with how it was before, so it can be taken back
    def log(self): f = self.F.top / "from-cards.json"; return ff.load(f) if f.exists() else {}
    def put_log(self, x):
        with ff.only_one(self.F.top): ff.save(self.F.top / "from-cards.json", x)

    def file(self, i): return next(f for k, f, w in self.F.drafts() if k == i and w.startswith("plan "))

    def run(self, a):
        """does one thing the person did, once, and remembers how it was before"""
        do = a["do"]; uid = a["uid"]; done = self.log()
        if do == "undo": return self.undo(a, done)
        if do not in self.DO or not re.fullmatch(r"[0-9a-f]{12}", uid): raise Problem("the card asked for something unknown")
        if uid in done: return {**done[uid], "before": True}
        was = {}; F = self.F
        if do == "save_draft": was = {"text": self.file(a["id"]).read_text(encoding="utf-8")}
        if do in ("answer", "finish"): k = F.marks(a["plan"]); was = {"answer": F.read_map(F.plan(a["plan"]))["answer"], "answered": k["answered"], "finished": bool(k["finished"])}
        if do == "answer_dropped": d = F.plan(a["plan"]); was = {"idea": F.read_dropped(d)[a["index"]], "text": (d / "dropped.md").read_text(encoding="utf-8")}
        r = self.DO[do](self, a); now = {}
        if do == "save_draft": r["seen"] = hashlib.sha256(self.file(a["id"]).read_bytes()).hexdigest()
        if do == "answer": now = {"answer": F.read_map(F.plan(a["plan"]))["answer"]}
        if do == "answer_dropped": now = {"idea": F.read_dropped(d)[a["index"]], "text": (d / "dropped.md").read_text(encoding="utf-8")}
        if do in ("add", "add_found"): now = {i: hashlib.sha256(self.file(i).read_bytes()).hexdigest() for i in r["ids"]}
        done[uid] = {**r, "do": do, "on": {k: a[k] for k in ("id", "plan", "index", "notes") if k in a}, "was": was, "now": now}
        self.put_log(done); return r

    def undo(self, a, done):
        """takes back one or more things done in a card, newest first. A file changed since by anyone else is left as it is"""
        back = 0
        for u in a["of"]:
            x = done.get(u)
            if not x or "was" not in x: continue
            do, on, was, now, F = x["do"], x["on"], x["was"], x["now"], self.F; since = Problem("it was changed again since, so it was left as it is")
            if do == "save_draft":
                f = self.file(on["id"])
                with ff.only_one(F.top):
                    if hashlib.sha256(f.read_bytes()).hexdigest() != x["seen"]: raise since
                    ff.save(f, was["text"])
            elif do == "answer":
                if F.read_map(F.plan(on["plan"]))["answer"] != now["answer"]: raise since
                F.set_answer(on["plan"], was["answer"], was["answered"])
            elif do == "finish": F.finish(on["plan"], was["finished"])
            elif do == "answer_dropped":
                d = F.plan(on["plan"])
                with ff.only_one(F.top):
                    ideas = F.read_dropped(d)
                    if ideas[on["index"]] != now["idea"]: raise since
                    ideas[on["index"]] = was["idea"]; ff.save(d / "dropped.json", {"ideas": ideas})
                    new = now["text"][len(was["text"].rstrip("\n")):]; t = (d / "dropped.md").read_text(encoding="utf-8")
                    if new.strip(): ff.save(d / "dropped.md", t.replace(new, "\n", 1))
            elif do in ("add", "add_found"):        # set aside, never deleted
                fs = [self.file(i) for i in now]
                with ff.only_one(F.top):
                    if any(hashlib.sha256(f.read_bytes()).hexdigest() != h for f, h in zip(fs, now.values())): raise since
                    for f in fs: q = f.parent.parent / "taken-back"; q.mkdir(exist_ok=True); os.replace(f, q / f.name)
                    if do == "add_found": g = F.top / "notes" / f"{on['notes']}.found.json"; ff.save(g, {**ff.load(g), "added": []})
            else: raise Problem("a new plan keeps its number, so it stays" if do == "new_plan" else "this cannot be taken back")
            del done[u]; self.put_log(done); back += 1
        return {"back": back}


    # a page: what it holds, and what comes back from it
    def for_page(self, start):
        """only what this view needs: a page may leave this computer, so it never holds the rest of the folder"""
        s = self.state(); v, _, a = start.partition("/")
        n = int(a) if v in ("plan", "dropped") else s["drafts"][a]["plan"] if v == "draft" else None
        s["plans"] = [p if p["n"] == n else {"n": p["n"], "question": p["question"], "brief": True, "done": False, "finished": False, "map": {"routes": [], "next": None, "answer": None}, "dropped": []}
                      for p in s["plans"] if p["n"] == n or v in ("add", "notes", "changed")]
        s["drafts"] = {i: d for i, d in s["drafts"].items() if (n is not None and d["plan"] == n) or i == a or (v == "changed" and d["deposit"] and d["deposit"]["changed"])}
        s["found"] = {i: f for i, f in s["found"].items() if i == a}; s["unreadable"] = s["unreadable"] if v == "plan" else []
        return {"project": self.F.project()["project"], "state": s}

    def apply(self, message):
        """what the person did in a page. Checked against its own checksum, so nothing is changed on the way; each answer is saved once"""
        m = re.search(r"DEEPFIND-CARD (\{.*\}) #([0-9a-f]{8})", message)
        if not m: raise Problem("there is no card message in this file. Ask the person to copy it again, whole.")
        h = 0x811C9DC5
        for c in m[1].encode("ascii", "replace"): h = (h ^ c) * 0x01000193 & 0xFFFFFFFF
        if f"{h:08x}" != m[2]: raise Problem("the message was changed on the way, so nothing was saved. Copy it exactly, or ask the person to copy it again.")
        b = json.loads(m[1])
        if b.get("project") != self.F.project()["project"]: raise Problem("this message is from a card of another project; nothing was saved")
        made, out = {}, []
        for a in b["actions"]:
            if a.get("do") not in self.LABELS: out.append("Not saved: something this version does not know"); continue
            what = self.LABELS[a["do"]].format(**{"id": a.get("id"), "plan": a.get("plan")})
            try:
                a = dict(a); done = self.log()
                if str(a.get("plan", "")).startswith("new-"):
                    if made.get(a["plan"]) is None: raise Problem("its new plan was not made")
                    a["plan"] = made[a["plan"]]
                if a["do"] == "save_draft":
                    for u in reversed(a.get("before", [])):
                        if u in done: a["seen"] = done[u]["seen"]; break
                r = self.run(a); made["new-" + a["uid"]] = r.get("plan")
                if a["do"] == "undo": out.append("Taken back" if r["back"] else "Nothing to take back: it was never saved"); continue
                out.append(("Saved before: " if r.get("before") else "Saved: ") + what + (f", plan {r['plan']:03d}" if r.get("plan") else "") + (f", as {', '.join(r['ids'])}" if r.get("ids") else ""))
            except Problem as x: out.append(f"Not saved: {what}: {x}")
            except (KeyError, TypeError, ValueError, AttributeError, OSError, StopIteration, IndexError) as x: out.append(f"Not saved: {what}: {type(x).__name__}: {x}")
        return out

    def words(self, start):
        """a card in plain words. The order is the card's own; nothing is left out that the card shows"""
        s = self.for_page(start)["state"]; v, _, a = start.partition("/"); o = []; C = CALL_WORDS; name = lambda k, x: C[k][1].get(x, x or "not filled in")
        plan = lambda n: next(p for p in s["plans"] if p["n"] == n)
        where = lambda d: "only here, not on DeepFind" if not d["deposit"] else f"on DeepFind as {d['deposit']['id']}, version {d['deposit']['version']}" + (", changed here since" if d["deposit"]["changed"] else "")
        if v == "plan":
            p = plan(int(a)); R = p["map"]["routes"]; x = p["map"]["next"]; o += [f"# Plan {p['n']:03d}: {p['question']}", ""] + ([f"So far, as your AI reads it: {p['map']['finding']}", ""] if p["map"].get("finding") else []); met = [r for r in R if r["state"] == "met"]
            firm = [r for r in met if not r.get("only_just")]
            if met:
                o += [f"Congrats! {len(firm)} of {len(R)} routes met the bar set before the run.", ""] if firm else []
                o += [f"- {r['name']}: only just met its bar. {r['only_just']}" for r in met if r.get("only_just")]
                o += [f"- {r['name']}: {ff.KNOWN[k['status']]}. {k['note']}{' ' + k['link'] if k['link'] else ''}{' So this agrees with earlier work; it is not a new finding.' if k['status'] == 'reported' else ''}" for r in met for k in [r.get("known") or {"status": "not_checked", "note": "It may already be known.", "link": ""}]] + [""]
            D = sorted(((i, d) for i, d in s["drafts"].items() if not d["deposit"]), key=lambda z: z[1]["written"], reverse=True); D.sort(key=lambda z: not z[1]["new"])
            if D:
                o += ["## " + (("Now that you're done, please submit your failed attempts to DeepFind" if p["done"] or met else "Check your failed attempts and submit them to DeepFind") if OPEN else
                                ("Now that you're done, please check your failed attempts" if p["done"] else "Please check your failed attempts")), "",
                      "It helps the world and the research community: nobody has to repeat them. All rights stay yours." + ("" if OPEN else " Submitting to DeepFind is not open yet. Checked, they are ready for when it is."), ""]
                o += [f"- {'NEW, not checked yet: ' if d['new'] else ''}{i}: {d['values']['summary']} ({RESULT.get(d['values']['counts_against_claim'], 'its answer is not filled in')}; {len(d['ticks'])} of 4 judgement calls checked by you)" for i, d in D] + [""]
            for g in dict.fromkeys(r["group"] for r in R):
                o += [f"## {g}", ""] + [f"- {r['name']}: {STATE_WORDS[r['state']]}{', only just' if r.get('only_just') else ''}{' (next)' if r['next'] else ''}. {r['why']}" + (f" {r['only_just']}" if r.get("only_just") and r["state"] == "ruled_out" else "") + (f" [{', '.join(r['ids'])}]" if r["ids"] else "") for r in R if r["group"] == g] + [""]
            if not R: o += ["Your AI has not drawn this plan's map yet.", ""]
            if x:
                o += [f"## Next experiment, proposed by your AI, not from DeepFind: {x['title']}", "", f"- What it does: {x['what']}"] + [f"- Record used: {z['id']}: {z['why']}" for z in x["used"]] + [f"- Rejected: {z['id']}: {z['why']}" for z in x["rejected"]] + [f"- Fails if: {x['fails_if']}"] + ([f"- Cannot run until: {x['needs']}"] if x.get("needs") else [])
                w = p["map"]["answer"]; o += [f"- Your answer: {ff.ANSWERS[w['choice']]}{': ' + w['note'] if w['note'] else ''}" if w else "- To answer, say: run it, change it (and how), or not this one", ""]
            D = {i: d for i, d in s["drafts"].items() if d["deposit"]}
            if D: o += ["## Already on DeepFind", ""] + [f"- {i}: {d['values']['summary']} ({where(d)})" for i, d in D.items()] + [""]
            if p["dropped"]: o += [f"Ideas dropped or waiting: {len(p['dropped'])}. Ask to see them.", ""]
        elif v == "draft":
            d = s["drafts"][a]; V = d["values"]; o += [f"# Failed attempt draft {a}", "", "Not a DeepFind record. " + ("Added by you." if d["by"] == "you" else f"Written by {d['by']}, your own AI agent.") + " DeepFind has not seen or checked it.", "",
                f"{d['where'].capitalize()}, {where(d)}.", "", f"In one line: {V['summary']}", "", f"## Four judgement calls to check ({len(d['ticks'])} of 4 checked)", ""]
            for k in CALLS: o += [f"- {C[k][0]} {name(k, V[k])}. {'Reason: ' + d['why'][k] if d['why'][k] else 'No reason was given.'} {'You checked this.' if k in d['ticks'] else 'Not checked yet.'}"]
            o += [""] + [f"{t}: {V[k] or 'not filled in'}" for k, t in (("claim", "Claim it tested"), ("tested_on", "Tested on"), ("method", "What was done"), ("outcome", "What happened"), ("reproducibility", "How often it was seen"))]
            if d["rest"]: o += ["", "## Everything else in the draft", ""] + [f"- {k}: {x}" for k, x in d["rest"]]
            o += ["", "Files it was written from: " + (", ".join(d["files_read"]) or "not listed"), "", "To change or check any of it, say which and how."]
        elif v == "dropped":
            o += [f"# Ideas dropped in plan {int(a):03d}", ""]
            for y in plan(int(a))["dropped"]:
                o += [f"## {y['idea']}", "", {"waiting": "Waiting for your answer: drop it, or run it anyway?", "dropped": "Not run.", "run_anyway": "To be run anyway, as you said."}[y["state"]], "", f"- On: {y['on']}", f"- It matches {y['id']} ({y['link']})", f"- From DeepFind, what was done: {y['their_method']}", f"- From DeepFind, on: {y['their_on']}", f"- From DeepFind, what happened: {y['found']}"] + ([f"- The source's advice: {y['advice']}"] if y["advice"] else []) + [f"- Your AI's reading, may be wrong: {y['reading']}", ""]
            if not plan(int(a))["dropped"]: o += ["None."]
        elif v == "changed":
            o += ["# Submitted attempts that changed here since", ""] + [f"- {i}: {d['values']['summary']} ({where(d)}). Changed: {', '.join(FIELD_WORDS[k] for k in d['deposit']['fields']) or 'something not shown on the card'}" for i, d in s["drafts"].items()] + ["", "Submitting updates is not open yet."]
            if not s["drafts"]: o = ["None of your submitted failed attempts has changed here."]
        elif v == "notes":
            f = s["found"][a]; o += [f"# {len(f['items'])} failed attempts found in {a}", "", "Your AI filled these in. Check each one. Empty means your notes do not say.", ""]
            for x in f["items"]: o += [f"## {x['name']}", ""] + [f"- {t}: {x[k] or 'EMPTY'}" for k, t in (("claim", "What you expected"), ("tested_on", "Tested on"), ("method", "How"), ("outcome", "What happened"), ("field", "Field"), ("year", "Year"))] + [f"- {C[k][0]} {name(k, x[k]) if x[k] else 'EMPTY'}" for k in CALLS] + [f"- Who did the work: {dict(humans='people', ai_agent='an AI', mixed='both').get(x['performed_by'], 'EMPTY')}", ""]
            if f["added"]: o += [f"Added as {', '.join(f['added'])}."]
        else: raise Problem("adding a failed attempt in words is a conversation: ask the add-failed-attempt skill's questions in the chat")
        return "\n".join(o).rstrip() + "\n"


RESULT = {"yes": "counts against the claim", "unclear": "result not settled", "no": "does not count against the claim"}
STATE_WORDS = {"met": "met its bar", "check_done": "fact-finding, not an attempt", "open": "open", "unexplored": "unexplored", "tried": "tried, not settled", "ruled_out": "ruled out, as tested"}
CALL_WORDS = {"counts_against_claim": ("Does it count against the claim?", {"yes": "Yes", "unclear": "Unclear", "no": "No"}),
              "failure_type": ("What kind of failure?", {"null_result": "No effect found", "opposite_result": "The opposite effect", "failed_replication": "Did not replicate", "failed_reproduction": "Did not reproduce", "stopped_early": "Stopped early", "method_dead_end": "Method dead end", "abandoned": "Dropped before a real test"}),
              "failure_layer": ("Where did it fail?", {"implementation": "The code broke down", "communication": "The task was misread", "method": "The method did not work", "hypothesis": "The idea is contradicted", "measurement": "The measure could not tell"}),
              "transferability": ("Would it fail elsewhere too?", {"broad": "Expected to", "setup_bound": "Not necessarily, tied to this setup", "sample_bound": "Not necessarily, tied to this sample", "unknown": "Cannot say"})}
FIELD_WORDS = {"summary": "the one-line summary", "claim": "the claim", "tested_on": "what it was tested on", "method": "what was done", "outcome": "what happened", "reproducibility": "how often it was seen",
               **{k: v[0].rstrip("?").lower() for k, v in CALL_WORDS.items()}}


def title(F, start):
    """a name that tells one plan's page from another's (26 Dec 2026: every page was called DeepFind)"""
    v, _, a = start.partition("/")
    if v in ("plan", "dropped"):
        d = F.plan(int(a)); q = ff.load(d / "plan.json")["question"]      # 27 Dec 2026: a long question was cut in mid-sentence; its short name is whole
        q = q if len(q) <= 60 else re.sub(r"^plan-\d+-", "", d.name).replace("-", " ")
        return f"DeepFind plan {int(a):03d}: {q}" if v == "plan" else f"DeepFind plan {int(a):03d}: ideas dropped"
    return {"draft": f"DeepFind failed attempt {a}", "add": "DeepFind: add a failed attempt", "notes": f"DeepFind: from notes {a}", "changed": "DeepFind: changed attempts"}[v]


def page(start, nonce, data=None, name="DeepFind"):
    t = (HERE / "cards" / "cards.html").read_text(encoding="utf-8"); font = base64.b64encode((HERE / "cards" / "DeepFindSans.woff2").read_bytes()).decode()
    parts = {"TITLE": html.escape(name), "NONCE": nonce, "FONT": font, "START": json.dumps(start).replace("<", "\\u003c"),
             "PAGE": json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")}
    return re.sub(r"\{\{(TITLE|NONCE|FONT|START|PAGE)\}\}", lambda m: parts[m[1]], t).encode()


def serve(root, start):
    cards = Cards(root); token = secrets.token_urlsafe(24); last = [time.monotonic()]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def answer(self, code, body, kind="text/plain; charset=utf-8", nonce=None):
            body = body if isinstance(body, bytes) else body.encode(); self.send_response(code)
            csp = "default-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
            if nonce: csp += f"; script-src 'nonce-{nonce}'; style-src 'nonce-{nonce}'; font-src data:; connect-src 'self'"
            for k, x in {"Content-Type": kind, "Content-Length": str(len(body)), "Content-Security-Policy": csp, "Cache-Control": "no-store",
                         "Referrer-Policy": "no-referrer", "X-Content-Type-Options": "nosniff", "Cross-Origin-Resource-Policy": "same-origin"}.items(): self.send_header(k, x)
            try: self.end_headers(); self.wfile.write(body)
            except ConnectionError: pass        # the browser moved on before the answer came

        def allowed(self, what):
            """This computer, this port, the secret address. A web page elsewhere cannot reach the folder."""
            ok = self.headers.get("Host") == f"127.0.0.1:{port}" and hmac.compare_digest(self.path.encode(), f"/{token}/{what}".encode())
            if ok: last[0] = time.monotonic()
            return ok

        def do_GET(self):
            try:
                if self.allowed(""): n = secrets.token_urlsafe(16); self.answer(200, page(start, n), "text/html; charset=utf-8", n)
                elif self.allowed("state"): self.answer(200, json.dumps(cards.state(), ensure_ascii=False), "application/json")
                else: self.answer(404, "Not found")
            except (OSError, ValueError, Problem) as x: self.answer(500, f"The folder cannot be read: {x}")

        def do_POST(self):
            if not self.allowed("do"): return self.answer(404, "Not found")
            size = self.headers.get("Content-Length", "")
            if self.headers.get("Origin") != f"http://127.0.0.1:{port}" or self.headers.get("Content-Type") != "application/json" \
                    or not size.isdigit() or int(size) > 10_000_000: return self.answer(403, "Refused")
            try:
                b = json.loads(self.rfile.read(int(size))); r = cards.run(b)
                self.answer(200, json.dumps({k: r[k] for k in ("plan", "ids", "notes", "back") if k in r}), "application/json")
            except Problem as x: self.answer(400, f"Not saved: {x}")
            except (OSError, ValueError, KeyError, TypeError, AttributeError, StopIteration, IndexError) as x: self.answer(400, f"Not saved: {type(x).__name__}: {x}")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler); port = srv.server_address[1]

    def idle():
        while time.monotonic() - last[0] < IDLE: time.sleep(5)
        srv.shutdown()
    threading.Thread(target=idle, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/{token}/"


def start_apart(root, start):
    """Starts the card as a program of its own and gives its link. 23 Dec 2026: run inside Claude Code, it held up /exit with
    "background work is running", and nobody could know that this was only the card."""
    how = {"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": subprocess.DEVNULL, "cwd": tempfile.gettempdir(), "close_fds": True}
    cmd = [sys.executable, str(HERE / "deepfind_cards.py"), "--serve", str(root), start]
    if os.name == "nt":
        flags = 0x00000008 | 0x00000200         # DETACHED_PROCESS, CREATE_NEW_PROCESS_GROUP
        try: p = subprocess.Popen(cmd, creationflags=flags | 0x01000000, **how)       # CREATE_BREAKAWAY_FROM_JOB, not allowed everywhere
        except OSError: p = subprocess.Popen(cmd, creationflags=flags, **how)
    else: p = subprocess.Popen(cmd, start_new_session=True, **how)
    url = p.stdout.readline().decode().strip(); p.stdout.close()
    if not url.startswith("http://127.0.0.1:"): raise Problem("the card could not be started. Use --text, or --page with a file.")
    p.returncode = 0        # it lives on by itself: nothing here waits for it
    return url


def serve_apart(root, start):
    srv, url = serve(root, start); print(url, flush=True)
    null = os.open(os.devnull, os.O_WRONLY); os.dup2(null, 1); os.close(null)          # lets go of the command that started it
    srv.serve_forever(); return 0


def own_drafts(F, start):
    """a line for the AI's answer when it wrote a plan's drafts itself (30 Dec 2026: one of six runs said so and never offered the separate agent)"""
    v, _, a = start.partition("/")
    if v != "plan": return ""
    mine = []
    for i, f, w in F.drafts():
        if w != f"plan {int(a):03d}": continue
        o = ff.load(f).get("outcome"); o = str(o.get("description") or "") if isinstance(o, dict) else ""
        if re.search(r"(?i)\bagent\b[^.]*\bran\b[^.]*\bwrote\b|\bwritten by the (?:same )?agent that ran\b", o): mine.append(i)
    return f"You wrote {len(mine)} of this plan's drafts yourself ({', '.join(mine)}). Say so in your answer, and offer once that a separate agent, which has not seen your reasoning, can write them instead if the person says so." if mine else ""


def main(argv):
    if argv[:1] == ["--serve"] and len(argv) == 3: return serve_apart(Path(argv[1]), argv[2])
    root = None; quiet = "--no-open" in argv; argv = [a for a in argv if a != "--no-open"]
    if "--root" in argv:
        k = argv.index("--root"); root = argv[k + 1]; argv = argv[:k] + argv[k + 2:]
    out = None; words = "--text" in argv; argv = [a for a in argv if a != "--text"]
    if "--page" in argv: k = argv.index("--page"); out = Path(argv[k + 1]).resolve(); argv = argv[:k] + argv[k + 2:]
    if argv[:1] == ["apply"] and len(argv) == 2:
        said = Cards(ff.find_root(root)).apply(Path(argv[1]).read_text(encoding="utf-8")); print("\n".join(said)); return 1 if any(x.startswith("Not saved") for x in said) else 0
    if not argv or (argv[0], len(argv)) not in {("plan", 2), ("draft", 2), ("dropped", 2), ("add", 1), ("notes", 2), ("changed", 1)}: raise Problem(__doc__)
    if argv[0] in ("plan", "dropped") and not argv[1].isdigit(): raise Problem("give the plan's number")
    F = ff.Folder(ff.find_root(root))
    if argv[0] == "add": F.project(make=True)
    if argv[0] in ("plan", "dropped"): F.plan(int(argv[1])); argv[1] = str(int(argv[1]))
    if argv[0] == "draft" and argv[1] not in {i for i, *_ in F.drafts()}: raise Problem(f"there is no failed attempt {argv[1]} in this project")
    if argv[0] == "notes" and argv[1] not in {i for i, _, g in F.notes() if g}: raise Problem(f"nothing has been found in {argv[1]} yet; run the folder script's found first")
    start = "/".join(argv)
    if words: print(Cards(F.top.parent).words(start), end=""); return 0
    if out:
        if F.top in out.parents: raise Problem("write the page outside the deepfind/ folder")
        out.write_bytes(page(start, "page", Cards(F.top.parent).for_page(start), title(F, start)))
        print(f"{out}\nIt holds only this view, unpublished work included: keep its link private. Read it first if the tool you publish with asks you to, then publish or send it exactly as it is: never rewrite it.\nTitle for the page: {title(F, start)}")
        if Path(tempfile.gettempdir()).resolve() in out.parents: print("This is a temporary folder, and some publishing tools refuse files from there. If yours does, make the page again in the project's folder, outside deepfind/.")
        if own_drafts(F, start): print(own_drafts(F, start))
        return 0
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true": raise Problem("This session runs in the cloud, so the person's browser cannot open the live card. Use --page and give them a private link, or --text.")
    url = start_apart(F.top.parent, start)
    print(f"The card is open in the browser of this computer:\n{url}\nOnly this computer can open that link. Nothing is uploaded. It closes after 30 minutes without use.", flush=True)
    if own_drafts(F, start): print(own_drafts(F, start), flush=True)
    if not quiet: webbrowser.open(url)
    return 0


if __name__ == "__main__":
    for out in (sys.stdout, sys.stderr): out.reconfigure(encoding="utf-8", errors="replace")   # Windows prints in its own code page otherwise
    try: sys.exit(main(sys.argv[1:]))
    except Problem as e: sys.exit(str(e))
