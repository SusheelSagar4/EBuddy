from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_app_shell_contains_higher_studies_nav_and_assets():
    r_index = client.get("/app/")
    assert r_index.status_code == 200
    assert "#higher-studies" in r_index.text
    assert "#mba" in r_index.text

    r_js = client.get("/app/src/screens/higher_studies.js")
    assert r_js.status_code == 200
    assert "renderHigherStudies" in r_js.text

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "/app/#higher-studies" in r_root.text


def test_higher_studies_overview_ee_and_mm():
    r_ee = client.get("/api/higher-studies/overview?student_id=STU_EE_2026_01")
    assert r_ee.status_code == 200
    d_ee = r_ee.json()
    assert d_ee["student"]["department"] == "EE"
    assert d_ee["stats"]["total_faculty"] == 44
    assert d_ee["stats"]["total_projects"] == 196
    assert d_ee["stats"]["total_indexed_papers"] == 120
    assert d_ee["stats"]["total_selected_publications"] == 102
    assert len(d_ee["higher_studies_goals"]) >= 2
    assert len(d_ee["pathways_and_fellowships"]) >= 2

    r_mm = client.get("/api/higher-studies/overview?student_id=STU_MM_2026_01")
    assert r_mm.status_code == 200
    assert r_mm.json()["student"]["department"] == "MM"


def test_professors_list_filters_and_ranking():
    r_ee = client.get("/api/higher-studies/professors?department=EE&student_id=STU_EE_2026_01&rank=true")
    assert r_ee.status_code == 200
    d_ee = r_ee.json()
    assert d_ee["count"] == 27
    assert "match_score" in d_ee["professors"][0]

    r_search = client.get("/api/higher-studies/professors?query=Samantaray")
    assert r_search.status_code == 200
    d_search = r_search.json()
    assert d_search["count"] >= 1
    assert any(p["faculty_id"] == "FAC_PROF_SUBHRANSU_RANJAN_SAMANTARAY" for p in d_search["professors"])


def test_professor_detail_projects_consultancies_and_papers():
    # EE professor with sponsored research projects and indexed library papers
    r_ee = client.get("/api/higher-studies/professors/FAC_PROF_SUBHRANSU_RANJAN_SAMANTARAY")
    assert r_ee.status_code == 200
    d_ee = r_ee.json()
    assert d_ee["professor"]["faculty_id"] == "FAC_PROF_SUBHRANSU_RANJAN_SAMANTARAY"
    assert len(d_ee["projects"]) >= 5
    assert len(d_ee["indexed_papers"]) >= 1
    first_proj = d_ee["projects"][0]
    assert "funding_agency" in first_proj
    assert "scope_text" in first_proj
    assert "keywords" in first_proj
    assert "faculty_members" in first_proj

    # MM professor with projects, consultancies, and selected publications
    r_mm = client.get("/api/higher-studies/professors/FAC_MM_06")
    assert r_mm.status_code == 200
    d_mm = r_mm.json()
    assert len(d_mm["projects"]) >= 1
    assert len(d_mm["consultancies"]) >= 1
    assert len(d_mm["selected_publications"]) >= 1

    r_mm2 = client.get("/api/higher-studies/professors/FAC_MM_02")
    assert r_mm2.status_code == 200
    d_mm2 = r_mm2.json()
    assert len(d_mm2["projects"]) >= 5
    assert len(d_mm2["selected_publications"]) >= 5

    # Unknown professor returns 404
    r_missing = client.get("/api/higher-studies/professors/FAC_DOES_NOT_EXIST")
    assert r_missing.status_code == 404


def test_projects_and_papers_endpoints_and_oa_compliance():
    r_proj = client.get("/api/higher-studies/projects?department=EE&funded_only=true&query=Substation")
    assert r_proj.status_code == 200
    d_proj = r_proj.json()
    assert d_proj["count"] >= 1
    assert d_proj["projects"][0]["grant_lakhs"] is not None

    r_papers = client.get("/api/higher-studies/papers?open_access_only=true")
    assert r_papers.status_code == 200
    d_papers = r_papers.json()
    assert d_papers["total_indexed_papers"] >= 30
    oa_id = d_papers["indexed_papers"][0]["paper_id"]

    # OA paper detail
    r_oa = client.get(f"/api/higher-studies/papers/{oa_id}")
    assert r_oa.status_code == 200
    assert r_oa.json()["open_access"] is True
    assert not (r_oa.json().get("doi_url") or "").startswith("https://doi.org/http")

    # Non-OA paper must not expose chunk_id
    r_all_papers = client.get("/api/higher-studies/papers?include_publications=false&limit=120")
    non_oa = next(p for p in r_all_papers.json()["indexed_papers"] if not p["open_access"])
    r_non_oa = client.get(f"/api/higher-studies/papers/{non_oa['paper_id']}")
    assert r_non_oa.status_code == 200
    sec0 = r_non_oa.json()["annotated_sections"][0]
    assert "chunk_id" not in sec0
    assert "Per academic data ethics guidelines" in sec0.get("notice", "")

    # Paper comprehension quiz grading
    r_quiz = client.post(
        f"/api/higher-studies/papers/{oa_id}/quiz",
        json={
            "student_id": "STU_EE_2026_01",
            "answers": {
                f"QUIZ_{oa_id}_01": "A",
                f"QUIZ_{oa_id}_02": "A",
            },
        },
    )
    assert r_quiz.status_code == 200
    assert r_quiz.json()["passed"] is True
    assert r_quiz.json()["score"] == 100.0


def test_approach_draft_readiness_and_chat_professor_lookup():
    r_ready = client.get("/api/higher-studies/readiness/STU_EE_2026_01")
    assert r_ready.status_code == 200
    assert "passed" in r_ready.json()

    r_app = client.post(
        "/api/higher-studies/approach",
        json={
            "student_id": "STU_EE_2026_01",
            "faculty_id": "FAC_PROF_SUBHRANSU_RANJAN_SAMANTARAY",
            "available_hours_weekly": 10.0,
        },
    )
    assert r_app.status_code == 200
    d_app = r_app.json()
    assert "never contacts faculty" in d_app["draft_email"].lower()
    assert len(d_app["interview_questions"]) == 5

    r_chat = client.post(
        "/api/student/STU_EE_2026_01/chat",
        json={"message": "Tell me about Prof. Samantaray projects and research papers"},
    )
    assert r_chat.status_code == 200
    d_chat = r_chat.json()
    assert "PROJ_EE_" in d_chat["response"]
    assert "PAPER_EE_" in d_chat["response"]
