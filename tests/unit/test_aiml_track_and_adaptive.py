"""Unit tests for rebuilt AI/ML track: header-name Excel mapping, A/B/C shared tests, and track-isolated adaptive routing."""
import csv
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.abspath("."))

from app.kb.track_repo import track_repo
from app.kb.video_test_repo import VideoTestRepository
from app.services import video_test_service as vts_mod
from app.services.adaptive_routing_service import adaptive_routing_service
from app.services.video_test_service import VideoTestNotFoundError, VideoTestService


def test_aiml_excel_header_mapping_ignores_column_order(tmp_path):
    """Verify build_csvs maps Playlists columns by header name rather than fixed position."""
    if not (os.path.exists("aiml/scripts/build_csvs.py") and os.path.exists("data/source/AI_ML_Roadmap_with_Playlists.xlsx")):
        pytest.skip("Source Excel and build script are excluded from slim runtime container.")
    import openpyxl
    from aiml.scripts.build_csvs import build as build_aiml_csvs

    wb = openpyxl.load_workbook("data/source/AI_ML_Roadmap_with_Playlists.xlsx", data_only=True)
    wb_reordered = openpyxl.Workbook()
    ws_rm = wb_reordered.active
    ws_rm.title = "Roadmap"
    for row in wb["Roadmap"].iter_rows(values_only=True):
        ws_rm.append(list(row))

    ws_pl_src = wb["Playlists"]
    ws_pl_dst = wb_reordered.create_sheet("Playlists")
    hdr = [ws_pl_src.cell(1, c).value for c in range(1, ws_pl_src.max_column + 1)]
    # Reverse column order completely to verify pure header-name lookup
    perm = list(reversed(range(len(hdr))))
    ws_pl_dst.append([hdr[i] for i in perm])
    for r in range(2, ws_pl_src.max_row + 1):
        out_row = []
        for idx_pos, i in enumerate(perm, start=1):
            cell = ws_pl_src.cell(r, i + 1)
            val = cell.hyperlink.target if (hdr[i] == "Link" and cell.hyperlink) else cell.value
            out_row.append(val)
        ws_pl_dst.append(out_row)

    xlsx_tmp = str(tmp_path / "reordered.xlsx")
    wb_reordered.save(xlsx_tmp)
    out_dir = str(tmp_path / "out")
    counts = build_aiml_csvs(excel_path=xlsx_tmp, output_dir=out_dir)
    assert counts == {"phases": 6, "resources": 63, "prerequisites": 21}
    with open(os.path.join(out_dir, "02_phase_resources.csv"), "r", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 63
    assert rows[0]["resource_id"] == "AIML-R01A"
    assert rows[0]["url_or_access_reference"].startswith("http")
    assert any(r["platform_author"] == "Search by topic" for r in rows)
    assert any(r["platform_author"] == "Channel not named on the source page" for r in rows)


def test_aiml_track_and_video_repo_isolation():
    aiml_track = track_repo.get("aiml")
    sde_track = track_repo.get("sde")
    assert aiml_track and len(aiml_track["phases"]) == 6
    assert sum(len(p["resources"]) for p in aiml_track["phases"]) == 63
    # SDE data untouched
    assert sde_track and len(sde_track["phases"]) == 8
    assert sum(len(p["resources"]) for p in sde_track["phases"]) == 105

    repo = vts_mod.video_test_repo
    sde_s1 = repo.get_test_by_step(1, domain="sde")
    aiml_s1 = repo.get_test_by_step(1, domain="aiml")
    assert sde_s1 and aiml_s1
    assert sde_s1["test_id"] != aiml_s1["test_id"]
    assert sde_s1["video_id"] == "SDE-R01A" and aiml_s1["video_id"] == "AIML-R01A"

    # A/B/C playlists share the same step test for AI/ML
    t4a = repo.get_test_by_video("AIML-R04A")
    t4b = repo.get_test_by_video("AIML-R04B")
    t4c = repo.get_test_by_video("AIML-R04C")
    assert t4a and t4b and t4c
    assert t4a["test_id"] == t4b["test_id"] == t4c["test_id"] == "STEST_AIML_04"

    # Steps 20 & 21 unpublished
    for s in (20, 21):
        t = repo.get_test_by_step(s, domain="aiml")
        assert t and t["is_published"] is False and t["question_ids"] == []


def _make_q(qid: str, domain: str, cid: str, sub: str, qtype: str) -> dict:
    return {
        "question_id": qid,
        "domain": domain,
        "stem": f"{domain} {qid} on {sub}",
        "difficulty": "medium",
        "sub_topic": sub,
        "question_type": qtype,
        "explanation": f"Explanation for {qid}.",
        "explanation_generated": False,
        "source_name": "Unit Fixture",
        "source_url": "https://example.org/u",
        "licence": "MIT",
        "copyright_holder": "Unit",
        "concept_ids": [cid],
        "options": [
            {"option_id": f"{qid}__OPT_1", "text": "Correct", "is_correct": True},
            {"option_id": f"{qid}__OPT_2", "text": "Wrong A", "is_correct": False},
            {"option_id": f"{qid}__OPT_3", "text": "Wrong B", "is_correct": False},
            {"option_id": f"{qid}__OPT_4", "text": "Wrong C", "is_correct": False},
        ],
    }


def test_aiml_adaptive_routing_all_transitions_and_sde_independence(tmp_path, monkeypatch):
    seed_dir = str(tmp_path / "seed")
    os.makedirs(seed_dir, exist_ok=True)
    concepts = [
        {"concept_id": "CON_AIML_1", "name": "Python for ML", "domain": "aiml", "kb_skill_id": "SKILL_PROGRAMMING_DS"},
        {"concept_id": "CON_AIML_2", "name": "NumPy", "domain": "aiml", "kb_skill_id": "SKILL_PROGRAMMING_DS"},
        {"concept_id": "CON_SDE_1", "name": "SDE Lang", "domain": "sde", "kb_skill_id": "SKILL_PROGRAMMING_DS"},
    ]
    questions = []
    for i in range(1, 6):
        questions.append(_make_q(f"A1_C{i}", "aiml", "CON_AIML_1", "SubC", "conceptual"))
        questions.append(_make_q(f"A1_A{i}", "aiml", "CON_AIML_1", "SubA", "applied"))
        questions.append(_make_q(f"A2_C{i}", "aiml", "CON_AIML_2", "SubC", "conceptual"))
        questions.append(_make_q(f"A2_A{i}", "aiml", "CON_AIML_2", "SubA", "applied"))
        questions.append(_make_q(f"S1_C{i}", "sde", "CON_SDE_1", "SubC", "conceptual"))
        questions.append(_make_q(f"S1_A{i}", "sde", "CON_SDE_1", "SubA", "applied"))
    mappings = [
        {"video_id": "AIML-R01A", "concept_id": "CON_AIML_1", "confidence": 1.0, "verified": True},
        {"video_id": "AIML-R02A", "concept_id": "CON_AIML_2", "confidence": 1.0, "verified": True},
        {"video_id": "SDE-R01A", "concept_id": "CON_SDE_1", "confidence": 1.0, "verified": True},
    ]
    tests = [
        {
            "test_id": "STEST_AIML_01", "video_id": "AIML-R01A", "step_number": 1,
            "playlist_video_ids": ["AIML-R01A", "AIML-R01B", "AIML-R01C"], "domain": "aiml",
            "title": "Step 1", "draw_count": 10, "subtopics": ["SubC", "SubA"], "time_limit_seconds": 600,
            "pass_percentage": 70.0, "is_published": True,
            "question_ids": [q["question_id"] for q in questions if q["question_id"].startswith("A1_")],
        },
        {
            "test_id": "STEST_AIML_02", "video_id": "AIML-R02A", "step_number": 2,
            "playlist_video_ids": ["AIML-R02A", "AIML-R02B", "AIML-R02C"], "domain": "aiml",
            "title": "Step 2", "draw_count": 10, "subtopics": ["SubC", "SubA"], "time_limit_seconds": 600,
            "pass_percentage": 70.0, "is_published": True,
            "question_ids": [q["question_id"] for q in questions if q["question_id"].startswith("A2_")],
        },
        {
            "test_id": "STEST_AIML_20", "video_id": "AIML-R20A", "step_number": 20,
            "playlist_video_ids": ["AIML-R20A", "AIML-R20B", "AIML-R20C"], "domain": "aiml", "test_mode": "none",
            "title": "Step 20", "draw_count": 0, "subtopics": [], "time_limit_seconds": 0,
            "pass_percentage": 70.0, "is_published": False, "unpublished_reason": "No MCQ", "question_ids": [],
        },
        {
            "test_id": "STEST_SDE_01", "video_id": "SDE-R01A", "step_number": 1,
            "playlist_video_ids": ["SDE-R01A", "SDE-R01B", "SDE-R01C"], "domain": "sde",
            "title": "SDE Step 1", "draw_count": 10, "subtopics": ["SubC", "SubA"], "time_limit_seconds": 600,
            "pass_percentage": 70.0, "is_published": True,
            "question_ids": [q["question_id"] for q in questions if q["question_id"].startswith("S1_")],
        },
    ]
    for fn, data in (("concepts.json", concepts), ("questions.json", questions), ("video_concept_map.json", mappings), ("video_tests.json", tests)):
        json.dump(data, open(os.path.join(seed_dir, fn), "w", encoding="utf-8"))

    aiml_csv = str(tmp_path / "aiml.csv")
    with open(aiml_csv, "w", encoding="utf-8") as f:
        f.write("step_number,phase_id,domain_sub_track,what_to_learn,tier,tier_meaning,resource_id,resource_title,platform_author,url_or_access_reference,link_type,link_verified,notes\n")
        for sn in (1, 2):
            for tr in ("A", "B", "C"):
                f.write(f"{sn},0_Foundations,Step {sn},Cover, {tr},Desc,AIML-R{sn:02d}{tr},Title {sn}{tr},Creator,https://example.org/{sn}{tr},Search,FALSE,\n".replace(", ", ","))
    sde_csv = str(tmp_path / "sde.csv")
    with open(sde_csv, "w", encoding="utf-8") as f:
        f.write("step_number,phase_id,topic_skill,what_to_learn,tier,tier_meaning,resource_title,creator,url,link_type,link_verified,notes\n")
        for tr in ("A", "B", "C"):
            f.write(f"1,P1,Lang,Syntax,{tr},Desc,Title {tr},Creator,https://example.org/sde{tr},Search,FALSE,\n")

    repo = VideoTestRepository(seed_dir=seed_dir, sde_csv=sde_csv, aiml_csv=aiml_csv)
    svc = VideoTestService()
    monkeypatch.setattr(vts_mod, "video_test_repo", repo)
    monkeypatch.setattr("app.db.video_test_persistence._run", lambda fn, default=None: default)
    adaptive_routing_service.reset()

    sid = "STU_AIML_ISO"
    # Unpublished Step 20 cannot start attempt
    with pytest.raises(VideoTestNotFoundError):
        svc.start_or_resume_attempt(sid, "AIML-R20A")

    def _run_attempt(vid: str, score_c: int, score_a: int):
        att = svc.start_or_resume_attempt(sid, vid, force_new=True)
        c_ok = 0
        a_ok = 0
        snap = {}
        for q in att["questions"]:
            qid = q["question_id"]
            is_c = "_C" in qid
            want_corr = (c_ok < score_c) if is_c else (a_ok < score_a)
            if want_corr:
                if is_c:
                    c_ok += 1
                else:
                    a_ok += 1
                oid = next(o["option_id"] for o in repo.get_question(qid)["options"] if o["is_correct"])
            else:
                oid = next(o["option_id"] for o in repo.get_question(qid)["options"] if not o["is_correct"])
            snap[qid] = oid
        return svc.submit_attempt(sid, att["attempt_id"], answers_snapshot=snap)

    # 1) <30% on Step 1 -> RELEARN offer; SDE state stays completely isolated on Tier A
    r1 = _run_attempt("AIML-R01A", 1, 1)  # 20%
    assert r1["offer"]["kind"] == "relearn" and r1["offer"]["domain"] == "aiml"
    assert adaptive_routing_service.get_tier(sid, domain="sde") == "A"
    assert adaptive_routing_service.get_pending_offers(sid, domain="sde") == []

    acc1 = adaptive_routing_service.accept_offer(sid, r1["offer"]["offer_id"], svc.get_student_attempts_snapshot(sid))
    assert acc1["active_revision"]["step_number"] == 1
    # Step 2 is on_hold for aiml, while SDE has NO active revision
    listed = {t["step_number"]: t for t in svc.list_tests_for_student(sid, domain="aiml")}
    assert listed[1]["revision_active"] is True and listed[2]["on_hold"] is True
    assert adaptive_routing_service.get_active_revision(sid, domain="sde") is None

    # Complete revision -> on_hold lifted
    adaptive_routing_service.complete_revision(sid, step_number=1, action="done_revising", submitted_attempts=svc.get_student_attempts_snapshot(sid), domain="aiml")
    listed2 = {t["step_number"]: t for t in svc.list_tests_for_student(sid, domain="aiml")}
    assert listed2[1]["revision_active"] is False and listed2[2]["on_hold"] is False

    # 2) Two consecutive <50% with low conceptual -> SWITCH to Tier B (SDE stays Tier A)
    _run_attempt("AIML-R01A", 1, 3)  # 40%
    r2 = _run_attempt("AIML-R02A", 1, 3)  # 40%
    assert r2["offer"]["kind"] == "switch" and r2["offer"]["payload"]["target_tier"] == "B"
    acc2 = adaptive_routing_service.accept_offer(sid, r2["offer"]["offer_id"], svc.get_student_attempts_snapshot(sid))
    assert acc2["tier"] == "B"
    assert adaptive_routing_service.get_tier(sid, domain="aiml") == "B"
    assert adaptive_routing_service.get_tier(sid, domain="sde") == "A"

    # 3) Two consecutive >=60% on Tier B -> RETURN to Tier A
    _run_attempt("AIML-R01B", 3, 3)  # 60%
    r3 = _run_attempt("AIML-R02B", 4, 3)  # 70%
    assert r3["offer"]["kind"] == "return" and r3["offer"]["payload"]["target_tier"] == "A"
    acc3 = adaptive_routing_service.accept_offer(sid, r3["offer"]["offer_id"], svc.get_student_attempts_snapshot(sid))
    assert acc3["tier"] == "A"
    adaptive_routing_service.reset()
