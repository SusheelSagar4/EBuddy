"""Tests for updating a student's onboarding profile fields via PATCH /api/v2/students/{student_id}."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.chat_memory import StudentMemory
from app.services.roadmap_orchestrator import roadmap_orchestrator

client = TestClient(app)
SEED_ID = "SYN_EE_S5_057"


@pytest.fixture(autouse=True)
def clean_state(monkeypatch):
    monkeypatch.setenv("ADMIN_TOKEN", "")
    client.post("/api/admin/reset")
    yield
    monkeypatch.setenv("ADMIN_TOKEN", "")
    client.post("/api/admin/reset")


def _create_sample_signup(sid="STU_UPD_T1"):
    earlier = client.get("/api/v2/programmes/BTECH_EE/earlier-courses?semester=5").json()
    all_codes = [c["course_id"] for s in earlier["semesters"] for c in s["courses"]]
    r = client.post("/api/v2/students", json={
        "student_id": sid,
        "name": "Riya Initial",
        "programme_id": "BTECH_EE",
        "current_semester": 5,
        "cgpa": 7.6,
        "backlogs": 1,
        "goal_id": "GOAL_TRACK_DA",
        "weekly_hours_cap": 14,
        "credit_cap": 20,
        "interests": ["data"],
        "aims": "Interested in data",
        "learning_style": "video",
        "completed_course_ids": [c for c in all_codes if c != "EE2L001"],
    })
    assert r.status_code == 200, r.text
    return r.json(), all_codes


def test_overview_includes_completed_courses_and_learning_style():
    ov, all_codes = _create_sample_signup()
    assert ov["learning_style"] == "video"
    assert "EE2L001" not in ov["completed_courses"]
    assert len(ov["completed_courses"]) == len(all_codes) - 1


def test_update_weekly_hours_and_credit_cap_rebuilds_plan():
    _create_sample_signup()
    before_plan = client.get("/api/v2/students/STU_UPD_T1/plan").json()
    assert before_plan["version"] == 1

    r = client.patch("/api/v2/students/STU_UPD_T1", json={
        "weekly_hours_cap": 26,
        "credit_cap": 24,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["status"] == "updated"
    assert set(data["changed_fields"]) == {"weekly_hours_cap", "credit_cap"}
    assert data["overview"]["weekly_hours_cap"] == 26.0
    assert data["overview"]["credit_cap"] == 24.0
    assert data["plan_version"] == 2

    after_plan = client.get("/api/v2/students/STU_UPD_T1/plan").json()
    assert after_plan["version"] == 2
    assert after_plan["horizon"]["weekly_budget"]["cap_hours"] == 26.0


def test_update_name_goal_semester_cgpa_courses_and_learning_style():
    _, all_codes = _create_sample_signup()
    r = client.patch("/api/v2/students/STU_UPD_T1", json={
        "name": "Riya Updated",
        "current_semester": 6,
        "cgpa": 8.45,
        "goal_id": "GOAL_TRACK_AIML",
        "interests": ["deep learning", "vision"],
        "aims": "Interested in deep learning, vision",
        "learning_style": "practice",
        "completed_course_ids": all_codes,
        "not_passed_course_ids": [],
        "backlogs": 0,
    })
    assert r.status_code == 200, r.text
    data = r.json()
    ov = data["overview"]
    assert ov["name"] == "Riya Updated"
    assert ov["current_semester"] == 6
    assert ov["cgpa"] == 8.45
    assert ov["backlogs"] == 0
    assert ov["goal_id"] == "GOAL_TRACK_AIML"
    assert ov["learning_style"] == "practice"
    assert [i["topic"] for i in ov["interests"]] == ["deep learning", "vision"]
    assert "EE2L001" in ov["completed_courses"]

    # Plan reflects cleared backlog and updated goal
    plan = client.get("/api/v2/students/STU_UPD_T1/plan").json()
    assert plan["goal_id"] == "GOAL_TRACK_AIML"

    # Chat memory updated learning style
    mem = StudentMemory.parse(roadmap_orchestrator._load_memory_summary("STU_UPD_T1"))
    assert mem.preferences["learning_style"]["value"] == "practice"


def test_clear_optional_fields_and_preserve_seed_courses():
    client.post(f"/api/v2/students/{SEED_ID}/select", json={})
    before_ov = client.get(f"/api/v2/students/{SEED_ID}/overview").json()
    before_count = before_ov["completed_count"]
    assert before_count > 0

    r = client.patch(f"/api/v2/students/{SEED_ID}", json={
        "weekly_hours_cap": 10,
        "clear_cgpa": True,
        "clear_credit_cap": True,
        "learning_style": "",
    })
    assert r.status_code == 200, r.text
    ov = r.json()["overview"]
    assert ov["weekly_hours_cap"] == 10.0
    assert ov["cgpa"] is None
    assert ov["credit_cap"] is None
    assert ov["learning_style"] is None
    assert ov["completed_count"] == before_count


def test_unchanged_profile_does_not_bump_plan_version():
    _create_sample_signup()
    v1 = client.get("/api/v2/students/STU_UPD_T1/plan").json()["version"]
    r = client.patch("/api/v2/students/STU_UPD_T1", json={"name": "Riya Initial", "weekly_hours_cap": 14})
    assert r.status_code == 200
    assert r.json()["status"] == "unchanged"
    assert r.json()["changed_fields"] == []
    assert r.json()["plan_version"] == v1


def test_update_profile_validation_and_404():
    assert client.patch("/api/v2/students/NO_SUCH_STUDENT_XYZ", json={"name": "Alice"}).status_code == 404

    _create_sample_signup()
    bad_payloads = [
        {"name": "X"},
        {"programme_id": "BTECH_CS"},
        {"current_semester": 0},
        {"current_semester": 9},
        {"cgpa": -0.5},
        {"cgpa": 10.5},
        {"backlogs": -1},
        {"weekly_hours_cap": 0},
        {"weekly_hours_cap": 120},
        {"credit_cap": 0},
        {"goal_id": "GOAL_DOES_NOT_EXIST"},
        {"goal_id": "GOAL_MM_PROCESS_ENGINEER"},  # MME goal for EE student
        {"learning_style": "audio"},
    ]
    for bad in bad_payloads:
        res = client.patch("/api/v2/students/STU_UPD_T1", json=bad)
        assert res.status_code == 400, (bad, res.status_code, res.text)


def test_update_profile_propagates_to_admin_and_roster_endpoints():
    # 1. Newly signed-up student appears in Admin and v2/v1 student lists with live fields
    _create_sample_signup("STU_UPD_ADM")
    adm_rows = {r["student_id"]: r for r in client.get("/api/admin/students").json()["students"]}
    assert "STU_UPD_ADM" in adm_rows
    assert adm_rows["STU_UPD_ADM"]["goal_id"] == "GOAL_TRACK_DA"
    assert adm_rows["STU_UPD_ADM"]["weekly_hours_cap"] == 14.0
    assert adm_rows["STU_UPD_ADM"]["plan_version"] == 1

    # 2. Update profile on a seed student (including branch, hours, cap, goal, cgpa, interests)
    client.post(f"/api/v2/students/{SEED_ID}/select", json={})
    ec = client.get("/api/v2/programmes/BTECH_MM/earlier-courses?semester=6").json()
    mm_cids = [c["course_id"] for s in ec["semesters"] for c in s["courses"]]

    r = client.patch(f"/api/v2/students/{SEED_ID}", json={
        "name": "Seed Student Edited",
        "programme_id": "BTECH_MM",
        "current_semester": 6,
        "cgpa": 8.75,
        "goal_id": "GOAL_MM_PROCESS_ENGINEER",
        "weekly_hours_cap": 28,
        "credit_cap": 22,
        "interests": ["Steelmaking", "Thermodynamics"],
        "aims": "Interested in Steelmaking, Thermodynamics",
        "completed_course_ids": mm_cids,
        "not_passed_course_ids": [],
        "backlogs": 0,
        "learning_style": "reading",
    })
    assert r.status_code == 200, r.text
    new_ver = r.json()["plan_version"]

    # Admin list (/api/admin/students) reflects every updated field
    adm_list = {x["student_id"]: x for x in client.get("/api/admin/students").json()["students"]}
    row = adm_list[SEED_ID]
    assert row["name"] == "Seed Student Edited"
    assert row["programme_id"] == "BTECH_MM"
    assert row["current_semester"] == 6
    assert row["cgpa"] == 8.75
    assert row["goal_id"] == "GOAL_MM_PROCESS_ENGINEER"
    assert row["weekly_hours_cap"] == 28.0
    assert row["credit_cap"] == 22.0
    assert row["plan_version"] == new_ver

    # Admin detail (/api/admin/students/{id}) reflects every updated field + transcript + versions
    det = client.get(f"/api/admin/students/{SEED_ID}").json()
    assert det["student"]["name"] == "Seed Student Edited"
    assert det["student"]["programme_id"] == "BTECH_MM"
    assert det["student"]["current_semester"] == 6
    assert det["student"]["cgpa"] == 8.75
    assert det["goal_id"] == "GOAL_MM_PROCESS_ENGINEER"
    assert det["weekly_hours_cap"] == 28.0
    assert det["credit_cap"] == 22.0
    assert det["aims"] == "Interested in Steelmaking, Thermodynamics"
    assert [i["topic"] for i in det["interests"]] == ["Steelmaking", "Thermodynamics"]
    assert {c["course_id"] for c in det["transcript"]} == set(mm_cids)
    assert det["plan_version"] == new_ver

    # Admin reprocess log records the profile update
    log = client.get("/api/admin/reprocess-log?limit=10").json()["recent"]
    assert any(e["target"] == SEED_ID and e["new_version"] == new_ver for e in log)

    # Roster endpoints (/api/v2/students and /api/students) reflect updated student and new signup
    v2_rows = {x["student_id"]: x for x in client.get("/api/v2/students").json()["students"]}
    assert v2_rows[SEED_ID]["name"] == "Seed Student Edited"
    assert v2_rows[SEED_ID]["programme_id"] == "BTECH_MM"
    assert v2_rows[SEED_ID]["goal_id"] == "GOAL_MM_PROCESS_ENGINEER"
    assert "STU_UPD_ADM" in v2_rows


def test_update_profile_persists_to_postgres_and_survives_memory_reload(monkeypatch):
    import os
    if os.getenv("EBUDDY_TEST_DB_READY") != "1":
        pytest.skip("PostgreSQL ebuddy_test not available")

    from app.db import persistence
    from app.services.reprocess_service import reprocess_service

    monkeypatch.setenv("EBUDDY_DB_SYNC", "auto")
    persistence._state["ok"] = None
    persistence._state["checked_at"] = 0.0
    try:
        assert persistence.db_available(ttl=0) is True

        # Create a new student and update their profile with DB sync ON
        _create_sample_signup("STU_DB_RT1")
        r = client.patch("/api/v2/students/STU_DB_RT1", json={
            "name": "DB Roundtrip Student",
            "weekly_hours_cap": 30,
            "credit_cap": 24,
            "cgpa": 8.9,
            "goal_id": "GOAL_TRACK_AIML",
            "interests": ["NLP", "Transformers"],
            "aims": "Interested in NLP, Transformers",
            "learning_style": "practice",
        })
        assert r.status_code == 200, r.text
        ver = r.json()["plan_version"]

        # Also update a seed student and clear their CGPA
        client.post(f"/api/v2/students/{SEED_ID}/select", json={})
        r_seed = client.patch(f"/api/v2/students/{SEED_ID}", json={
            "name": "Seed Persisted",
            "weekly_hours_cap": 25,
            "clear_cgpa": True,
            "goal_id": "GOAL_TRACK_SDE",
        })
        assert r_seed.status_code == 200, r_seed.text

        # Wipe in-memory state (simulating server restart) and verify DB reload restores everything
        reprocess_service.reset_memory()

        adm_list = {x["student_id"]: x for x in client.get("/api/admin/students").json()["students"]}
        assert adm_list["STU_DB_RT1"]["name"] == "DB Roundtrip Student"
        assert adm_list["STU_DB_RT1"]["weekly_hours_cap"] == 30.0
        assert adm_list["STU_DB_RT1"]["credit_cap"] == 24.0
        assert adm_list["STU_DB_RT1"]["goal_id"] == "GOAL_TRACK_AIML"
        assert adm_list["STU_DB_RT1"]["plan_version"] == ver

        det = client.get("/api/admin/students/STU_DB_RT1").json()
        assert det["student"]["name"] == "DB Roundtrip Student"
        assert det["weekly_hours_cap"] == 30.0
        assert det["credit_cap"] == 24.0
        assert det["goal_id"] == "GOAL_TRACK_AIML"
        assert [i["topic"] for i in det["interests"]] == ["NLP", "Transformers"]

        ov = client.get("/api/v2/students/STU_DB_RT1/overview").json()
        assert ov["learning_style"] == "practice"
        assert ov["plan_version"] == ver

        seed_det = client.get(f"/api/admin/students/{SEED_ID}").json()
        assert seed_det["student"]["name"] == "Seed Persisted"
        assert seed_det["student"]["cgpa"] is None
        assert seed_det["weekly_hours_cap"] == 25.0
        assert seed_det["goal_id"] == "GOAL_TRACK_SDE"
    finally:
        monkeypatch.setenv("EBUDDY_DB_SYNC", "off")
        persistence._state["ok"] = None
        persistence._state["checked_at"] = 0.0

