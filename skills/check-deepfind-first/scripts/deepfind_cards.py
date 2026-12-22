#!/usr/bin/env python3
"""Opens a project's deepfind/ folder as DeepFind's cards, in the browser of this computer only.

    deepfind_cards.py plan <number>        the plan's map, the next experiment, its failed attempts
    deepfind_cards.py draft <draft ID>     one failed attempt, to read, correct and check
    deepfind_cards.py dropped <number>     ideas a DeepFind record rules out, and those waiting for an answer
    deepfind_cards.py add                  add a failed attempt from elsewhere
    deepfind_cards.py notes <notes ID>     the failed attempts your AI found in notes, to check
    deepfind_cards.py changed              submitted attempts that changed here since

Add --root <folder> to say where the project is, and --no-open to print the link only. It listens on 127.0.0.1 at a random
port and a secret address, reads and writes the deepfind/ folder, and makes no outside request. It closes after 30 minutes
without use. Standard library only."""
import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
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
                "files_read": [str(z) for z in files] if isinstance(files, list) else [], "curator": str(x.get("curator") or "")}

    def state(self):
        F = self.F; dep = F.deposits(); drafts, unreadable = {}, []
        for i, f, w in F.drafts():
            try: drafts[i] = self.view(i, f, w, dep)
            except (OSError, ValueError, Problem, AttributeError, TypeError, KeyError) as x: unreadable.append(f"{i}: {x}")
        plans = [{"n": n, "question": ff.load(d / "plan.json")["question"], "map": F.read_map(d), "dropped": F.read_dropped(d)} for n, d in F.plans()]
        found = {i: {"items": g["found"], "added": g["added"]} for i, _, g in F.notes() if g}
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
            v = check_values(b["values"], split(d)); n = join(d, v)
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
    def answer(self, b): self.F.answer(b["plan"], b["title"], b["choice"], b["note"]); return {}
    def answer_dropped(self, b): self.F.answer_dropped(b["plan"], b["index"], b["choice"]); return {}

    DO = {"save_draft": save_draft, "new_plan": new_plan, "add": add, "add_found": add_found, "notes": notes, "answer": answer, "answer_dropped": answer_dropped}


def page(start, nonce):
    t = (HERE / "cards" / "cards.html").read_text(encoding="utf-8"); font = base64.b64encode((HERE / "cards" / "DeepFindSans.woff2").read_bytes()).decode()
    parts = {"NONCE": nonce, "FONT": font, "START": json.dumps(start).replace("<", "\\u003c")}
    return re.sub(r"\{\{(NONCE|FONT|START)\}\}", lambda m: parts[m[1]], t).encode()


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
                b = json.loads(self.rfile.read(int(size))); f = Cards.DO.get(b["do"])
                if not f: raise Problem("the card asked for something unknown")
                self.answer(200, json.dumps(f(cards, b)), "application/json")
            except Problem as x: self.answer(400, f"Not saved: {x}")
            except (OSError, ValueError, KeyError, TypeError, AttributeError) as x: self.answer(400, f"Not saved: {type(x).__name__}: {x}")

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler); port = srv.server_address[1]

    def idle():
        while time.monotonic() - last[0] < IDLE: time.sleep(5)
        srv.shutdown()
    threading.Thread(target=idle, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}/{token}/"


def main(argv):
    root = None; quiet = "--no-open" in argv; argv = [a for a in argv if a != "--no-open"]
    if "--root" in argv:
        k = argv.index("--root"); root = argv[k + 1]; argv = argv[:k] + argv[k + 2:]
    if not argv or (argv[0], len(argv)) not in {("plan", 2), ("draft", 2), ("dropped", 2), ("add", 1), ("notes", 2), ("changed", 1)}: raise Problem(__doc__)
    if argv[0] in ("plan", "dropped") and not argv[1].isdigit(): raise Problem("give the plan's number")
    F = ff.Folder(ff.find_root(root))
    if argv[0] == "add": F.project(make=True)
    if argv[0] in ("plan", "dropped"): F.plan(int(argv[1])); argv[1] = str(int(argv[1]))
    if argv[0] == "draft" and argv[1] not in {i for i, *_ in F.drafts()}: raise Problem(f"there is no failed attempt {argv[1]} in this project")
    if argv[0] == "notes" and argv[1] not in {i for i, _, g in F.notes() if g}: raise Problem(f"nothing has been found in {argv[1]} yet; run the folder script's found first")
    if os.environ.get("CLAUDE_CODE_REMOTE") == "true": raise Problem("This session runs in the cloud, so the person's browser cannot open the card. Show it in the chat, in plain words.")
    srv, url = serve(F.top.parent, "/".join(argv))
    print(f"The card is open in the browser of this computer:\n{url}\nOnly this computer can open that link. Nothing is uploaded. It closes after 30 minutes without use.", flush=True)
    if not quiet: webbrowser.open(url)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return 0


if __name__ == "__main__":
    try: sys.exit(main(sys.argv[1:]))
    except Problem as e: sys.exit(str(e))
