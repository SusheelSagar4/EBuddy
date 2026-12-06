"""
Conversation problems seen in real use: an open goal question swallowing unrelated messages, a "lighter week"
proposal that changed nothing, a CGPA edit read as a goal change, and the model's guess of "goal change".
"""
import pytest
from fastapi.testclient import TestClient

from app.agents.agent_4_query import QueryAdaptationAgent
from app.main import app
from app.services.chat_memory import StudentMemory
from app.services.roadmap_orchestrator import roadmap_orchestrator

client = TestClient(app)
SID = "CONF_STU_EE_POWER_03"


def say(text):
    r = client.post(f"/api/student/{SID}/chat", json={"message": text})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(autouse=True)
def fresh_memory():
    roadmap_orchestrator.memory_summaries.pop(SID, None)
    roadmap_orchestrator._chat_session_seen.pop(SID, None)
    roadmap_orchestrator._save_memory_summary(SID, StudentMemory().dump())
    yield


def test_open_goal_question_does_not_swallow_a_long_unrelated_message():
    assert say("I want to change my goal")["awaiting_answer"] is True
    r = say("no i mean just reduce time of career path since academic cant be changed")
    assert r["proposal"]["proposal_type"] == "workload_reduction"
    assert r["awaiting_answer"] is False


def test_workload_proposal_lowers_the_weekly_cap_and_the_plan_really_changes():
    r = say("Reduce my workload, I have a backlog to clear.")
    mods = r["proposal"]["proposed_modifications"]
    assert mods["weekly_hours_cap"] < mods["previous_weekly_hours"]
    assert "backlog" in r["response"] and "examinations" not in r["response"]
    before = client.get(f"/api/v2/students/{SID}/plan").json()["version"]
    d = client.post(f"/api/student/{SID}/proposals/{r['proposal']['proposal_id']}/decide", json={"approve": True, "feedback": "ok"}).json()
    assert d["roadmap_modified"] is True and d["new_version"] == before + 1
    changed = say("what changed in my plan")["response"]
    assert "No change to your courses" not in changed and "Weekly hours or timing changed" in changed


def test_cgpa_edit_is_explained_not_treated_as_a_goal_change():
    r = say("update my cg to 8,4")
    assert r["proposal"] is None and r["awaiting_answer"] is False
    assert "can't change your CGPA" in r["response"]


def test_model_guess_of_goal_change_is_ignored_without_an_explicit_request(monkeypatch):
    from app.contracts.chat import Intent
    monkeypatch.setattr("app.llm.tasks.intent_router.IntentRouter.classify_intent", lambda self, m, c: Intent.GOAL_CHANGE)
    r = say("so you can do changes in carrer path")
    assert r["proposal"] is None and r["inferred_intent"] != "goal_change" and r["awaiting_answer"] is False


@pytest.mark.parametrize("text,expected", [
    ("just reduce time of career path", True),
    ("can you cut my study hours this week", True),
    ("How do I reduce power losses in a transformer?", False),
    ("how to reduce time complexity of this algorithm", False),
])
def test_workload_phrases(text, expected):
    assert QueryAdaptationAgent().wants_workload_reduction(text) is expected
