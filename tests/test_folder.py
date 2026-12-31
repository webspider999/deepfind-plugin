"""The deepfind/ folder's script. Run: python3 -m pytest -q tests"""
import importlib.util, json, subprocess, sys, shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
S = Path(__file__).parents[1] / "skills/check-deepfind-first/scripts/deepfind_folder.py"
spec = importlib.util.spec_from_file_location("ff", S); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
D = {"format_version": "0.1", "summary": "s", "claim": "c"}
def run(root, *a): return subprocess.run([sys.executable, str(S), *a, "--root", str(root)], capture_output=True, text=True)
def draft(F, n, name="x", **k):
    i, f = F.new_draft(n, name); f.write_text(json.dumps({**D, **k})); return i, f
@pytest.fixture
def F(tmp_path): (tmp_path / "proj").mkdir(); return m.Folder(tmp_path / "proj")

def test_plans_are_numbered_in_order_and_a_number_is_never_used_again(F):
    a = F.new_plan("Q one?", "One"); b = F.new_plan("Q two?", "two")
    assert (a.name, b.name) == ("plan-001-one", "plan-002-two") and F.check() == []
    shutil.rmtree(b); assert F.new_plan("Q three?", "three").name == "plan-003-three"
    assert any("plan 002 is missing" in x for x in F.check())

def test_many_sessions_at_once_get_different_numbers(tmp_path):
    """22 Dec 2026: two sessions got the same number in about 1 run of 3; one pass had been taken as proof. So: many rounds."""
    for r in range(15):
        root = tmp_path / str(r); root.mkdir()          # the first plan, and the project itself, are made in the race too
        with ThreadPoolExecutor(12) as ex:
            made = [ex.submit(run, root, "new-plan", f"q{k}", "same") for k in range(12)]
            looks = [ex.submit(run, root, c) for c in ("list", "check") * 4]
            out = [x.result() for x in made]; seen = [x.result() for x in looks]
        assert all(x.returncode == 0 for x in out), [x.stderr for x in out if x.returncode]
        F = m.Folder(root); assert [n for n, _ in F.plans()] == list(range(1, 13)) and F.check() == []
        assert len({x.stdout for x in out}) == 12 and F.project()["last_plan"] == 12
        assert not any("Traceback" in x.stderr or "cannot be read" in x.stdout + x.stderr for x in seen), seen

def test_a_session_killed_midway_leaves_no_half_plan_and_no_stuck_lock(tmp_path):
    F = m.Folder(tmp_path); F.new_plan("q", "a")
    code = f"import importlib.util as u,os;s=u.spec_from_file_location('m',{str(S)!r});m=u.module_from_spec(s);s.loader.exec_module(m);m.os.rename=lambda *a:os._exit(9);m.Folder(__import__('pathlib').Path({str(tmp_path)!r})).new_plan('q','b')"
    assert subprocess.run([sys.executable, "-c", code]).returncode == 9
    assert F.new_plan("q", "c").name == "plan-003-c" and [n for n, _ in F.plans()] == [1, 3]
    bad = "\n".join(F.check()); assert "plan 002 is missing" in bad and "it was never used" in bad

def test_deposits_noted_at_once_are_all_kept(F):
    F.new_plan("q", "a"); ds = [draft(F, 1)[0] for _ in range(10)]
    with ThreadPoolExecutor(10) as ex: r = list(ex.map(lambda k: run(F.top.parent, "deposited", ds[k], f"DF{k:012d}", "1"), range(10)))
    assert all(x.returncode == 0 for x in r) and set(F.deposits()) == set(ds)

def test_renamed_renumbered_and_foreign_plans_are_noticed(F, tmp_path):
    a = F.new_plan("q", "a"); b = F.new_plan("q", "b"); a.rename(a.with_name("plan-007-a")); b.rename(b.with_name("my plan"))
    bad = "\n".join(F.check()); assert "says plan 1" in bad and "my plan" in bad and "plan 001 is missing" in bad
    (tmp_path / "other").mkdir(); G = m.Folder(tmp_path / "other"); g = G.new_plan("q", "g"); shutil.copytree(g, F.plans_dir / "plan-008-g")
    assert any("belongs to another project" in x for x in F.check())

def test_drafts_have_their_own_id_and_all_are_listed(F):
    F.new_plan("q", "a"); F.new_plan("q", "b"); i, f = draft(F, 1); j, _ = draft(F, 2)
    assert m.DRAFT_ID.match(i) and i != j and [x[0] for x in F.drafts()] == [i, j]
    out = run(F.top.parent, "list").stdout; assert i in out and j in out and "only here, not on DeepFind" in out
    (f.parent / "notes.json").write_text("{}"); assert any("no draft ID in its name" in x for x in F.check())
    with pytest.raises(m.Problem): F.new_draft(9, "x")

def test_a_deposited_draft_keeps_both_ids_and_a_change_is_noticed(F):
    F.new_plan("q", "a"); i, f = draft(F, 1); F.deposited(i, "DF000000043457", "1")
    assert F.state(i, f, "plan 001") == "on DeepFind as DF000000043457, version 1"
    f.write_text(json.dumps({**D}, indent=4)); assert "CHANGED" not in F.state(i, f, "plan 001")
    f.write_text(json.dumps({**D, "claim": "c2"})); assert "CHANGED HERE SINCE" in F.state(i, f, "plan 001")
    F.deposited(i, "DF000000043457", "2"); assert F.state(i, f, "plan 001").endswith("version 2")
    j, _ = draft(F, 1)
    for bad in ((j, "DF000000043457", "1"), (i, "DF000000043458", "1"), (j, "DF900000000001", "1"), (j, "DF1", "1"), ("DRAFT-20261221-000000", "DF000000043459", "1"), (j, "DF000000043459", "0")):
        with pytest.raises(m.Problem): F.deposited(*bad)
    f.unlink(); assert any("still on DeepFind" in x for x in F.check())

def test_an_earlier_project_brings_every_plan_and_stays_apart(F, tmp_path):
    (tmp_path / "old").mkdir(); O = m.Folder(tmp_path / "old"); O.new_plan("q", "a"); O.new_plan("q", "b"); i, f = draft(O, 1); j, _ = draft(O, 2)
    F.new_plan("q", "mine"); n, to, bad = F.use_project(tmp_path / "old"); assert (n, bad) == (2, [])
    assert {x[0] for x in F.drafts()} == {i, j} and len(F.plans()) == 1 and F.check() == []
    f.write_text(json.dumps({**D, "claim": "new"})); F.use_project(tmp_path / "old"); assert len(F.drafts()) == 2
    assert json.loads(next(p for k, p, _ in F.drafts() if k == i).read_text())["claim"] == "new"
    with pytest.raises(m.Problem): F.deposited(i, "DF000000043457", "1")
    for p in (F.top.parent, tmp_path): 
        with pytest.raises(m.Problem): F.use_project(p)

def test_a_lost_project_file_or_broken_draft_stops_and_changes_nothing(F):
    F.new_plan("q", "a"); i, f = draft(F, 1); f.write_text("{"); assert any("cannot be read" in x for x in F.check()); assert run(F.top.parent, "list").returncode == 0
    F.file.unlink(); r = run(F.top.parent, "new-plan", "q", "b"); assert r.returncode == 1 and "is missing but there are plans" in r.stderr and len(F.plans()) == 1

def test_odd_names_and_questions(F):
    d = F.new_plan("Does {x} | y\nwork?", "../../Ünsafe name!"); assert d.parent == F.plans_dir and F.check() == [] and "Does (x) | y work?" in (d / "plan.md").read_text()
    with pytest.raises(m.Problem): F.new_plan("q", "!!!")
    with pytest.raises(m.Problem): F.new_plan("  ", "a")

def test_from_a_subfolder_it_finds_the_projects_top(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)]); (tmp_path / "a/b").mkdir(parents=True)
    r = subprocess.run([sys.executable, str(S), "new-plan", "q", "s"], cwd=tmp_path / "a/b", capture_output=True, text=True); assert r.stdout.strip() == str(tmp_path / "deepfind/plans/plan-001-s")

def test_it_prints_any_letter_where_the_system_cannot(tmp_path):
    """Windows: a pipe is cp1252 there, and a plan with other letters stopped the script"""
    import os, subprocess, sys
    from pathlib import Path
    d = Path(__file__).resolve().parents[1] / "skills/check-deepfind-first/scripts"; e = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    run = lambda f, *a: subprocess.run([sys.executable, str(d / f), *a, "--root", str(tmp_path)], capture_output=True, env=e)
    assert run("deepfind_folder.py", "new-plan", "Does β → α work? 日本", "x").returncode == 0
    for r in (run("deepfind_folder.py", "list"), run("deepfind_cards.py", "plan", "1", "--text")): assert r.returncode == 0 and "β → α work? 日本" in r.stdout.decode("utf-8"), r.stderr


def test_a_draft_id_whose_file_is_not_written_yet_says_what_to_do(F, tmp_path):
    """26 Dec 2026: set-map refused a new ID as "neither a failed attempt of this project nor ..."; nothing said to wait for the curator"""
    F.new_plan("q", "a"); r = run(F.top.parent, "new-draft", "1", "x"); i = r.stdout.split("\n")[0]; assert "curator writes this file" in r.stdout
    p = tmp_path / "m.json"; p.write_text(json.dumps({"routes": [{"group": "g", "name": "n", "state": "tried", "ids": [i], "why": "w"}], "next": None}))
    x = run(F.top.parent, "set-map", "1", str(p)); assert x.returncode and "its file is not written yet" in x.stderr and "failure-curator" in x.stderr
    Path(r.stdout.split("\n")[1]).write_text(json.dumps(D)); assert run(F.top.parent, "set-map", "1", str(p)).returncode == 0

def test_records_are_noted_by_the_script_and_a_second_note_replaces_the_first(F, tmp_path):
    F.new_plan("q", "a"); F.new_plan("q2", "b"); i, _ = draft(F, 2); p = tmp_path / "r.json"; f = F.plan(1) / "from-deepfind.md"
    a = {"id": "DF000000043457", "link": "https://deepfind.com/r/DF000000043457/v2", "decision": "used", "why": "no tuning on the test set"}
    def give(*rows): p.write_text(json.dumps({"records": rows})); return run(F.top.parent, "records", "1", str(p))
    assert give(a, {**a, "id": "DF000000045203", "link": "https://deepfind.com/r/DF000000045203", "decision": "rejected", "why": "a tracer"}, {"id": i, "decision": "used", "why": "same idea"}).returncode == 0
    t = f.read_text(); assert t.index("## Used") < t.index("DF000000043457") < t.index("## Rejected") < t.index("DF000000045203") < t.index("## From this project's other plans") < t.index(i) < t.index("## From earlier projects")
    assert give({**a, "decision": "rejected", "why": "changed my mind"}).returncode == 0
    t = f.read_text(); assert t.count("- DF000000043457") == 1 and t.index("## Rejected") < t.index("- DF000000043457") and "a tracer" in t and F.check() == []
    for bad, says in (({**a, "link": "https://evil.example/DF000000043457"}, "Cite: line"), ({**a, "id": "DF900000000001"}, "neither"), ({**a, "decision": "maybe"}, "used or rejected"), ({**a, "why": ""}, "why is missing")):
        x = give(bad); assert x.returncode and says in x.stderr
    assert f.read_text() == t

MAP = {"routes": [{"group": "Model", "name": "Forest over logistic by 1 point", "state": "open", "ids": [], "why": "asked for", "next": True}],
       "next": {"title": "Compare", "what": "same folds", "used": [], "rejected": [], "fails_if": "the whole interval is below 1 point"}}
def start(F, tmp_path, **k):
    f = tmp_path / "start.json"; f.write_text(json.dumps({"question": "Does X beat Y?", "name": "x-y", "records": [], "map": MAP, **k}))
    return run(F.top.parent, "start", str(f))

def test_start_makes_the_plan_its_records_and_its_map_in_one_call(F, tmp_path):
    rec = [{"id": "DF000000043457", "link": "https://deepfind.com/r/DF000000043457", "decision": "used", "why": "same trap"}]
    r = start(F, tmp_path, records=rec); d = F.plan(1)
    assert r.returncode == 0 and r.stdout.startswith("plan 001\n") and F.check() == []
    assert F.read_map(d)["next"]["title"] == "Compare" and "DF000000043457" in (d / "from-deepfind.md").read_text()

@pytest.mark.parametrize("bad", [{"map": None}, {"map": {"routes": []}}, {"records": [{"id": "DF9", "link": "x", "decision": "used", "why": "w"}]}, {"extra": 1}, {"question": 3}])
def test_a_mistake_in_start_makes_nothing_and_spends_no_number(F, tmp_path, bad):
    r = start(F, tmp_path, **bad)
    assert r.returncode and "Traceback" not in r.stderr and not F.file.exists()
    assert start(F, tmp_path).stdout.startswith("plan 001")
    assert start(F, tmp_path, **bad).returncode and F.project()["last_plan"] == 1

def test_start_names_earlier_failed_attempts_and_stops_on_a_damaged_folder(F, tmp_path):
    a = F.new_plan("q", "a"); i, _ = draft(F, 1); assert i in start(F, tmp_path).stdout
    a.rename(a.with_name("my plan")); r = start(F, tmp_path); assert r.returncode and "tell the person" in r.stderr and F.project()["last_plan"] == 2

def test_no_folder_yet_is_no_failure(F, tmp_path):
    """27 Dec 2026, two live chats: the first step stood in red as "Failed" because nothing had been tried yet"""
    for c in ("list", "check", "answers"):
        r = run(F.top.parent, c); assert r.returncode == 0 and "No deepfind/ folder" in r.stdout and not F.top.exists()
    F.new_plan("q", "a"); F.file.unlink(); assert run(F.top.parent, "check").returncode

def test_a_draft_from_another_chat_comes_in_and_opens_as_its_card(F, tmp_path):
    """28 Dec 2026: a draft written outside the folder was handed to the person as raw JSON; nothing could show it as a card"""
    F.new_plan("q", "a"); f = tmp_path / "from chat.json"; f.write_text(json.dumps({**D, "claim": "X lowers Y", "outcome": {"description": "it did not"}}))
    r = run(F.top.parent, "bring-in", "1", str(f)); i = r.stdout.split()[0]
    assert r.returncode == 0 and m.DRAFT_ID.match(i) and "never as code" in r.stdout and F.check() == []
    page = tmp_path / "card.html"; cards = S.with_name("deepfind_cards.py")
    q = subprocess.run([sys.executable, str(cards), "draft", i, "--root", str(F.top.parent), "--page", str(page)], capture_output=True, text=True)
    assert q.returncode == 0 and "X lowers Y" in page.read_text(encoding="utf-8")
    again = run(F.top.parent, "bring-in", "1", str(f)); assert i in again.stdout and "already" in again.stdout and len(F.drafts()) == 1

def test_bring_in_keeps_a_draft_id_and_refuses_what_is_no_draft(F, tmp_path):
    F.new_plan("q", "a"); f = tmp_path / "DRAFT-20261228-abc123-x.json"; f.write_text(json.dumps(D))
    assert run(F.top.parent, "bring-in", "1", str(f)).stdout.startswith("DRAFT-20261228-abc123")
    f.write_text(json.dumps({**D, "claim": "other"})); r = run(F.top.parent, "bring-in", "1", str(f)); assert r.returncode and "which one is right" in r.stderr
    for bad in ([], {"summary": "s"}, {**D, "claim": ""}, {**D, "id": "DF000000000389"}):
        g = tmp_path / "bad.json"; g.write_text(json.dumps(bad)); r = run(F.top.parent, "bring-in", "1", str(g))
        assert r.returncode and "Traceback" not in r.stderr and len(F.drafts()) == 1

@pytest.mark.parametrize("finding, asks", [("No, in 291 people: 0.02.", True), ("Can't tell: 1.03 (0.99 to 1.06).", True), ("Can\u2019t tell from 9 trials.", True), ("Not settled: 0.01.", True),
                                           ("Yes, by 6 points in 333 people.", False), ("Nothing beat 0.84, and 0.90 did.", False), ("Nobody was left out of 40.", False)])
def test_an_answer_of_no_with_nothing_kept_is_noticed(F, tmp_path, finding, asks):
    """30 Dec 2026: 4 of 33 research chats ended in no or can't tell and kept no failed attempt"""
    F.new_plan("q", "a"); f = tmp_path / "m.json"; route = {**MAP["routes"][0], "state": "check_done", "why": "ran on 291", "next": False}
    f.write_text(json.dumps({"routes": [route], "next": None, "finding": finding})); r = run(F.top.parent, "set-map", "1", str(f))
    assert r.returncode == 0 and ("no failed attempt of this plan is on the map" in r.stdout) is asks and "Before it runs" not in r.stdout
    i, _ = draft(F, 1); f.write_text(json.dumps({"routes": [{**route, "state": "tried", "ids": [i]}], "next": None, "finding": finding}))
    assert "no failed attempt" not in run(F.top.parent, "set-map", "1", str(f)).stdout

def test_a_record_of_deepfinds_is_not_this_plans_own_failed_attempt(F, tmp_path):
    F.new_plan("q", "a"); f = tmp_path / "m.json"
    f.write_text(json.dumps({"routes": [{**MAP["routes"][0], "state": "tried", "ids": ["DF000000043457"], "next": False}], "next": None, "finding": "No, in 291 people."}))
    assert "no failed attempt of this plan" in run(F.top.parent, "set-map", "1", str(f)).stdout

def test_the_data_and_the_rule_are_asked_for_before_a_run(F, tmp_path):
    assert "is one row one person" in start(F, tmp_path).stdout
    waits = {**MAP, "next": {**MAP["next"], "needs": "the raw file"}}; assert "one row one person" not in start(F, tmp_path, map=waits).stdout

@pytest.mark.parametrize("finding, state, asks", [("No, in 291 people.", "tried", True), ("No: 0.97 (0.94 to 1.01).", "ruled_out", False), ("Can't tell: 1.03.", "tried", False), ("No clear answer: 1.03.", "tried", False)])
def test_the_answer_and_the_draft_say_the_same(F, tmp_path, finding, state, asks):
    """30 Dec 2026: three chats answered no and filed the draft as not settled"""
    F.new_plan("q", "a"); i, _ = draft(F, 1, counts_against_claim="yes" if state == "ruled_out" else "unclear"); f = tmp_path / "m.json"
    f.write_text(json.dumps({"routes": [{**MAP["routes"][0], "state": state, "ids": [i], "next": False}], "next": None, "finding": finding}))
    assert ("Say the same in both" in run(F.top.parent, "set-map", "1", str(f)).stdout) is asks

def test_a_no_can_be_only_just_and_it_stays_a_no(F, tmp_path):
    """31 Dec 2026: only a met route could say what would undo it, so a narrow no was filed as not settled instead"""
    F.new_plan("q", "a"); i, _ = draft(F, 1, counts_against_claim="yes"); f = tmp_path / "m.json"
    route = {**MAP["routes"][0], "state": "ruled_out", "ids": [i], "next": False, "only_just": "Counted by site the interval holds 0.5."}
    f.write_text(json.dumps({"routes": [route], "next": None, "finding": "No, only just: 0.1 in 291 people."})); r = run(F.top.parent, "set-map", "1", str(f))
    assert r.returncode == 0, r.stderr
    m = F.read_map(dict(F.plans())[1]); assert m["routes"][0]["state"] == "ruled_out" and m["routes"][0]["only_just"]
    assert "Only just: Counted by site the interval holds 0.5." in (dict(F.plans())[1] / "plan.md").read_text()
    for s in ("tried", "open"):
        f.write_text(json.dumps({"routes": [{**route, "state": s}], "next": None})); assert run(F.top.parent, "set-map", "1", str(f)).returncode
