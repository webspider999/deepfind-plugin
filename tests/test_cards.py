"""The cards' data and its limits. The browser checks run in DeepFind's workspace."""
import importlib.util, json, re, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).parents[1]; S = ROOT / "skills/check-deepfind-first/scripts"; sys.path.insert(0, str(S))
import deepfind_folder as ff, deepfind_cards as dc

ROUTE = {"group": "g", "name": "n", "state": "open", "ids": [], "why": "w"}
@pytest.fixture
def F(tmp_path): (tmp_path / "p").mkdir(); f = ff.Folder(tmp_path / "p"); f.new_plan("Q?", "q"); return f
def give(F, tmp_path, obj, cmd="set_map", n=1): p = tmp_path / "x.json"; p.write_text(json.dumps(obj)); return getattr(F, cmd)(n, p)
def template():
    t = (ROOT / "skills/record-failed-attempt/SKILL.md").read_text(); return json.loads(re.search(r"```json\n(.*?)\n```", t, re.S)[1])

def test_the_version_is_the_same_everywhere():
    v = json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"]
    for f in ("skills/check-deepfind-first/SKILL.md", "skills/record-failed-attempt/SKILL.md", "agents/failure-curator.md"):
        assert set(re.findall(r"(?:plugin|version) (0\.\d+\.\d+)", (ROOT / f).read_text())) == {v}, f
    name = json.loads((ROOT / ".claude-plugin/marketplace.json").read_text())["name"]
    assert f"deepfind@{name}" in (ROOT / "README.md").read_text() and name in (ROOT / "skills/check-deepfind-first/SKILL.md").read_text()

def test_the_template_follows_the_skills_own_rules():
    """Web asked, 22 Dec 2026: the old example said yes for one run, gave advice, and held an empty field"""
    d = template(); v = dc.split(d)
    assert d["counts_against_claim"] == "unclear" and v["failure_layer"] == "measurement" and "advice" not in d and "null" not in json.dumps(d).replace("null_result", "")
    assert set(d["draft"]["why"]) == set(ff.CALLS) and all(v[k] in ok for k, ok in ff.CALLS.items())
    assert not re.search(r"lean|probabl|likely", " ".join(d["draft"]["why"].values()))

@pytest.mark.parametrize("bad, says", [
    ({**ROUTE, "state": "dead"}, "state is one of"), ({**ROUTE, "state": "ruled_out"}, "needs the ID"), ({**ROUTE, "ids": ["DF900000000001"]}, "neither"),
    ({**ROUTE, "ids": ["DRAFT-20261222-000000"]}, "neither"), ({**ROUTE, "state": "met", "why": "it worked"}, "numbers"), ({**ROUTE, "state": "ruled_out", "ids": ["DF000000043457"], "next": True}, "never on a route"),
    ({**ROUTE, "why": "x --> y"}, "may not hold"), ({**ROUTE, "extra": 1}, "only group")])
def test_a_map_that_would_mislead_is_refused(F, tmp_path, bad, says):
    with pytest.raises(ff.Problem, match=says): give(F, tmp_path, {"routes": [bad], "next": None})
    assert F.read_map(F.plan(1))["routes"] == []

def test_an_unclear_attempt_cannot_rule_a_route_out(F, tmp_path):
    i, f = F.new_draft(1, "a"); f.write_text(json.dumps({**template()}))
    with pytest.raises(ff.Problem, match="does not count against"): give(F, tmp_path, {"routes": [{**ROUTE, "state": "ruled_out", "ids": [i]}], "next": None})
    give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": None}); assert "Tried, not settled" in (F.plan(1) / "plan.md").read_text() and F.check() == []

def test_a_map_changed_by_hand_is_noticed_and_the_rest_of_the_plan_is_kept(F, tmp_path):
    give(F, tmp_path, {"routes": [ROUTE], "next": None}); p = F.plan(1) / "plan.md"; p.write_text(p.read_text() + "\nMy own note.\n"); assert F.check() == []
    p.write_text(p.read_text().replace("- g: n", "- g: changed")); assert "changed by hand" in F.check()[0]
    give(F, tmp_path, {"routes": [ROUTE], "next": None}); assert F.check() == [] and "My own note." in p.read_text()

def test_an_answer_belongs_to_the_proposal_it_was_given_for(F, tmp_path):
    p = {"title": "t", "what": "w", "used": [], "rejected": [], "fails_if": "f"}; give(F, tmp_path, {"routes": [ROUTE], "next": p}); F.answer(1, "t", "run", "")
    give(F, tmp_path, {"routes": [ROUTE, ROUTE], "next": p}); assert "Run it" in F.answers()[0]
    give(F, tmp_path, {"routes": [ROUTE], "next": {**p, "what": "another thing"}}); assert F.answers() == []
    with pytest.raises(ff.Problem, match="changed the proposal"): F.answer(1, "old", "run", "")

def test_ticks_do_not_make_a_submitted_attempt_look_changed(F):
    i, f = F.new_draft(1, "a"); f.write_text(json.dumps(template())); F.deposited(i, "DF000000043457", "1"); C = dc.Cards(F.top.parent)
    v = C.state()["drafts"][i]; assert v["deposit"]["changed"] is False
    C.save_draft({"id": i, "seen": v["seen"], "values": v["values"], "ticks": {"failure_type": True}}); v = C.state()["drafts"][i]; assert v["ticks"] == {"failure_type": True} and not v["deposit"]["changed"]
    C.save_draft({"id": i, "seen": v["seen"], "values": {**v["values"], "method": "other"}, "ticks": {}}); assert C.state()["drafts"][i]["deposit"]["fields"] == ["method"]

def test_no_live_card_opens_in_the_cloud(F, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    with pytest.raises(ff.Problem, match="runs in the cloud"): dc.main(["plan", "1", "--root", str(F.top.parent), "--no-open"])

def message(F, *actions, project=None):
    t = json.dumps({"project": project or F.project()["project"], "actions": actions}); h = 0x811C9DC5
    for c in t.encode(): h = (h ^ c) * 0x01000193 & 0xFFFFFFFF
    return f"Save this.\n\nDEEPFIND-CARD {t} #{h:08x}\n"

def test_a_page_holds_only_what_it_shows(F, tmp_path, monkeypatch):
    """a page can leave this computer, so another plan's unpublished work must not be in it"""
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true"); F.new_plan("A secret second question?", "s"); o = tmp_path / "c.html"; R = ["--root", str(F.top.parent)]
    i, f = F.new_draft(2, "a"); f.write_text(json.dumps({**template(), "id": i})); assert dc.main(["plan", "1", "--page", str(o), *R]) == 0
    h = o.read_text(); assert "Q?" in h and "secret second" not in h and i not in h and "{{" not in h and not re.search(r"""(src|href)=["']?https?:|@import|fetch\(['"]https?:""", h)
    assert dc.main(["draft", i, "--page", str(o), *R]) == 0 and i in o.read_text() and "Q?" not in o.read_text()
    with pytest.raises(ff.Problem, match="outside"): dc.main(["plan", "1", "--page", str(F.top / "c.html"), *R])

def test_a_pages_message_is_saved_once_and_only_as_written(F, tmp_path):
    C = dc.Cards(F.top.parent); m = message(F, {"do": "new_plan", "question": "New?", "uid": "a1a1a1a1a1a1"}, {"do": "answer", "plan": 1, "choice": "run", "note": "", "uid": "a2a2a2a2a2a2"})
    with pytest.raises(ff.Problem, match="changed on the way"): C.apply(m.replace("New?", "Old?"))
    with pytest.raises(ff.Problem, match="another project"): C.apply(message(F, project="other"))
    with pytest.raises(ff.Problem, match="no card message"): C.apply("hello")
    said = C.apply(m); assert said[0] == "Saved: the new plan, plan 002" and said[1].startswith("Not saved: your answer on plan 1") and len(F.plans()) == 2
    assert C.apply(m)[0].startswith("Saved before") and len(F.plans()) == 2 and F.check() == []

def test_a_draft_changed_since_the_page_was_made_is_not_overwritten(F):
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps({**template(), "id": i})); v = C.state()["drafts"][i]
    b = {"do": "save_draft", "id": i, "seen": v["seen"], "values": {**v["values"], "method": "from the page"}, "ticks": {}, "uid": "b1b1b1b1b1b1", "before": []}
    f.write_text(json.dumps({**json.loads(f.read_text()), "outcome": "changed by the agent"})); assert C.apply(message(F, b))[0].startswith("Not saved") and "changed by the agent" in f.read_text()

def test_every_view_has_words(F, tmp_path):
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps({**template(), "id": i})); give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": None})
    assert "tried, not settled" in C.words("plan/1"); w = C.words("draft/" + i); assert "Not a DeepFind record" in w and "0 of 4 checked" in w and "None" not in w
    assert "None" in C.words("dropped/1") and "has changed here" in C.words("changed")
    for k, v in dc.CALL_WORDS.items(): assert set(v[1]) == set(ff.CALLS[k])

def test_a_new_draft_stands_apart_until_the_person_answers_or_checks_it(F, tmp_path):
    """Web, 22 Dec 2026: "it isn't obvious that it's my new draft, what if there were other drafts from before?" """""
    C = dc.Cards(F.top.parent); nxt = {"title": "t", "what": "w", "used": [], "rejected": [], "fails_if": "f"}
    def run(name, title): i, f = F.new_draft(1, name); f.write_text(json.dumps(template())); give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": {**nxt, "title": title}}); return i
    new = lambda: {i for i, d in C.state()["drafts"].items() if d["new"]}
    a = run("a", "one"); assert new() == {a}; assert ff.main(["answer", "1", "run", "--root", str(F.top.parent)]) == 0
    b = run("b", "two"); assert new() == {b}; w = C.words("plan/1"); assert w.index("NEW, not checked yet: " + b) < w.index("- " + a)
    v = C.state()["drafts"][b]; C.save_draft({"id": b, "seen": v["seen"], "values": v["values"], "ticks": {k: True for k in ff.CALLS}}); assert new() == set() and F.check() == []

def test_the_ai_is_told_what_the_person_checked_and_changed_in_a_draft(F, tmp_path):
    """Web's Windows run, 23 Dec 2026: he had checked all four calls; `answers` said only "Run it" """
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps(template())); give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": None})
    assert F.answers() == []; every = {k: True for k in ff.CALLS}
    def save(uid, **new): v = C.state()["drafts"][i]; C.run({"do": "save_draft", "uid": uid, "id": i, "seen": v["seen"], "values": {**v["values"], **new}, "ticks": every})
    save("a" * 12); assert F.answers() == [f"plan 001, {i}: the person checked 4 of 4 judgement calls; changed nothing"]
    old = C.state()["drafts"][i]["values"]["counts_against_claim"]; new = "no" if old != "no" else "yes"
    save("b" * 12, counts_against_claim=new, claim="Another claim, in his words."); a = F.answers()[0]
    assert f"counts_against_claim is now {new} (was {old})" in a and "the claim was reworded" in a and "failure_type" not in a
    C.run({"do": "undo", "of": ["b" * 12], "uid": "c" * 12}); assert F.answers()[0].endswith("changed nothing")
    C.run({"do": "undo", "of": ["a" * 12], "uid": "d" * 12}); assert F.answers() == []

def test_a_check_is_not_a_success(F, tmp_path):
    """Web's Windows run, 23 Dec 2026: "Congrats! Find which flowers are always missed met its bar", with no gain at all"""
    look = {**ROUTE, "name": "Find which flowers are always missed", "state": "check_done", "ids": [], "why": "Raw 5-NN misses 5 of 150 flowers.", "next": False}
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps(template())); give(F, tmp_path, {"routes": [look, {**ROUTE, "name": "b", "next": False}], "next": None})
    w = C.words("plan/1"); assert "Congrat" not in w and "Now that" not in w and "fact-finding, not an attempt" in w and "Fact-finding, not an attempt" in (F.plan(1) / "plan.md").read_text()
    for bad in ({**look, "why": "It was looked at."}, {**look, "next": True}):
        with pytest.raises(ff.Problem): give(F, tmp_path, {"routes": [bad], "next": None})

def test_a_finished_plan_asks_for_its_failed_attempts(F, tmp_path):
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps({**template(), "id": i})); done = lambda: C.state()["plans"][0]["done"]
    give(F, tmp_path, {"routes": [{**ROUTE, "ids": [i]}], "next": None}); assert not done() and "Now that you're done" not in C.words("plan/1")
    C.finish({"plan": 1}); assert done() and "Now that you're done" in C.words("plan/1") and "done with it" in F.answers()[0]
    give(F, tmp_path, {"routes": [ROUTE], "next": {"title": "t", "what": "w", "used": [], "rejected": [], "fails_if": "f"}}); assert not done()
    give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": None}); assert done()

def test_everything_done_in_a_card_can_be_taken_back(F, tmp_path):
    """Web, 22 Dec 2026: "There is no undo so now you're stuck in this way and can't change anything" """
    C = dc.Cards(F.top.parent); i, f = F.new_draft(1, "a"); f.write_text(json.dumps(template())); give(F, tmp_path, {"routes": [ROUTE], "next": {"title": "t", "what": "w", "used": [], "rejected": [], "fails_if": "f"}})
    files = lambda: {str(x): x.read_bytes() for x in F.top.rglob("*") if x.is_file() and x.name not in (".lock", "from-cards.json") and "taken-back" not in str(x)}
    was = files(); v = C.state()["drafts"][i]; u = lambda n: f"{n:012x}"; back = lambda n: C.run({"do": "undo", "of": [u(n)], "uid": u(99)})
    at = {**{k: "some text of twenty letters" for k in ("claim", "tested_on", "method", "outcome")}, "field": "Computer Science", "year": "2026", "performed_by": "humans", "failure_type": "null_result", "counts_against_claim": "no", "failure_layer": "method", "transferability": "unknown"}
    for n, b in enumerate(({"do": "answer", "plan": 1, "title": "t", "choice": "run", "note": ""}, {"do": "finish", "plan": 1, "on": True}, {"do": "save_draft", "id": i, "seen": v["seen"], "values": v["values"], "ticks": {k: True for k in ff.CALLS}}, {"do": "add", "plan": 1, "attempt": at})):
        C.run({**b, "uid": u(n)}); assert files() != was; assert back(n) == {"back": 1}; now = files()
        if b["do"] == "add": now = {k: json.loads(x) if k.endswith("card.json") else x for k, x in now.items()}; assert len(list(F.top.rglob("taken-back/*.json"))) == 1 and set(now) == set(was)
        else: assert now == was, b
    assert back(0) == {"back": 0} and F.check() == []
    C.run({"do": "save_draft", "id": i, "seen": v["seen"], "values": v["values"], "ticks": {k: True for k in ff.CALLS}, "uid": u(7)}); f.write_text(f.read_text() + " ")
    with pytest.raises(ff.Problem, match="changed again since"): back(7)

def test_notes_for_a_known_plan_open_on_that_plan(F, tmp_path):
    F.new_plan("Second?", "s"); i = F.give_notes("tried it"); p = tmp_path / "f.json"
    p.write_text(json.dumps({"plan": 2, "found": [{"name": "one"}]})); F.found(i, p); C = dc.Cards(F.top.parent); assert C.state()["found"][i]["plan"] == 2
    p.write_text(json.dumps({"plan": 9, "found": [{"name": "one"}]}))
    with pytest.raises(ff.Problem): F.found(i, p)

def test_the_card_runs_on_by_itself(F):
    """Web, 23 Dec 2026: "it says background work is running when I try to exit." """
    import os, signal, subprocess, time, urllib.request
    t = time.monotonic(); r = subprocess.run([sys.executable, str(Path(dc.__file__)), "plan", "1", "--no-open", "--root", str(F.top.parent)], capture_output=True, text=True, timeout=30, env={k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_REMOTE"})
    url = next(x for x in r.stdout.split() if x.startswith("http://")); assert r.returncode == 0 and time.monotonic() - t < 20      # the command has ended, its output is closed
    assert b"DeepFind" in urllib.request.urlopen(url).read()
    pid = next(int(p.name) for p in Path("/proc").iterdir() if p.name.isdigit() and str(F.top.parent).encode() in (p / "cmdline").read_bytes() and b"--serve" in (p / "cmdline").read_bytes()) if Path("/proc").exists() else None
    if pid: assert os.getsid(pid) == pid != os.getsid(0); os.kill(pid, signal.SIGTERM)

def test_a_new_wording_is_not_a_change_by_hand(F, tmp_path, monkeypatch):
    """Web's Windows run, 23 Dec 2026: after an update `check` said his map "was changed by hand" """
    look = {**ROUTE, "state": "check_done", "why": "5 of 150 are missed."}
    monkeypatch.setitem(ff.STATES, "check_done", "Check done (not a gain)"); give(F, tmp_path, {"routes": [look], "next": None}); monkeypatch.undo()
    assert F.check() == []; f = F.plan(1) / "plan.md"; f.write_text(f.read_text().replace("5 of 150", "9 of 150")); assert "changed by hand" in F.check()[0]


def test_a_persons_note_keeps_its_own_full_stop_and_gets_no_second():
    """24 Dec 2026: a "Change it" note ending in a full stop read "...run 1.. Tell your AI to go on." The card's own code, run"""
    import re, shutil, subprocess
    page = (ROOT / "skills/check-deepfind-first/scripts/cards/cards.html").read_text(encoding="utf-8")
    stop = re.search(r"^const stop=.*$", page, re.M).group()
    line = re.search(r"if\(A\)say\(st,(.*?)\+TELL\.trim\(\)\)", page).group(1)
    if not shutil.which("node"):
        import pytest
        pytest.skip("no node here")
    for note, want in (("Keep the seed of run 1.", "Keep the seed of run 1. "), ("Use 10 folds", "Use 10 folds. "), ("Why 5?", "Why 5? "),
                       ('Call it "run 1."', 'Call it "run 1." '), ("Wait\u2026", "Wait\u2026 "), ("Two folds. ", "Two folds. ")):
        js = f"{stop}\nconst said={{change:'Change it',run:'Run it'}};let A={{choice:'change',note:{__import__('json').dumps(note)}}};console.log(JSON.stringify({line}))"
        out = __import__("json").loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
        assert out == "You said: change it: " + want, out
    js = f"{stop}\nconst said={{run:'Run it'}};let A={{choice:'run',note:''}};console.log(JSON.stringify({line}))"
    assert __import__("json").loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout) == \
        "You said: run it. Press it again to take it back. "


# --- 26 Dec 2026: the spinal fluid run on Web's Mac (0.2.5) and what it reported
MET = {**ROUTE, "state": "met", "why": "Gain 0.060 (0.025 to 0.094)."}
REP = {"status": "reported", "note": "The paper behind the data already reports it.", "link": "https://doi.org/10.1371/journal.pone.0018850"}

def test_a_route_that_met_its_bar_says_whether_that_is_already_known(F, tmp_path):
    """Web saw "Congrats!" and asked if it was a new discovery; a 2011 paper had reported it, and the card never said so"""
    for bad, says in ((None, "already published"), ({"status": "new", "note": "x"}, "already published"), ({**REP, "link": ""}, "link is missing"), ({**REP, "link": "javascript:x"}, "https address"), ({**REP, "note": ""}, "note is missing")):
        with pytest.raises(ff.Problem, match=says): give(F, tmp_path, {"routes": [{**MET, **({"known": bad} if bad else {})}], "next": None})
    with pytest.raises(ff.Problem, match="only for a route that met"): give(F, tmp_path, {"routes": [{**ROUTE, "known": REP}], "next": None})
    give(F, tmp_path, {"routes": [{**MET, "known": REP}], "next": None}); w = dc.Cards(F.top.parent).words("plan/1")
    assert "Already reported by others" in w and "not a new finding" in w and REP["link"] in w and REP["link"] in (F.plan(1) / "plan.md").read_text() and F.check() == []

def test_a_route_that_only_just_met_its_bar_is_not_congratulated(F, tmp_path):
    """29 Dec 2026: a repeat whose interval began at 1.002, and which one other fair choice undid, was shown with "Congrats!\""""
    why = "The interval begins at 1.002; one other fair way of setting the low score gives 0.95."
    with pytest.raises(ff.Problem, match="only_just is only"): give(F, tmp_path, {"routes": [{**ROUTE, "only_just": why}], "next": None})
    give(F, tmp_path, {"routes": [{**MET, "known": REP, "only_just": why}], "next": None}); w = dc.Cards(F.top.parent).words("plan/1")
    assert "Congrats" not in w and "only just met its bar" in w and why in w and why in (F.plan(1) / "plan.md").read_text() and F.check() == []
    give(F, tmp_path, {"routes": [{**MET, "known": REP, "only_just": why}, {**MET, "name": "Another", "known": REP}], "next": None})
    assert "Congrats! 1 of 2 routes" in dc.Cards(F.top.parent).words("plan/1")

def test_a_met_route_from_an_older_map_says_it_was_not_checked(F, tmp_path):
    d = F.plan(1); F._put_map(d, {"routes": [{**MET, "next": False}], "next": None, "answer": None}); assert F.check() == []
    w = dc.Cards(F.top.parent).words("plan/1"); assert "Not checked against published work" in w and "not a new finding" not in w

def test_no_card_asks_for_a_submission_that_is_not_open(F, tmp_path):
    i, f = F.new_draft(1, "a"); f.write_text(json.dumps(template())); give(F, tmp_path, {"routes": [{**ROUTE, "state": "tried", "ids": [i]}], "next": None})
    C = dc.Cards(F.top.parent); assert dc.OPEN is False; C.finish({"plan": 1}); w = C.words("plan/1")
    assert "please submit" not in w.lower() and "please check your failed attempts" in w and "not open yet" in w and "result not settled" in w
    t = (S / "cards/cards.html").read_text(); assert "const OPEN=false" in t and "It is your finding" not in t
    assert "please submit" not in (ROOT / "skills/check-deepfind-first/SKILL.md").read_text().lower()

def test_each_plans_page_has_its_own_name_and_says_how_to_publish_it(F, tmp_path, capsys):
    out = tmp_path / "c.html"; assert dc.main(["plan", "1", "--page", str(out), "--root", str(F.top.parent)]) == 0
    said = capsys.readouterr().out; assert "<title>DeepFind plan 001: Q?</title>" in out.read_text() and "DeepFind plan 001: Q?" in said and "do not read it" not in said and "temporary folder" in said
    assert "if(!FILE)document.title" in (S / "cards/cards.html").read_text()
    old = ff.tempfile.gettempdir; dc.tempfile.gettempdir = lambda: str(tmp_path / "elsewhere")      # outside a temporary folder it must stop there too
    try: assert dc.main(["plan", "1", "--page", str(out), "--root", str(F.top.parent)]) == 0
    finally: dc.tempfile.gettempdir = old
    said = capsys.readouterr().out; assert "temporary folder" not in said and "open in the browser" not in said
    F.new_plan("<b>bold?", "l"); t = dc.page("plan/2", "page", None, dc.title(F, "plan/2")).decode(); assert "&lt;b&gt;bold?" in t and "<title><b>" not in t
    F.new_plan("long " * 40, "age-sex-apoe"); assert dc.title(F, "plan/3") == "DeepFind plan 003: age sex apoe"


def test_what_the_second_live_run_reported(F, tmp_path):
    """26 Dec 2026, 0.2.6 on Web's Mac: "from the last run" on a draft of the first of three; a dead button under a live one; one place for a proposal and a skill that allowed several"""
    t = (S / "cards/cards.html").read_text(); k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split())
    assert "just written" not in t and "this')+' from the last run" not in t and "C('row',OPEN?b:null,S(NOTOPEN" in t
    for say in ("one: the map holds one proposal", "the whole interval is below the target: failed", "show it once, at the end", 'The four go inside the connector\'s first part, "From DeepFind:"'): assert say in k, say


def test_what_the_third_live_run_reported(F, tmp_path):
    """27 Dec 2026, 0.2.7: no place for "the data could not be fetched"; a card that never answered its question; an interval that kept
    the fitted models said failed where one that refitted them said not settled; the curator guessed the field"""
    p = {"title": "t", "what": "w", "used": [], "rejected": [], "fails_if": "f"}
    give(F, tmp_path, {"routes": [ROUTE], "next": p}); w = dc.Cards(F.top.parent).words("plan/1"); assert "Cannot run until" not in w and "So far" not in w
    give(F, tmp_path, {"routes": [ROUTE], "next": {**p, "needs": "the OASIS-1 file is here"}, "finding": "No, in these 333 people."})
    w = dc.Cards(F.top.parent).words("plan/1"); m = (F.plan(1) / "plan.md").read_text()
    for t in (w, m): assert "Cannot run until: the OASIS-1 file is here" in t and "No, in these 333 people." in t
    assert F.check() == []
    with pytest.raises(ff.Problem): give(F, tmp_path, {"routes": [ROUTE], "next": None, "finding": "x" * 401})
    k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split()); r = (ROOT / "skills/record-failed-attempt/SKILL.md").read_text()
    assert "refit it in each resample" in k and all(f in r for f in dc.FIELDS)


def test_a_first_time_researcher_is_enough_to_start_it(F):
    """27 Dec 2026: three chats that never named DeepFind. A question on methods found nothing; an idea that failed was kept only when asked"""
    k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split()); r = " ".join((ROOT / "skills/record-failed-attempt/SKILL.md").read_text().split())
    for w in ("without naming DeepFind", "is a known problem", "software-and-methods", "No folder, no plan, no card", "All copies of one sample go in the same fold", "About five minutes in all", "Write two files, then run both in one command", 'open with "Answer:"'): assert w in k, w
    for w in ("without being asked", "none better, are one attempt", "run the folder script's `check`"): assert w in r, w
    for t in (k, r): assert len(t.split("description: ")[1].split(" --- ")[0]) < 1024

def test_no_field_of_a_draft_is_left_out_of_its_card(F, tmp_path):
    """Web, 28 Dec 2026: the card dropped the sample size, the links, the date, who ran it and where the result would not carry over"""
    i, f = F.new_draft(1, "a"); d = template(); d["conditions"] = ["one", "two"]; d["made_up"] = {"deep": [{"x": "zzz"}], "empty": ""}; f.write_text(json.dumps(d))
    v = dc.Cards(tmp_path / "p").state()["drafts"][i]; words = json.dumps(v, ensure_ascii=False)
    def leaves(x):
        if isinstance(x, dict): return [z for y in x.values() for z in leaves(y)]
        if isinstance(x, list): return [z for y in x for z in leaves(y)]
        return [str(x)] if x not in ("", None) else []
    for z in leaves({**d, "outcome": {}}): assert json.dumps(z, ensure_ascii=False)[1:-1] in words, z
    assert v["rest"][0][0] == "Does not apply when" and ["Sample size", "150"] in v["rest"] and ["Conditions", "one, two"] in v["rest"]

def test_a_tested_question_is_always_kept():
    """29 Dec 2026: a real chat tested whether placebo decline has slowed, got "can't tell", called it fact-finding, took "start clean" as a
    reason to keep nothing, and left out the plan, the draft, the check and the card without a word."""
    k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split()); r = " ".join((ROOT / "skills/record-failed-attempt/SKILL.md").read_text().split())
    for w in ("on data you must gather first", "It never means that this result is not to be kept", "It is never \"fact-finding\"",
              "see that all four are there", "never leave it out in silence", "a keyword filter misses", "a run with no yes or no to it"): assert w in k, w
    assert "\"can't tell\" is kept as `unclear`" in r
    # the repeat chat the same evening left the whole plugin out because the person had written "start clean"
    assert "also when they say to start clean" in k.split("---")[1]


def test_a_general_preference_never_hides_the_records_or_the_result():
    """29 Dec 2026: a real chat loaded the skill, opened seven records and used one, then named none and made no plan or card, because the
    person's saved preferences said not to bring up their projects and to add no extras. It also credited a record's result to PubMed."""
    k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split())
    assert "never whether the result is kept" in k
    assert "is citing a source, not bringing up a project" in k
    assert "say in one line that the result was not kept" in k  # a person who really does not want it is obeyed
    assert "is credited to that record, by its ID" in k


def test_one_draft_per_idea_and_a_narrow_no_is_unclear():
    """30 Dec 2026: a real chat tested three traits in one run and kept them in one draft, so LDL's "can't tell" filed a clear "no" on blood
    pressure as unclear. It also skipped the curator in silence, because its app starts agents only when asked. Started later, the curator
    filed diabetes as unclear: that "no" missed its bar by 0.0004 and one planned check flipped it."""
    r = " ".join((ROOT / "skills/record-failed-attempt/SKILL.md").read_text().split()); a = " ".join((ROOT / "agents/failure-curator.md").read_text().split())
    k = (ROOT / "skills/check-deepfind-first/SKILL.md").read_text()
    assert "One run can test several ideas." in r and "are three drafts and three routes on the map" in r
    assert "lets you start one only when the person asks" in r and "a separate agent can write it instead if they say so" in r
    assert "say in the outcome how narrow it is and what flips it" in r and "goes in the outcome with both numbers" in a
    assert "short-slug\", \"records\"" not in k and "whole words a stranger understands" in k

@pytest.mark.parametrize("said, offered", [("Change -0.04.\nThe agent that ran the attempt wrote this record.", True), ("The AI agent that ran the analysis also wrote it.", True), ("Written by the agent that ran the attempt.", True), ("Change -0.04. A separate agent read the files.", False)])
def test_the_ai_is_reminded_to_offer_the_separate_agent(F, tmp_path, capsys, said, offered):
    """30 Dec 2026, the NHANES run: three drafts by the running agent, and no offer of the separate one"""
    d = template(); d["outcome"]["description"] = said; i, f = F.new_draft(1, "a"); f.write_text(json.dumps(d))
    out = tmp_path / "c.html"; assert dc.main(["plan", "1", "--page", str(out), "--root", str(F.top.parent)]) == 0
    t = capsys.readouterr().out; assert ("separate agent" in t) is offered and (i in t) is offered

def test_what_wave_two_missed_is_in_the_skills(F):
    """30 Dec 2026, 33 research chats: no card for reviews and planning, "don't keep this in memory" read as no card, faulty tables used as people, checks built after the result"""
    k, r = ((ROOT / "skills" / x / "SKILL.md").read_text() for x in ("check-deepfind-first", "record-failed-attempt")); one = " ".join(k.split())
    for w in ("figures you pool, count or simulate yourself", "with its plan and its card, but nothing is run", "that is about what you remember of them between chats",
              "Is a row one person", "recorded sex against the sex genes", "how the interval is worked out", 'marked "added after the result"'): assert w in one, w
    assert "from trials you pooled" in r and "never makes a `yes`" in r

def test_what_reading_fifty_chats_in_full_showed(F):
    """30 Dec 2026: rules under which no "no" could come out, sources that blank weak results or tag wrongly, two verdicts for one result, DeepFind used and not named"""
    one = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split())
    for w in ("Can each answer come out at all?", "One thing whose answer is already known", "Get one real file of each source before you write the plan", "leave every weak result blank",
              "the card and the draft all give it", "Say what DeepFind gave", "When the failed attempt is theirs"): assert w in one, w

def test_the_rule_decides_and_treats_a_yes_and_a_no_alike(F):
    """31 Dec 2026: a plan judged a small group by its middle figure in a table and by its interval in the sentence below. The rule said no, the draft can't tell. The guides also let "one fair change"
    turn a no, never a yes: at least five older results went from no to can't tell, none from yes"""
    k, r, a = (" ".join((ROOT / x).read_text().split()) for x in ("skills/check-deepfind-first/SKILL.md", "skills/record-failed-attempt/SKILL.md", "agents/failure-curator.md"))
    for w in ("One rule, written as code.", "It works the same way on a yes as on a no", "The rule's answer is the answer,", "turns neither a yes nor a no", "whether its middle figure or its whole interval is read"): assert w in k, w
    assert "its answer decides" in r and "its answer decides" in a and "you do not change it" in a
    # a separate reader found these the same day: the curator never got the rule, and a check could undo a yes but not a no
    assert "the rule fixed before the run" in r and "the rule fixed before the run" in a and "has its own rule and its own answer" in k and "the route is no longer" not in k
    assert all("cannot give `yes`" in t for t in (r, a)) and "never gives a no" in k and "write `unclear` if they differ" in a
    for t in (k, r, a): assert "or with one fair change" not in t and "or one fair change in what" not in t

def test_what_the_first_live_run_of_the_one_rule_showed(F):
    """31 Dec 2026: the rule, taken from this guide, called a gap of 10 (0.5 to 19) a yes to "at least 10 points". The person was told the data were enough "either way" when a no would come out in 37 to
    66 of 100 made-up runs, and never saw the rule in the chat"""
    k = " ".join((ROOT / "skills/check-deepfind-first/SKILL.md").read_text().split())
    assert k.count("yes only when the whole interval is at or beyond that size") == 2
    for w in ("Tell the person both, before the result:", "never that the data are enough", "`only_just` when the interval also holds values below the target"): assert w in k, w

def test_a_plain_please_check_this_starts_the_plugin(F):
    """31 Dec 2026: "Can you check something on ClinicalTrials.gov for me? A colleague says ..." opened the general analysis skill alone: no rule first, no draft of the no, no card"""
    d = next(l for l in (ROOT / "skills/check-deepfind-first/SKILL.md").read_text().splitlines() if l.startswith("description: "))[13:]
    for w in ("test, check, count,", "what a colleague says is right", "can you check something for me?", "beside any other analysis skill"): assert w in d, w
    assert len(d) <= 1024      # longer ones are refused or cut

def test_every_skill_and_agent_header_reads_as_strict_yaml():
    """31 Dec 2026: a ": " inside the description made the header invalid. Claude reads it loosely, a strict reader drops the skill"""
    import yaml
    for f in [*(ROOT / "skills").glob("*/SKILL.md"), *(ROOT / "agents").glob("*.md")]:
        h = yaml.safe_load(f.read_text().split("---\n")[1]); assert h["name"] and isinstance(h["description"], str) and len(h["description"]) <= 1024, f


def test_the_guide_asks_for_the_measure_the_side_checks_and_a_narrow_answer():
    # two live chats on 0.2.23, 31 Dec 2026: side checks and the chance of a yes untold, a no up to 14.5 of 15 not called narrow, a no that the average undid
    root = Path(__file__).parents[1]; k = " ".join((root / "skills/check-deepfind-first/SKILL.md").read_text().split())
    for w in ("with every side check that can turn the answer", "a clear no and a clear yes would each come out", "Which measure answers their words", "make the other a side check now",
              "than a tenth of that interval's width", "how many rows were left out and why (a number for each reason)",
              "That is a second answer", "The reply opens with the answer to what they asked"): assert w in k, w   # 0.2.24 opened with "they do take longer", a test nobody had been told of
    assert "than a tenth of its width" in " ".join((root / "agents/failure-curator.md").read_text().split())
