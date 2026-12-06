"""End-to-end API tests for rebuilt AI/ML track (learn cards, 21 steps, step quiz lifecycle, adaptive routing, isolation)."""
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.abspath("."))

from app.main import app
from app.services.adaptive_routing_service import adaptive_routing_service
from app.services.video_test_service import video_test_service

client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_adaptive():
    adaptive_routing_service.reset()
    yield
    adaptive_routing_service.reset()


def test_aiml_student_plan_learn_and_step_test_lifecycle():
    sid = "SYN_EE_S1_030"  # AI/ML career track student
    other_sid = "SYN_EE_S2_002"  # Another student for ownership checks
    assert client.post(f"/api/v2/students/{sid}/select").status_code == 200
    assert client.post(f"/api/v2/students/{other_sid}/select").status_code == 200

    # Plan & Learn show AI/ML track with 6 phases, adaptive state domain='aiml', 1 card per step
    plan = client.get(f"/api/v2/students/{sid}/plan").json()
    assert plan["goal_id"] == "GOAL_TRACK_AIML"
    assert plan["adaptive_state"]["domain"] == "aiml"
    assert plan["adaptive_state"]["tier"] == "A"
    assert len(plan["horizon"]["track"]["phase_status"]) == 6

    learn = client.get(f"/api/v2/students/{sid}/learn").json()
    tr = learn["track"]
    assert tr["track_id"] == "aiml"
    assert tr["adaptive_state"]["domain"] == "aiml"
    cur_res = tr["current_phase"]["resources"]
    assert len(cur_res) == 8  # Phase 1 (0_Foundations) = Steps 1..8 -> 1 card per step!
    assert all(r["resource_id"].startswith("AIML-R") and r["tier"] == "A" for r in cur_res)

    # Video tests list for domain='aiml' returns 63 playlist-level entries spanning 21 steps
    vtests = client.get(f"/api/v2/students/{sid}/videos/tests?domain=aiml").json()
    assert vtests["domain"] == "aiml"
    step_nums = {t["step_number"] for t in vtests["tests"]}
    assert step_nums == set(range(1, 22))
    p20 = client.get(f"/api/v2/students/{sid}/videos/AIML-R20A/test").json()
    assert p20["is_published"] is False
    assert client.post(f"/api/v2/students/{sid}/videos/AIML-R20A/attempts", json={}).status_code == 404

    # Start, save, submit, and review Pandas (Step 4) quiz
    overview = client.get(f"/api/v2/students/{sid}/videos/AIML-R04A/test").json()
    assert overview["is_published"] is True
    assert overview["question_count"] == 10
    assert "correct_option_id" not in repr(overview)

    started = client.post(f"/api/v2/students/{sid}/videos/AIML-R04A/attempts", json={"force_new": True})
    assert started.status_code == 200
    att = started.json()
    aid = att["attempt_id"]
    assert len(att["questions"]) == 10
    assert all("is_correct" not in q and "explanation" not in q for q in att["questions"])

    # Ownership check: other student cannot answer/submit/review this attempt
    first_q = att["questions"][0]
    assert client.put(
        f"/api/v2/students/{other_sid}/video-test-attempts/{aid}/answer",
        json={"question_id": first_q["question_id"], "selected_option_id": first_q["options"][0]["option_id"]},
    ).status_code == 403
    assert client.get(f"/api/v2/students/{other_sid}/video-test-attempts/{aid}/review").status_code == 403

    # Submit wrong answers (score = 0% < 30%) -> triggers RELEARN offer on domain='aiml'
    wrong_snap = {}
    repo = video_test_service._attempts_by_id[aid]  # Only check test exists; pick wrong option from repo cleanly
    from app.services import video_test_service as vts_mod
    for q in att["questions"]:
        qobj = vts_mod.video_test_repo.get_question(q["question_id"])
        wrong_opt = next(o for o in qobj["options"] if not o["is_correct"])
        wrong_snap[q["question_id"]] = wrong_opt["option_id"]

    sub = client.post(
        f"/api/v2/students/{sid}/video-test-attempts/{aid}/submit",
        json={"time_taken_seconds": 45, "answers_snapshot": wrong_snap},
    )
    assert sub.status_code == 200
    rev = sub.json()
    assert rev["score_percentage"] == 0.0
    assert rev["domain"] == "aiml"
    assert rev["offer"] and rev["offer"]["kind"] == "relearn" and rev["offer"]["domain"] == "aiml"

    # Accept relearn offer -> adaptive-state shows active_revision; SDE state unaffected
    oid = rev["offer"]["offer_id"]
    acc = client.post(f"/api/v2/students/{sid}/offers/{oid}/accept").json()
    assert acc["domain"] == "aiml" and acc["active_revision"]["step_number"] == 4
    st_aiml = client.get(f"/api/v2/students/{sid}/adaptive-state?domain=aiml").json()
    st_sde = client.get(f"/api/v2/students/{sid}/adaptive-state?domain=sde").json()
    assert st_aiml["active_revision"]["step_number"] == 4
    assert st_sde["active_revision"] is None

    # Complete revision -> unlocked
    done = client.post(
        f"/api/v2/students/{sid}/revision/complete",
        json={"step_number": 4, "action": "done_revising", "domain": "aiml"},
    )
    assert done.status_code == 200
    assert done.json()["active_revision"] is None
