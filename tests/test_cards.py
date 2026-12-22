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

def test_no_card_opens_in_the_cloud(F, monkeypatch):
    monkeypatch.setenv("CLAUDE_CODE_REMOTE", "true")
    with pytest.raises(ff.Problem, match="runs in the cloud"): dc.main(["plan", "1", "--root", str(F.top.parent), "--no-open"])
