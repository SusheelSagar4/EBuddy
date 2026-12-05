# AI/ML Track Rebuild — Phase 1 Discovery & Architecture Decisions

## Phase 1 Discovery Summary

- **Old AI/ML Roadmap Location:**
  - Source workbook: `aiml/data/AI_ML_Learning_Roadmap_KnowledgeBase-v2.xlsx`
  - Generated CSVs loaded into `TrackRepo._load_aiml()` (`app/kb/track_repo.py`) and PostgreSQL `kb.track*` via `scripts/seed_loader.py` (`load_career_tracks()`):
    - `aiml/output/curriculum/01_roadmap.csv` (6 phases: `0_Foundations`..`5_Research`)
    - `aiml/output/curriculum/02_phase_resources.csv` (55 flat `AIML-001`..`AIML-056` resources, built by `aiml/scripts/build_csvs.py`)
    - `aiml/output/curriculum/03_prerequisites.csv`
    - `aiml/output/events/*.csv` (`01_events_master.csv`, `02_phase_eligibility.csv`, `03_recommendation_rules.csv`, `04_domain_to_phase_map.csv` — 62 events)
  - Existing AI/ML quiz bank: `aiml/data/01_quiz_questions.csv` (487 verified MCQs across 55 `AIML-001`..`AIML-056` resources) served read-only by `app/kb/aiml_quiz_repo.py` at `/api/v2/quizzes*`.
  - DB skill mappings: `data/seed/kb/track_phase_skill.csv` maps `aiml` phases `0_Foundations`..`5_Research` to `SKILL_ENGINEERING_MATH`, `SKILL_PROGRAMMING_DS`, `SKILL_PROBABILITY_STATS`, `SKILL_AI_ML`, `SKILL_DEEP_LEARNING`.
  - Synthetic students: 8 `aiml_career` students (`SYN_EE_S1_030`..`SYN_MM_S8_037`) mapped to `GOAL_TRACK_AIML`; `data/seed/student/skill_evidence.csv` has 0 hardcoded `AIML-*` step/resource IDs.

- **How the SDE Track Is Structured (Template to Match):**
  - Source Excel: `data/source/SDE_Prep_Roadmap_with_Playlists.xlsx` (`Roadmap`, `Playlists`, `Notes`).
  - Curriculum CSV builder: `sde/scripts/build_sde_csvs.py` generates `sde/output/curriculum/{01_sde_roadmap_overview.csv, 02_phase_learning_content.csv, 03_topic_checkpoints.csv, 04_project_repos.csv, 05_portfolio_projects.csv}` with `SDE-R{step:02d}{tier}` resource IDs across A/B/C tiers.
  - Step-level concepts & tests: `scripts/sde_concepts.py` (35 `CONCEPT_SDE_*` concepts + `STEP_SUBTOPICS`), `scripts/map_videos_to_concepts.py`, `scripts/fill_step_pools.py`, `scripts/seed_video_tests.py`, stored in `data/seed/video_tests/{concepts,questions,video_concept_map,video_tests}.json` (`STEST_SDE_01`..`STEST_SDE_35`, pool ~15–20, draw 10, Steps 27 & 35 excluded/unpublished).
  - Test runtime & adaptive routing: `app/kb/video_test_repo.py`, `app/services/video_test_service.py`, `app/services/adaptive_routing_service.py`, `app/db/video_test_persistence.py`, `migrations/004_adaptive_routing_up.sql`, `app/api/video_tests.py`, `app/api/buddy.py`, `app/engine/planner.py`, `app/services/plan_service.py`.

- **Data Analyst (DA) Rebuild Status:**
  - Inspected `data/source/`, `app/`, `scripts/`, and `web/`: **the Data Analyst rebuild is NOT present** (`DA-R*`, `CONCEPT_DA_*`, `STEST_DA_*` do not exist).
  - Therefore, we generalise the SDE step/tier/adaptive mechanism cleanly by `(student_id, domain)` (`domain` in `{"sde", "aiml"}`), keeping the design clean and extensible for future tracks while preserving SDE data and behaviour byte-for-byte.
  - Note: `app/config.py` already has `ADAPTIVE_STREAK_LEN: int = 2` (as well as `RELEARN_BELOW=30.0`, `SWITCH_BELOW=50.0`, `RETURN_AT_OR_ABOVE=60.0`, `MIN_TYPE_QUESTIONS=3`).

- **Locations Hardcoded to SDE or Old AI/ML Structure (Need Track Generalisation):**
  - `app/kb/track_repo.py`: `_load_aiml()` reads old `aiml/output/curriculum/01_roadmap.csv` + `02_phase_resources.csv`; updated to preserve phase groupings (`0_Foundations`..`5_Research`) across the 21 new Excel steps and emit `AIML-R{step:02d}{tier}` + tier metadata (`tier`, `purpose`, `tier_meaning`, `usage_guidance`, `step_number`, `link_verified`).
  - `app/kb/video_test_repo.py`: `DEFAULT_SDE_CSV` only loads SDE playlists and keys `tests_by_step` solely by `step_number` (collides once `aiml` adds Steps 1–21). Must load both SDE and AI/ML tiered playlist CSVs and index by `(domain, step_number)` + `video_id`.
  - `app/services/adaptive_routing_service.py`: hardcodes `EXCLUDED_STEPS = frozenset({27, 35})` and `domain != "sde"`; keys `_tiers`, `_offers`, `_revisions_by_student`, `_pre_reset_attempt_ids` by `student_id` only instead of `(student_id, domain)`.
  - `app/services/video_test_service.py`: `_allowed_languages_for_video` checks SDE steps 1 & 28; `list_tests_for_student`, `start_or_resume_attempt`, `submit_attempt`, `get_attempt_review` default to SDE tier/adaptive lookups without passing `test["domain"]`.
  - `app/services/plan_service.py`: `_snapshot()` stores `sde_tier` / `sde_revision_step` and `generate_plan()` only fetches `video_test_service.list_tests_for_student(..., domain="sde")`.
  - `app/engine/planner.py`: `_plan_track()` checks `if tid == "sde":` and formats `SDE-R{rev_step:02d}`.
  - `app/api/buddy.py`: `_sde_adaptive_context` and `_select_phase_resources_per_step` check `tid != "sde"` and `^(SDE-R(\d+))[A-Z]$`.
  - `app/api/video_tests.py`: `/adaptive-state`, `/offers*`, `/revision/complete` lack an optional `domain` parameter (defaulting to `"sde"`).
  - `app/db/video_test_persistence.py` + DB schema (`docker/init.sql` + new migration `005`): `student.student_tier`, `student.student_offer`, `student.student_revision` need a `domain` column (`DEFAULT 'sde'`) and composite keys `(student_id, domain)` / `(student_id, domain, step_number)`.
  - `scripts/seed_video_tests.py`: line 268 `DELETE FROM kb.video_test WHERE domain = 'sde'` should clear all `track_resource` tests.
  - Frontend (`web/src/`): `client.js` (`/adaptive-state`, `/offers*`, `/revision/complete` accept optional `domain`), `learn.js` (line 206/248 `'sde'`, `_select_phase_resources` rendering one card per step at active tier + Video Quizzes tab for `aiml`), `video_test.js` (line 96 `'sde'` and `"SDE Topic Quizzes"` header), `plan.js` & `progress.js` (pass track domain when invoking adaptive actions).
  - Existing tests tied to old 55-resource AI/ML bank: `tests/test_aiml_quiz.py` & `tests/test_inter_iit_upgrade.py`.

---

## Decision Log (Chronological, 1 Line Each)

- **Git isolation:** Initialized an isolated local git repo inside `EBuddy-main` (`baseline` branch -> `aiml-track-rebuild` branch, zero remotes, zero `main` branch) instead of committing upward into `C:\Users\Dhaval\.git`.
- **AI/ML Excel step ordering:** Kept the exact 1–21 step order from `AI_ML_Roadmap_with_Playlists.xlsx` sheet `Roadmap` without changing prerequisite ordering for maths steps 6–8 (per prompt rule).
- **Spreadsheet parsing rule:** Parsed `AI_ML_Roadmap_with_Playlists.xlsx` dynamically by column header name (since `Tier` and `Purpose` precede `Playlist / resource`) and extracted true URLs from Excel `.hyperlink.target`.
- **Unverified / generic links & creators:** Stored all 63 links (18 direct playlists, 42 YouTube searches, 3 channel pages) with their exact `Link type` and exact `Creator` strings (`"Search by topic"`, `"Channel not named on the source page"`) without fabricating URLs or creators.
- **Unpublished capstone steps (20 & 21):** Excluded Step 20 (`Projects & Kaggle`) and Step 21 (`Interview preparation`) from MCQ tests (`is_published=false`, zero questions) and excluded `{20, 21}` from AI/ML adaptive offers and return streaks via track-scoped config rather than deleting the steps.
- **Phase structure preservation:** Grouped the 21 new AI/ML steps across the existing 6 phase slots (`0_Foundations` steps 1–8, `1_Classical_ML` steps 9–12, `2_Deep_Learning` steps 13–15, `3_NLP_and_GenAI` steps 16–18, `4_MLOps_and_Projects` steps 19–20, `5_Interview_Readiness` step 21) so `data/seed/kb/track_phase_skill.csv` and event gating stay intact while all 21 Excel steps appear in order.
- **Archiving old AI/ML data:** Archived old AI/ML workbook and v1 curriculum CSVs into `aiml/archive/` instead of deleting any files; kept `aiml/data/01_quiz_questions.csv` as read-only source for reuse + legacy `/api/v2/quizzes` compatibility while updating `test_inter_iit_upgrade.py` & `test_aiml_quiz.py` cleanly.
- **Adaptation Streak Length:** Kept existing `ADAPTIVE_STREAK_LEN = 2` in `app/config.py` (matches target `STREAK_LEN = 2`).
- **API backward compatibility:** Defaulted optional `domain` query/body params on `/adaptive-state`, `/offers*`, `/revision/complete` to `"sde"` so all existing SDE callers and tests remain 100% backward-compatible.
- **AI/ML Step MCQ Sources & Publish Gate:** Populated 306 verified AI/ML MCQs across 16 published steps (`STEST_AIML_*`) strictly by reusing `aiml/data/01_quiz_questions.csv` (`CC BY 4.0`) and `da/output/quiz/01_question_bank.csv` (`CC BY 4.0`) plus MIT open datasets (`cais/mmlu`, `tuandunghcmut/coding-mcq-reasoning`); left Steps 6 (`SVD intuition=1`), 14 (`Saving models & TensorFlow basics=0`), and 18 (`Embeddings & vector stores=1`) `is_published=false` with explicit `unpublished_reason` because no `LLM_API_KEY` is configured for gap generation and fabricated/polluted items are forbidden.
- **Live browser verification status:** Automated Chrome DevTools browser verification could not connect (`C:\Users\Dhaval\AppData\Local\Google\Chrome\User Data\DevToolsActivePort` missing because Chrome remote debugging is not active on the host); left live server running at `http://127.0.0.1:8000` with API and mirror checks verified in CI.
