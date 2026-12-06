# EBuddy — Complete Project Context & Architecture Reference

> **Purpose of this document:** A single, self-contained technical reference covering how **EBuddy** (Adobe Personalised Learning Buddy for **B.Tech Electrical Engineering [EE]** and **B.Tech Metallurgical and Materials Engineering [MME]** at **the Institute**) works end-to-end: architecture, four-agent single-writer pipeline, deterministic engine vs. LLM split, database schema, every quiz/assessment mechanism across all career paths, frontend screens, APIs, scripts, and known caveats.

---

## 1. High-Level Overview & Core Design Rules

EBuddy implements the six-stage adaptive learning loop:
**Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery**

Supported goals span **17 goals** across **9 persona packages** and **6 major pathway families**:
1. **Core Engineering** (`ee_power_core`, `mme_materials_core`: Core Research & Core Industry/PSU)
2. **Non-Core Tech Tracks** (`sde_career` / SDE, `da_career` / Data Analyst, `aiml_career` / AI & ML)
3. **Higher Studies / M.Tech / MS(R) / PhD** (`core_higher_studies` — GATE EE / MT)
4. **MBA / Management** (`core_to_mba` — CAT & B-school prep)
5. **Civil Services** (`btech_upsc` — UPSC CSE)
6. **Entrepreneurship** (`student_startup` — Student Startup Founder)

### Non-Negotiable Architectural Rules
1. **Deterministic Core Decides; LLM Only Explains:** Python (`app/engine/`) and SQL decide every course, credit cap, prerequisite check, skill state, quiz grade (MCQ/numeric/MSQ/NAT), roadmap version, and mastery verdict. The LLM never chooses courses or overrides rules.
2. **LiteLLM Isolation & Air-Gapped Offline Mode:** Only `app/llm/client.py` may import `litellm` (enforced by `tests/unit/test_import_boundaries.py`). With `LLM_MODEL=fake` or no `LLM_API_KEY`, the entire app runs in offline deterministic mode with template fallbacks. `LITELLM_LOCAL_MODEL_COST_MAP=True` and `LITELLM_TELEMETRY=False` are locked.
3. **Single-Writer Rule for Roadmaps:** Agents 2, 3, and 4 can only emit `ChangeProposal` objects; **Agent 1 (`RoadmapPlannerAgent` via `plan_service`)** is the sole writer of roadmap versions, and every plan passes `PlanValidator` before reaching the student.
4. **Zero Rigid Timetables:** The system outputs weekly focus goals, study hours budgets, and calendar-factor adjustments (`1.0` teaching, `0.4` midsem, `0.2` endsem) — never day-by-day or hour-by-hour time-of-day schedules.
5. **Course Completion != Demonstrated Proficiency:** Passing a course is recorded in `course_completion` only. Demonstrating a skill requires assessed evidence (timed quiz / diagnostic / video topic test / rubric project / mock interview). Self-declarations are capped at level `40.0` and confidence `0.20` and never prove mastery.
6. **Zero External CDNs & Anonymization:** The frontend (`web/`) uses zero external CDNs, fonts, or scripts (`tests/unit/test_no_external_references.py`). Tracked files must never name the real institute or city (`tests/unit/test_no_institute_name.py`); always refer to **"the Institute"**.

---

## 2. Stack, Running, Configuration & Testing

### Tech Stack
- **Backend:** FastAPI, Uvicorn, Python 3.12 (container), Pydantic v2 (`app/contracts/`, contract version `1.4.0`), SQLAlchemy / `psycopg[binary]` (PostgreSQL 16), LiteLLM.
- **Database:** PostgreSQL 16 (`ebuddy` for dev, `ebuddy_test` exclusively for pytest) + Adminer `4.8.1`.
- **Frontend:** Vanilla ES modules in `web/` (no build step), served by FastAPI at `/app/` with `Cache-Control: no-cache` (`RevalidatingStaticFiles`). Older Jinja2 pages remain at `/legacy-home`, `/goals`, `/roadmap`, `/diagnostic`, `/chat`.

### Quick Start (Docker Compose — Recommended)
```bash
docker compose up -d --build
```
- **Landing page / Web App:** `http://localhost:8000/app/#welcome` and `http://localhost:8000/app/` (`/` redirects to `/app/`)
- **Swagger API Docs:** `http://localhost:8000/docs`
- **Health Check:** `http://localhost:8000/health` (also `/api/health`)
- **Adminer:** `http://localhost:8080` (loopback `127.0.0.1` only; System: PostgreSQL, Server: `db`, User: `ebuddy_user`, Password: `ebuddy_password`, Database: `ebuddy`)

On container startup, `docker/entrypoint.sh` runs `docker/wait_for_db.py`. If `ops.seed_state` does not report `completed`, it runs `python scripts/seed_loader.py --reset` in one transaction. If PostgreSQL is unreachable, the app starts in in-memory seed-file mode.

### Running Without Docker
```bash
pip install -r requirements.txt -c constraints.txt
python scripts/seed_loader.py --reset   # requires local PostgreSQL 16
python -m uvicorn app.main:app --port 8000
```

### Environment Variables (`.env.example` & `app/config.py`)
- `LLM_MODEL` (default `fake` in `app/config.py`, `openai/gpt-5-mini` in `.env.example` / `docker-compose.yml`), `LLM_API_KEY`, `LLM_API_BASE`
- `EMBEDDING_MODEL` (`openai/text-embedding-3-small`), `EMBEDDING_DIMENSIONS` (`768`)
- `LLM_TIMEOUT_SECONDS` (`12`), `LLM_MAX_RETRIES` (`2`), `LLM_BREAKER_THRESHOLD` (`3`), `LLM_BREAKER_COOLDOWN_SECONDS` (`60`)
- `DATABASE_URL` (`postgresql+psycopg://ebuddy_user:ebuddy_password@db:5432/ebuddy`), `LOCAL_DATABASE_URL` (`...@localhost:5432/ebuddy`), `TEST_DATABASE_URL`
- `EBUDDY_DB_SYNC` (`auto` by default; `off` disables DB reads/writes for hermetic tests)
- `REPROCESS_POLL_SECONDS` (`2`)
- `APP_PORT` (`8000`), `ADMINER_PORT` (`8080`), `ADMIN_TOKEN` (empty = open local demo; when set, `/api/admin/*` requires `X-Admin-Token`)
- `MAX_REQUEST_BYTES` (`1048576` — 1 MiB, enforced by `RequestSizeLimitMiddleware` returning `413`)
- `EBUDDY_TODAY` (`YYYY-MM-DD` override for `app/core/clock.py`, default `Asia/Kolkata`)
- **SDE Adaptive Routing Thresholds (`app/config.py`):** `ADAPTIVE_RELEARN_BELOW=30.0`, `ADAPTIVE_SWITCH_BELOW=50.0`, `ADAPTIVE_STREAK_LEN=2`, `ADAPTIVE_RETURN_AT_OR_ABOVE=60.0`, `ADAPTIVE_MIN_TYPE_QUESTIONS=3`

### Verification & Utility Commands
```bash
make reset                               # Reset DB via docker compose exec app
python -m pytest tests -q                # Full test suite (uses isolated ebuddy_test DB)
docker exec ebuddy_app python -m pytest tests -q
python scripts/verify_all_75_profiles.py # 16 deterministic checks across all 75 synthetic profiles
python scripts/run_conformance.py        # Persona conformance suite
python scripts/check_data.py             # Data integrity & open issues report
python scripts/check_fk_orphans.py       # Foreign-key orphan check
python scripts/check_placeholders.py     # Placeholder check
bash scripts/ci.sh                       # Full CI pipeline (boundaries, tests, data, secrets, network scans)
make tracks                              # Rebuild SDE/DA/AIML CSVs from Excel workbooks
make profiles                            # Deterministically regenerate the 75 student profiles
```

---

## 3. Repository Layout & Layer Boundaries

```text
app/
  main.py                  FastAPI app setup, routers, lifespan (reprocess worker), static mounts (/app, /static)
  config.py                Pydantic Settings + SDE adaptive routing constants
  core/clock.py            Asia/Kolkata clock + institute calendar week resolver
  api/                     FastAPI routers (buddy, video_tests, student, ui_routes, mba, simulator, admin, health, security, deps, limits, validation)
  agents/                  4 agents + multi-turn conversation helper (agent_1_planner .. agent_4_query, conversation.py)
  contracts/               Pydantic v2 contracts (VERSION 1.4.0)
  db/                      session.py, persistence.py (best-effort mirror), video_test_persistence.py
  engine/                  Deterministic core (planner, validator, skill_state, gaps, mastery, diagnostic, grader, rules, relevance,
                           budget, calendar_gen, weekly_guidance, readiness_gate, faculty_matcher, key_dates,
                           eligibility, gate_*, mba_*)
  kb/                      Read-only CSV/JSON repositories (repositories, track_repo, video_test_repo, aiml_quiz_repo,
                           mba_items, core_to_core_repo, core_to_mba_repo, core_to_mtech_repo, course_notes,
                           research_projects_repo, textbooks_repo)
  llm/                     client.py (sole litellm importer), fake.py, guardrails.py, prompts/*.txt, tasks/*.py
  personas/                registry.py, policy.py, and 9 persona plugin folders
  recommender/             Elective recommender (api.py, engine.py, credits.py, retrieval.py, explain.py, kb.py)
  services/                plan_service, diagnostic_service, onboarding_service, mastery_service, adapt_service,
                           reprocess_service, roadmap_orchestrator, video_test_service, adaptive_routing_service,
                           chat_service, chat_memory, course_intake_service, embedding_index,
                           core_progress_service, mtech_progress_service, approach_service, paper_reader_service, project_kickoff_service
  templates/, static/      Legacy Jinja2 server-rendered UI
web/                       Zero-CDN ES-module SPA (index.html, quiz.html, src/app.js, src/quiz.js, src/buddy.js,
                           src/tracker.js, src/workspace.js, src/api/client.js, src/landing/mascot.js,
                           src/screens/*.js, src/design/*.css, vendor/three/)
data/
  raw/                     Source EE/MME curricula, playlists, research projects, library publications, UPSC/startup tables
  seed/                    Seeds loaded by scripts/seed_loader.py (kb/, student/, personas/, core_to_core/, mba/,
                           core_to_mba/, core_to_mtech/, video_tests/, survey/, embeddings/)
sde/, da/, aiml/           Track workbooks (data/), build scripts (scripts/), generated CSVs (output/{curriculum,events,quiz}/)
docker/                    Dockerfile, entrypoint.sh, wait_for_db.py, init.sql
migrations/                Reversible SQL migrations (001_video_mcq_tests .. 004_adaptive_routing)
scripts/                   Seed loader, profile/seed generators, MCQ curation pipelines, verifiers, submission packager
tests/                     Unit, integration, conformance, API, and upgrade tests
docs/                      Master submission, changelogs, contracts JSON, ADRs, scorecards, data quality reports
```

### Enforced Import Boundaries (`tests/unit/test_import_boundaries.py`)
- `litellm` is imported **only** in `app/llm/client.py`.
- `app/engine/` and `app/kb/` **never** import `app/llm/` or `app/api/`.
- `app/contracts/` contains pure data schemas only.

---

## 4. Four-Agent Architecture, LLM Gateway & Guardrails

### Four Agents (`app/agents/` & `app/services/roadmap_orchestrator.py`)
| Agent | File | Responsibility | Mutation Power |
|---|---|---|---|
| **Agent 1 (Roadmap Planner)** | `agent_1_planner.py` | Wraps `Planner` + `PlanValidator`; builds multi-semester plans & weekly roadmaps; commits approved proposals | **Sole writer** of `Plan` versions (via `plan_service`) |
| **Agent 2 (Learning Resources)** | `agent_2_learning.py` | Selects primary/backup KB resources (NPTEL/SWAYAM/MIT OCW); proposes resource swaps | Emits `ChangeProposal` only |
| **Agent 3 (Assessment & Mastery)** | `agent_3_assessment.py` | Grades submissions, appends `EvidenceItem`, recalculates `SkillState`; proposes remediation when score `< 75%` | Emits `ChangeProposal` (`remediation_insertion`) only |
| **Agent 4 (Query & Adaptation)** | `agent_4_query.py` | Screens chat with guardrails, handles multi-turn memory (`ops.memory_summary`), answers plan/KB questions, detects goal pivots / workload reductions / credit overloads | Emits `ChangeProposal` (`goal_pivot`, `workload_reduction`, etc.) only |

### LLM Gateway & Token Budgets (`app/llm/client.py`)
`TASK_BUDGETS` caps context (`CHARS_PER_TOKEN = 4` truncation) and `max_tokens` at temperature `0`:
- `intent_router`: `400` ctx / `40` out
- `explainer`: `1200` ctx / `300` out
- `answerer`: `1500` ctx / `350` out
- `grader`: `900` ctx / `200` out
- `clarifier`: `500` ctx / `120` out
- `question_gen`: `500` ctx / `350` out
- `mcq_verify`: `4500` ctx / `1800` out (offline curation scripts only)
- `mcq_batch_gen`: `2500` ctx / `4500` out (offline curation scripts only; requires Claude Haiku via `validate_haiku_model`)
- `general`: `1000` ctx / `300` out

Failures, timeouts (`12s`), or rate limits retry up to `2` times, trip a circuit breaker (`3` failures -> `60s` open), and fall back to deterministic responses with `fallback_used=True`.

### Deterministic Guardrails (`app/llm/guardrails.py`)
1. `screen_message(text)`: Regex pre-LLM filter rejecting messages > 4,000 chars (`too_long`), prompt injection (`prompt_injection`), cheating/assignment requests (`academic_integrity`), and non-academic off-topic queries (`off_topic`) before any LLM call.
2. `wrap_untrusted(text)`: Wraps user/retrieved text in `<<<...>>>` data delimiters.
3. `sanitize_output(text, valid_course_ids)`: Regex strips any `[A-Z]{2}\d[A-Z]\d{3}` course code not present in the live KB catalogue.

---

## 5. Database Schema, Persistence & Re-Processing

### PostgreSQL Schemas (`docker/init.sql` + `migrations/001..004`)
1. **`kb`**: `source`, `department`, `programme`, `course` (with `course_id`, `course_code`, `display_code`, `code_conflict`), `course_alias`, `course_note`, `course_prerequisite`, `course_offering`, `programme_requirement`, `slot_option`, `minor`, `minor_course`, `academic_rule`, `skill`, `skill_prerequisite`, `course_skill`, `module`, `module_skill`, `resource`, `resource_skill`, `resource_course`, `exercise`, `goal`, `goal_skill_requirement`, `goal_milestone`, `mastery_criteria`, `research_area`, `faculty`, `research_project`, `project_faculty`, `project_keyword`, `publication`, `consultancy_engagement`, `track_*` tables, `key_date`, Core-to-Core/M.Tech/MBA tables, and migration tables (`kb.concept`, `kb.mcq_question`, `kb.mcq_option`, `kb.mcq_question_concept`, `kb.video_concept_map`, `kb.video_test`).
2. **`student`**: `student`, `completed_course`, `goal`, `interest`, `skill_evidence`, `constraint`, `preference`, plus migration tables (`student.video_test_attempt`, `student.video_test_attempt_answer`, `student.student_tier`, `student.student_offer`, `student.student_revision`), and M.Tech state tables (`mock_result`, `error_log`, `application`, `interview_session`, `gate_result`).
3. **`plan`**: `plan` (versioned JSON snapshots, deterministic ID `PLAN_<student_id>_<sha256[:8]>`), `plan_item`, `plan_diff`, `change_proposal`.
4. **`ops`**: `seed_state` (`completed`), `reprocess_queue`, `llm_call_log`, `memory_summary`.

### Persistence & Re-Processing Model
- **Hybrid Memory + DB Mirror:** Core services (`onboarding_service`, `diagnostic_service`, `plan_service`, `video_test_service`, `adaptive_routing_service`) operate in memory for speed and DB-free testability, while `app/db/persistence.py` and `app/db/video_test_persistence.py` mirror reads/writes to PostgreSQL on a best-effort basis. On startup, `plan_service.apply_db_overlay()` loads persisted KB additions/edits from PostgreSQL.
- **Direct DB Edits (Adminer):** PostgreSQL triggers on editable `student.*`, `kb.course`, and `kb.academic_rule` tables insert rows into `ops.reprocess_queue` when modified outside the API (`ebuddy.source != 'api'`). `reprocess_service.py` polls every `REPROCESS_POLL_SECONDS` (2s) and automatically rebuilds affected loaded students' plans.
- **In-Memory-Only State (Resets on Server Restart — `docs/KNOWN_LIMITATIONS.md`):**
  - Active adaptive diagnostic sessions (`diagnostic_service.active_sessions`, `served_keys`)
  - MBA diagnostic sessions (`MBADiagnosticEngine.sessions`), MBA mock store, MBA PI sessions, MBA checklist state
  - Core-to-M.Tech logged mocks (`mtech_progress_service`)
  - Core-to-Core taster/paper submissions & mentor reviews (`core_progress_service`)
  - Faculty, MBA, and M.Tech KB edits made via Admin (in-memory only, not written to PostgreSQL).

---

## 6. Skill State, Mastery, Deterministic Planner & Course Recommender

### Skill State (`app/engine/skill_state.py`)
`SkillState` is computed deterministically from a student's `EvidenceItem` ledger (never stored stale):
- **Reliability Tiers:** `strong` (`1.0`), `medium` (`0.6`), `weak` (`0.2`).
- **Source Weights:** `official_gate` (`1.0`), `full_mock` (`0.9`), `timed_quiz` (`0.9`), `project_rubric` (`0.85`), `mock_interview` (`0.8`), `topic_test` (`0.8`), `course_grade` (`0.7`), `quiz` (`0.7`), `diagnostic` (`0.7`), `exercise` (`0.6`), `self_declaration` (`0.2`).
- **Recency & Attempts:** Assessed items are ordered newest-first with decay `0.7 ** rank_assessed`; repeated attempts scale by `1 / (1 + 0.1 * (attempts - 1))`.
- **Self-Declaration Guard:** If a skill has only `weak` (`self_declaration`) evidence, `estimated_level` is capped at `40.0` and `confidence` at `0.20`.

### Mastery Evaluation (`app/engine/mastery.py`)
Produces **two separate ledgers** (`course_completion` vs `demonstrated_proficiency`):
- `TIMED_SOURCES = ("timed_quiz", "quiz", "diagnostic", "topic_test", "full_mock", "official_gate")`.
- **Single-Answer Averaging Rule (`MIN_SINGLE_ANSWERS = 3`):** Evidence items whose `notes` start with `"Diagnostic item"`, `"Track question"`, or `"Adaptive item"` are single-question answers (0 or 100). `timed_results()` folds them into **one averaged score** only once a skill has `>= 3` single answers — preventing one lucky answer from proving a skill. Full tests (such as SDE `topic_test` video quizzes) do not use those prefixes and count directly as whole timed assessments.
- **Per-Skill Status:**
  - `demonstrated`: `timed_best >= timed_quiz_threshold` (default 70%) **AND** `estimated_level >= required_level`
  - `course_completed_only`: passed a course teaching the skill, but lacks qualifying timed assessment
  - `in_progress`: has non-self-declared evidence below threshold
  - `self_declared_only`: weak self-declarations only
  - `no_evidence`: no evidence rows

### Multi-Semester Planner (`app/engine/planner.py`) & Validator (`app/engine/validator.py`)
`Planner.generate_plan(..., horizon="degree")` plans from `current_semester` through Semester 8:
1. **Transcript Inference & First-Year Track:** Zero-backlog students infer prior mandatory verified courses; Sem-2 transcripts auto-detect Track A vs Track B; MME Sem I–II use `assumed_common_first_year` labelled with warnings (source omits MME Sem I–II).
2. **Remediation & Interest-vs-Evidence Clash:** If `assessed_level < 40.0` or `latest_score < 40.0` (`WEAK_REMEDIATION_LEVEL`), or `detect_interest_evidence_mismatch()` triggers, a `remediation` block (`2.0 h/wk`) is injected in the current semester. If `latest_score >= 85.0` and `assessed_level >= 70.0`, course practice sets are **tested out** (skipped).
3. **Semester Loop (Current -> Sem 8):**
   - **Phase 0 (Backlogs):** Uncompleted prior mandatory courses scheduled first with topological prerequisites.
   - **Phase A (Mandatory Core):** Topologically sorted; deferred to later semesters if `student_cap` would be breached (`BEYOND_HORIZON` proposal if unplaceable by Sem 8).
   - **Phase B (Elective/Lateral/Breadth Slots):** Exactly one course chosen per slot via `CourseRelevanceEngine` (0–3) + skill-gap boost + weak interest boost (`<= 0.2`). Respects `avoid_course` and `not_together` constraints. Unenumerated breadth slots without clearly relevant (`>= 2`) candidates remain **open** rather than guessing.
   - **Phase C (Optional Minor):** `MINOR_CSE` (or `MINOR_DS` for DA/AIML) in Sem `>= 5` if CGPA `>= 8.00` and `0` backlogs. Never silently breaches credit/hours caps (`OPTIONAL_MINOR` proposal).
4. **Track & Persona Pacing (`_plan_track`, `_add_persona_milestones`):** Remaining non-demonstrated career-track phases are scheduled across semesters within `(weekly_cap - academic_credits * 0.5) * 16` hours. If phases exceed Sem 8 capacity, they are marked `beyond_horizon` with an honest hours-per-week advisory. For SDE, `_plan_track()` honors the student's active adaptive tier (`A`/`B`/`C`), completed step tiers, and `active_revision` / `on_hold` state.
5. **Weekly Budget Compression (`_apply_weekly_budget`):** Current-semester self-study is fitted strictly inside `weekly_cap` in priority order: `mandatory academics > remediation (reserving up to 2.0h / 20%) > practice > goal prep`.
6. **Plan Validation (`PlanValidator`):** Enforces hard checks (`course_existence`, `resource_existence`, `prerequisites`, `no_duplicate_mastery`, `student_credit_cap`, `student_weekly_hours`) and emits labelled warnings for unsourced institute baselines (`26.0` regular, `18.0` probation if CGPA `< 6.00`, `30.0` overload if CGPA `>= 8.50`).

### Course Recommender (`app/recommender/`)
- Exposes `POST /recommend` and `GET /api/v2/students/{id}/recommendations?query=...`.
- Deterministic credit headroom (`core_credits + headroom == limit`), prerequisite DAG checks, odd/even semester parity, backlog/avoid exclusions, and `MME_SLOT_SEMESTER_MAP` handling (`MM_LATERAL_1..3`, `MM_ELECTIVE_1..5`), plus disambiguation of `ML4L001–ML4L003` (`_CORE` vs `_ELEC`).
- Hybrid score: `0.70 * skill_match + 0.30 * title_keyword_match`; `< 0.20` goes to `other_eligible` instead of `recommendations`.
- LLM writes rationale only from the validated shortlist; regex guard rejects hallucinated course codes and falls back to template.

---

## 7. How Quizzes & Assessments Work Across All Career Paths

EBuddy does **not** use a single monolithic quiz engine. Instead, it has **7 distinct assessment/quiz mechanisms** tailored to different pathways and learning stages.

### Master Comparison Matrix

| # | System | Career Paths / Personas | UI Entry | Backend API | Question Bank & Counts | Selection & Grading | Evidence & Plan Impact |
|---|---|---|---|---|---|---|---|
| **1** | **Global Adaptive Diagnostic** ("Check my level") | All goals (with per-goal skill coverage; branch fallback if 0 coverage) | `#diagnostic` (`diagnostic.js`) | `/api/diagnostic/start`, `/{id}/next`, `/{id}/answer` (`ui_routes.py`) | **134 items across 16 skills**: 60 KB (`exercise.csv`: 40 EE, 10 CS, 10 MM) + 42 MBA CAT (`mba_items.py`) + 32 DA MCQs (`TrackRepo`) | Coverage-first + difficulty staircase (`±15`), 5–8 items, early stop if all skills covered & spread ≤ 4.0; deterministic `Grader`; `served_keys` anti-replay | Appends `diagnostic` (`strong`, `"Adaptive item ..."`); 3+ singles average as 1 test; `<75%` triggers Agent 3 remediation proposal; replans on completion |
| **2** | **SDE Video MCQ Tests + Adaptive Tier Routing** | SDE (`GOAL_TRACK_SDE`, `GOAL_CROSS_SDE_DATA`) | `#learn` (Video Quizzes tab) & `#video-test` (`video_test.js`) | `/api/v2/students/{id}/videos/...`, `/video-test-attempts/...`, `/adaptive-state`, `/offers/...`, `/revision/complete` (`video_tests.py`) | **517 MCQs**, **35 concepts**, **35 step tests** (34 published, Step 35 unpublished), **105 playlists** (35 steps × Tiers A/B/C) | Balanced draw (10 from ~15 pool) by subtopic, conceptual/applied split, language tag, 40/40/20 E/M/H; autosaved; server-graded; explanation letter remapping | Appends `topic_test` (`strong`) per `kb_skill_id` (counts directly as full test); replans immediately; drives **SWITCH / RETURN / RELEARN** tier offers |
| **3** | **AI/ML Resource Quizzes** | AI / ML (`GOAL_TRACK_AIML`) | `#learn` resource card -> `/app/quiz.html?resource=<id>` (`quiz.js`) | `GET /api/v2/quizzes`, `GET /api/v2/quizzes/{rid}`, `POST /api/v2/quizzes/{rid}/grade` (`buddy.py`) | **487 MCQs across 55 AI/ML resources** (`aiml/data/01_quiz_questions.csv`) | All questions shown at once; client-shuffled options; graded server-side by exact option text; bands: `>=80%` Mastered, `60–79%` Revise, `<60%` Retry | **Read-only / stateless** — saves nothing to DB, evidence ledger, or plans |
| **4** | **Data Analyst Question Bank** | Data Analyst (`GOAL_TRACK_DA`) | `#diagnostic` (MCQs) & API (`track.practice_questions`) | `GET /api/v2/students/{id}/learn`, `POST /api/v2/students/{id}/practice` (`buddy.py`) | **47 items** (`da/output/quiz/01_question_bank.csv`: 32 MCQ, 10 numeric, 5 SQL across 20 DA skills) | 32 MCQs feed `#diagnostic`; `learn` exposes 5 phase MCQs; `/practice` grades single MCQ by exact option text | `/practice` appends `quiz` (`strong`, `"Track question ..."`) and replans immediately |
| **5** | **Core-to-Core Paper Self-Check, Tasters & Gate** | Core Research & Core Industry (`ee_power_core`, `mme_materials_core`) | `#core` (`core.js`) | `POST /api/student/{id}/paper/{pid}/quiz`, `.../summary`, `.../taster-tasks/submit`, `PATCH /api/admin/students/{id}/core-submissions/{sub_id}` | 3-question generic paper self-check; 8 taster tasks (`core_to_core/taster_tasks.csv`) | Paper quiz graded against key; taster tasks & paper summaries require **human mentor review** (score 0–100 + reviewer name) | Paper quiz **never** counts toward gate (`counts_towards_gate: False`). Gate needs `>=75` tested skills + 2 tasters `>=60` + 1 summary `>=60` |
| **6** | **Core-to-MBA Aptitude Check, Mocks & PI/WAT** | MBA (`GOAL_MBA_CAT`) | `#mba` (`mba.js`, Prepare & Interview tabs) | `POST /api/mba/diagnostic/start\|answer`, `GET .../report/{sid}`, `/api/mba/mocks/*`, `/interview/*`, `/wat/evaluate` (`mba.py`) | **42 team-written CAT items** (`mba_practice_items.csv`: 26 QA numeric, 8 VARC mcq, 4 DILR numeric, 4 DILR mcq; all `draft_for_review`) | 9–15 items (min 3/section QA/DILR/VARC), Bayesian-IRT `theta` update, strict `Grader` (TITA tolerance 0), answers hidden mid-test; no percentile claimed | In-memory MBA session only; outputs indicative 0–100 level + `verbal_gap` flag (`QA-VARC>=15` or `VARC<60`) driving 45% VARC allocation; `>=2` mocks give shortlist |
| **7** | **Core-to-M.Tech GATE Diagnostic, Mocks & Interview** | Higher Studies / M.Tech (`core_higher_studies`) | `#mtech` (`mtech.js` — mocks, shortlist, interview, post-result) | `/api/student/{id}/mtech`, `.../mtech/mocks`, `.../mtech/interview/evaluate`, `.../mtech/post-result` (`student.py`) | **168 SAMPLE items** (`core_to_mtech/practice_questions.csv`: ALL/EE/MT across MCQ/MSQ/NAT) + 5 PYQs | `GATEAdaptiveDiagnostic` (`gate_diagnostic.py`): skips topics with mapped course grade `>=8.5`, max 15 items, stops/topic at 3 items or 2 consecutive correct | **Note:** `GATEAdaptiveDiagnostic` is an engine module only (not yet wired to an HTTP route; `_mtech_bundle` uses `topic_masteries={}`). Mocks (`>=2`) & keyword interview rubric (4×25) are live in `#mtech` |

*(In addition, `app/api/student.py` retains legacy fixed-form `GET/POST /api/student/{id}/diagnostic` [5 branch items with `served_keys` anti-replay] and `POST /api/student/{id}/micro-task/submit` [ungraded free-text recorded as weak `self_declaration`, 0 points].)*

---

### Deep-Dive Details on Key Quiz Engines

#### A. Global Adaptive Diagnostic (`app/engine/diagnostic.py`, `diagnostic_service.py`, `grader.py`)
1. **Item Bank Composition (`_load_default_item_bank`):**
   - `data/seed/kb/exercise.csv`: 60 items covering 9 skills (`SKILL_CIRCUIT_ANALYSIS`: 10, `SKILL_ELECTRIC_MACHINES`: 10, `SKILL_DATA_STRUCTURES_ALGO`: 10, `SKILL_POWER_ELECTRONICS`: 6, `SKILL_SIGNALS_SYSTEMS`: 6, `SKILL_PHYSICAL_METALLURGY`: 6, `SKILL_POWER_SYSTEMS`: 4, `SKILL_DSP`: 4, `SKILL_THERMODYNAMICS_MAT`: 4).
   - `app/kb/mba_items.py`: 42 CAT items (`MBA_<id>`) mapped to `SKILL_QUANT_APTITUDE` (26), `SKILL_DILR` (8), `SKILL_VERBAL_ABILITY` (8). Option letters are deterministically rotated if any letter exceeds 40% share.
   - `app/kb/track_repo.py`: 32 DA MCQs mapped via `DA_CATEGORY_SKILL` to `SKILL_DATA_ANALYTICS`, `SKILL_DATABASES_SQL`, `SKILL_PROGRAMMING_DS`, `SKILL_PROBABILITY_STATS`.
2. **Prior Starting Difficulty (`prior_from_evidence`):**
   - Weighted average of existing `SkillState.estimated_level` on candidate skills where weights are `{"strong": 1.0, "mixed": 1.0, "medium": 0.6, "weak": 0.0} * confidence`.
   - Self-declared evidence has weight `0` (cannot inflate start difficulty). Clamped to `[20.0, 85.0]`, neutral start `50.0` if no assessed evidence.
3. **Item Selection & No Shuffling:**
   - Coverage-first: chooses the open candidate skill with the fewest answered items (`min(asked_per_skill, skill_id)`), then picks the unasked item closest to `target_diff` (`last_diff + 15.0` if correct capped at `95.0`, else `last_diff - 15.0` floored at `15.0`), breaking ties by `sha256(exercise_id)`.
   - **No serve-time option shuffling** in `AdaptiveDiagnostic`: answer-letter balance is fixed in seed data (`scripts/rebalance_option_order.py`, `app/kb/mba_items.py`).
4. **Ability & Stop Rule:**
   - Running ability `theta` starts at `50.0`, adjusts by `± 25.0 / (1.0 + 0.25 * k)` bounded to `[10.0, 95.0]`.
   - Min `5` items, max `8` items. Early stop between 5 and 8 requires **both**: (a) every candidate skill that has bank items has been asked at least once, AND (b) `max(last_3_thetas) - min(last_3_thetas) <= 4.0` (confidence `>= 0.85`).
5. **Strict Grading & Anti-Replay (`Grader` + `DiagnosticService.served_keys`):**
   - Every served item is registered in `served_keys[(student_id, exercise_id)]`. Answer keys are never sent to the client.
   - Blank answers raise `EmptyAnswerError` (`422`) **before** consuming the served item. Replaying or answering an unserved item returns `409`.
   - MCQ accepts option letter (`A`/`a`/`A:`/`A)`) or exact normalized option text. Numeric uses per-item `tolerance` (e.g., `0` for CAT TITA) or default `max(0.20, 0.01 * |correct|)`.
6. **Per-Goal Coverage Behavior (`_candidate_skills` in `ui_routes.py`):**
   - **100% covered:** `GOAL_TRACK_DA` (4/4), `GOAL_MBA_CAT` (3/3).
   - **Partially covered:** `GOAL_CROSS_SDE_DATA` (4/6), `GOAL_TRACK_SDE` (3/5), `GOAL_EE_CORE_POWER` (3/5), `GOAL_EE_RES_HIGHER_STUDIES` (2/4), `GOAL_MM_RES_HIGHER_STUDIES` (2/4), `GOAL_TRACK_AIML` (2/5), `GOAL_MM_PROCESS_ENGINEER` (1/4), `GOAL_MM_ADVANCED_MATERIALS` (1/4), `GOAL_MM_ENERGY_MATERIALS` (1/3), `GOAL_UPSC_COMPETITIVE` (1/3), `GOAL_TECH_STARTUP` (1/3). Uncovered skills are surfaced in `uncovered_skills` on screen.
   - **0% covered (Branch Fallback):** `GOAL_EE_CORE_VLSI` (0/4), `GOAL_MM_BIOMATERIALS` (0/3), `GOAL_UPSC_CSE` (0/12), `GOAL_STARTUP_FOUNDER` (0/11). Because zero goal skills have bank items, `ui_routes.py` falls back to testing the student's B.Tech branch foundation skills (`EE`: Circuit Analysis, Power Electronics, Electric Machines; `MM`: Physical Metallurgy, Thermodynamics).

#### B. SDE Video-Wise MCQ Tests & Adaptive Tier Routing (`video_test_service.py` + `adaptive_routing_service.py`)
1. **Content & Pool Structure (`data/seed/video_tests/`):**
   - 35 SDE roadmap steps (`SDE-R01`..`SDE-R35`), each with 3 tiered video playlists (`A` = Standard intro, `B` = Conceptual/alternative, `C` = Practice-oriented) = **105 playlists**.
   - **517 verified 4-option MCQs** (99 OpenDSA MIT, 218 coding-mcq-reasoning MIT, 5 Python_MCQ_Quiz MIT, 195 EBuddy Concept Bank CC BY 4.0) across **35 canonical concepts** mapped to KB skills.
   - **35 step tests** (`video_tests.json`): **34 published** (`draw_count=10` drawn from ~15-question step pool), **1 unpublished** (`STEST_SDE_35` — Mock interviews & behavioural prep has no MCQ quiz).
2. **Attempt Lifecycle:**
   - **Draw (`_draw_balanced_from_pool`):** Uses deterministic `random.Random(seed)` to filter playlist language (`SDE-R01A` -> Python/agnostic, `R01B` -> agnostic/Python/C, `R01C` -> Java/C++/agnostic), reserve up to 4 conceptual + 4 applied questions, cover every sub-topic in the step, and balance ~40% easy / ~40% medium / ~20% hard. Shuffles option order per `seed:question_id`.
   - **Autosave & Submit:** `PUT .../answer` saves option + `marked_for_review`. `POST .../submit` (rate-limited 30/min per student, idempotent replay) computes overall score, `conceptual_pct`, `applied_pct` (requiring `>= MIN_TYPE_QUESTIONS = 3`), concept breakdown, and sub-topic breakdown (`< 70%` = weak subtopic).
   - **Explanation Remapping (`remap_explanation_letters`):** Dynamically remaps option letter references (`A`–`D`) in question explanations to match the attempt's shuffled display order, or strips letter references if inconsistent.
   - **Evidence & Re-Planning:** Feeds `topic_test` (`strong`) evidence per `kb_skill_id` (note starts with `"Video test ..."` so it bypasses single-answer averaging) and calls `plan_service.create_or_update_plan(trigger="evidence:topic_test")`.
3. **Adaptive Tier Routing (`AdaptiveRoutingService`):**
   - Evaluates SDE submitted attempts (ignoring `EXCLUDED_STEPS = {27, 35}` and attempts before `streak_reset_at`).
   - Strict offer priority: **`SWITCH` (3) > `RETURN` (2) > `RELEARN` (1)** (higher priority expires lower pending offers; no duplicate pending same-kind offers).
   - **`SWITCH`:** Last `2` (`STREAK_LEN`) qualifying tests `< 50%` (`SWITCH_BELOW`). Targets **Tier B** if conceptual scores are lower/weakest, or **Tier C** if applied scores are lower/weakest.
   - **`RETURN`:** Currently on Tier B or C, and last `2` consecutive qualifying tests `>= 60%` (`RETURN_AT_OR_ABOVE`). Offers return to **Tier A**.
   - **`RELEARN`:** Single attempt `< 30%` (`RELEARN_BELOW`). Accepting marks that Step as `Revision` (listing weak subtopics) and places all subsequent SDE steps **`On hold`** in both `#plan` and `#learn` until the student retakes that step's test or clicks "Done revising" / "Move ahead" (`POST .../revision/complete`).
   - Accepting or declining an offer resets the streak (`streak_reset_at`) and rebuilds the roadmap.

#### C. AI/ML Resource Quizzes (`app/kb/aiml_quiz_repo.py` + `web/src/quiz.js`)
- Reads `aiml/data/01_quiz_questions.csv` (**487 questions** across **55 resources**), `02_topics_resources.csv`, `05_quiz_checkpoints.csv`, `06_quiz_rules.csv`.
- Rewrites any source institute/city strings to `"the Institute"` at load time.
- Opened via `./quiz.html?resource=<resource_id>` from AI/ML resource cards on `#learn`.
- Shuffles options client-side; grades server-side by exact option text (rule G02).
- Threshold bands: `>= 80%` (`mastered`), `60–79%` (`revise`), `< 60%` (`retry`), with per-question explanations.
- **Important:** Completely stateless/read-only — does **not** write to `skill_evidence`, PostgreSQL, or plans.

#### D. Data Analyst (DA) Quiz Bank (`app/kb/track_repo.py` + `app/api/buddy.py`)
- `da/output/quiz/01_question_bank.csv` contains **47 items** (32 MCQ, 10 numeric, 5 SQL) across 20 DA skills, plus 17 adaptive checkpoint specs (`05_quiz_checkpoints.csv`) and 29 quiz rules (`06_quiz_rules.csv`).
- The **32 MCQs** are automatically loaded into `AdaptiveDiagnostic` (`#diagnostic`), giving `GOAL_TRACK_DA` 100% skill coverage in the adaptive diagnostic.
- `GET /api/v2/students/{id}/learn` also exposes up to 5 phase-relevant MCQs in `track.practice_questions`, and `POST /api/v2/students/{id}/practice` grades a single DA question by option text, inserts `quiz` (`strong`, `"Track question ..."`) evidence, and replans. *(Note: in the current `web/src/screens/learn.js`, `trackSection` tabs render Resources / Video Quizzes / Checkpoints & projects / Practice problems / Events rather than `track.practice_questions`, though the `button[data-q]` handler and API endpoint remain active.)*

#### E. Core-to-Core Assessments (`app/api/student.py`, `readiness_gate.py`, `core_progress_service.py`)
- **Paper Comprehension Self-Check (`POST /api/student/{id}/paper/{paper_id}/quiz`):** 3 generic team-written questions per paper, graded against each question's key, logged in `core_progress_service` with `counts_towards_gate: False`.
- **Taster Tasks & Paper Summaries:** Free-text submissions (`POST .../taster-tasks/submit`, `POST .../paper/{paper_id}/summary`) held in `core_progress_service` as `awaiting_review` until a named mentor (2–120 chars) scores them `0–100` via `#core` or `#admin` (`PATCH /api/admin/students/{id}/core-submissions/{sub_id}`).
- **Readiness Gate (`ReadinessGateEngine`):** Passes only when (1) all area foundation skills have assessed level `>= 75`, (2) `>= 2` mentor-reviewed taster tasks for that area scored `>= 60`, and (3) `>= 1` mentor-reviewed paper summary scored `>= 60`.

#### F. Core-to-MBA & Core-to-M.Tech Assessments
- **MBA (`app/engine/mba_diagnostic.py`, `app/api/mba.py`):** 9–15 item adaptive test over the 42 unreviewed team-written CAT items (min 3 each in QA, DILR, VARC; Bayesian-IRT `theta` update; strict `Grader` with TITA tolerance 0). Reveals no keys mid-test; outputs indicative 0–100 score and `verbal_gap` flag (`QA - VARC >= 15` or `VARC < 60`), which shifts 45% of MBA prep hours to VARC. Calibration of percentiles & Reach/Target/Safe shortlists requires `>= 2` full mocks.
- **M.Tech (`app/engine/gate_diagnostic.py`, `gate_readiness_shortlist.py`, `gate_interview_and_replan.py`):** `GATEAdaptiveDiagnostic` covers 168 `SAMPLE-` items (MCQ/MSQ/NAT, skipping topics with mapped course grade `>= 8.5` + `coverage == 'full'`, max 15 items, stops/topic at 3 items or 2 consecutive correct). Currently tested at the engine level without a student-facing diagnostic API route; the `#mtech` UI wires mock logging (`>= 2` mocks for score band, `>= 3` for readiness), deterministic keyword-based MS(R)/PhD interview rubric scoring (4 criteria × 25 pts), and post-result re-planning.

---

## 8. Personas, Career Tracks & Knowledge Base Data

### Nine Persona Packages (`app/personas/`)
| Persona ID | Primary Goal (+ Additional Goals) | Diagnostic Blueprint (`diagnostic.yaml`) | Mastery Criteria (`mastery.yaml`) | Special Policy (`policy.py`) |
|---|---|---|---|---|
| `ee_power_core` | `GOAL_EE_CORE_POWER` (+ `GOAL_EE_CORE_VLSI`) | Circuit Analysis, Electric Machines, Power Electronics | Standard timed + project thresholds | Core EE advisories |
| `mme_materials_core` | `GOAL_MM_ADVANCED_MATERIALS` (+ `PROCESS_ENGINEER`, `BIOMATERIALS`, `ENERGY_MATERIALS`) | Physical Metallurgy, Thermodynamics, Mechanical Behavior, Materials Processing | Standard timed + project thresholds | Core MME advisories |
| `sde_career` | `GOAL_TRACK_SDE` (+ `GOAL_CROSS_SDE_DATA`) | DSA, Programming DS | `min_skill_level: 75`, 2 timed, 1 project | Track pacing & adaptive routing |
| `da_career` | `GOAL_TRACK_DA` | Data Analytics, Databases/SQL, Prob & Stats | `min_skill_level: 75`, 2 timed, 1 project | Track pacing |
| `aiml_career` | `GOAL_TRACK_AIML` | Prob & Stats, Programming DS, AI/ML | `min_skill_level: 75`, 2 timed, 1 project | Track pacing |
| `core_higher_studies` | `GOAL_EE_RES_HIGHER_STUDIES` (+ `GOAL_MM_RES_HIGHER_STUDIES`) | Circuit Analysis, Signals & Systems, Physical Metallurgy, Thermodynamics | Research/GATE thresholds | GATE eligibility & CGPA protection |
| `core_to_mba` | `GOAL_MBA_CAT` | Quant Aptitude, Verbal Ability, DILR | CAT readiness thresholds | Exam-week throttle + verbal gap |
| `btech_upsc` | `GOAL_UPSC_CSE` (+ `GOAL_UPSC_COMPETITIVE`) | UPSC GS2 Polity, CSAT, GS3 Economy *(no KB items yet)* | Long-horizon milestones | `policy_rules.yaml`: exam-week protection, no overlap warning |
| `student_startup` | `GOAL_STARTUP_FOUNDER` (+ `GOAL_TECH_STARTUP`) | Customer Discovery, Unit Economics, IP/Legal *(no KB items yet)* | Startup milestones | `policy_rules.yaml`: incubation & equity/academic balance advisories |

### Three First-Class Career Tracks (`app/kb/track_repo.py`)
- **SDE (`sde/`):** 8 phases (`12 h/step` design default), 105 tiered resources (35 steps × A/B/C), 41 events, 1,193 deduplicated LeetCode links (`02_problems_unique.csv`) + 517 Video MCQs (`data/seed/video_tests/`).
- **Data Analyst (`da/`):** 5 phases (source hours), 23 unique resources across 44 modules, 35 events, 47 quiz items + 3 portfolio projects.
- **AI/ML (`aiml/`):** 6 phases (`1,624` source hours), 55 resources, 62 events, plus 487 resource quiz questions (`aiml/data/01_quiz_questions.csv`).

### Key Dataset Counts & Synthetic Profiles
- **KB:** `136` courses, `66` skills, `17` goals, `319` course resources, `2,312` relevance tags, `120` Core-to-Core papers (41 open access, 79 abstract-only), `44` Core-to-Core faculty (27 EE, 17 MM).
- **Students:** `75` synthetic profiles (`41` EE, `34` MME, Years 1–4) with `1,096` evidence rows and tagged edge cases: active backlog (8), minor cutoff (7), 8.50 overload cutoff (4), interest-vs-evidence clash (8), mid-degree goal switch (9), tight weekly hours (8), tight credit cap (6).

---

## 9. Frontend SPA Architecture (`web/`)

Zero-build, zero-CDN ES modules loaded from `web/index.html` (main SPA) and `web/quiz.html` (AI/ML quiz runner).
- **`web/src/app.js`:** Hash router, `Ctrl+K` profile quick-switcher, light/dark theme toggle, career-colored glow (`FAMILY_LOOK`), cross-screen `"Mark as done"` localStorage sync (`tracker.js`), and `tidyText()` scrubber (converts internal IDs like `SKILL_*`, `RULE_*`, `ML4L001_CORE` into plain labels on all non-Admin screens).
- **`web/src/landing/mascot.js`:** Interactive 3D Three.js (`web/vendor/three/`) eBuddy mascot on `#welcome`.
- **`web/src/buddy.js`:** In-app SVG eBuddy (`idle`, `wave`, `think`, `cheer`) + career-colored confetti celebrations.

### Hash Routes
| Route | Screen File | Purpose |
|---|---|---|
| `#welcome` | `landing.js` | 3D mascot, 8 career paths, entry point |
| `#start` | `signup.js` | New student onboarding (branch, semester, CGPA, backlogs, earlier courses, goal, learning style) |
| `#onboard` | `onboarding.js` | 75-profile browser with filters + goal switcher |
| `#home` | `home.js` | Next-step summary, semester & done counts, quick actions |
| `#diagnostic` | `diagnostic.js` | Adaptive diagnostic ("Check my level") with before/after skill bars |
| `#plan` | `plan.js` | Multi-semester plan, catch-ups, track phases, hours slider (`2–60 h/wk`), "What if?" quiz compare & presets, version history |
| `#electives` | `electives.js` | Course recommender UI (`recommendations`, `other_eligible`, `future_options`, `rejected`) |
| `#learn` | `learn.js` | Current semester courses, textbooks & Institute books, AI/ML quiz links, SDE Video Quizzes tab, checkpoints, problems, events |
| `#video-test` | `video_test.js` | SDE Video MCQ catalog, overview, timed quiz runner with question palette & autosave, and post-submission review |
| `#progress` | `progress.js` | Two-ledger view (`course_completion` vs `demonstrated_proficiency`), "Add a result" form, full evidence log |
| `#chat` | `chat.js` | Guardrailed chat with Agent 4 + pending `ChangeProposal` approve/decline UI |
| `#pathways` (`#pw-*`) | `pathways.js` | Hub for all 6 career pathways & one-click goal switching |
| `#core` | `core.js` | Core to Core (Research gate, faculty matches + projects, taster tasks, guided paper reader + self-check, mentor reviews, Industry & Weekly Focus) |
| `#mba` | `mba.js` | Core to MBA (5 tabs: Where you stand, Exams, Colleges, Prepare [aptitude check + 16-wk plan + mocks], Interview [story + PI + WAT]) |
| `#mtech` | `mtech.js` | Core to M.Tech (8 tabs: This week, Eligibility, Study plan, Mocks, Programmes, Key dates, Interview practice, After result) |
| `#reviewers` | `home.js` | Judge walkthrough, methodology, and data caveats |
| `#admin` | `admin.js` | Tabbed admin console (Overview, Students, Core reviews, Courses + tag preview, Rules, Faculty & papers, Career data, System log & reset) |

---

## 10. Backend API Reference (By Router)

- **System & Auth (`health.py`, `security.py`, `ui_routes.py`):**
  - `GET /health`, `GET /api/health`, `GET /api/auth/admin-status`, `GET /api/key-dates`
- **Web App v2 (`app/api/buddy.py`, prefix `/api/v2`):**
  - `GET /students`, `GET /goals`, `GET /tracks`, `GET /skills`, `GET /resources/names`, `GET /search`
  - `GET /programmes/{prog}/earlier-courses`, `GET /students/{id}/available`, `POST /students`, `POST /students/{id}/select`
  - `GET /students/{id}/overview`, `GET /students/{id}/plan`, `POST /students/{id}/replan`
  - `POST /students/{id}/preview/weekly-hours`, `POST /students/{id}/weekly-hours`, `POST /students/{id}/options/{course_id}/accept`
  - `GET /students/{id}/learn`, `POST /students/{id}/practice`, `GET /students/{id}/books`, `GET /students/{id}/recommendations`
  - `GET /students/{id}/progress`, `POST /students/{id}/evidence`
  - `GET /quizzes`, `GET /quizzes/{resource_id}`, `POST /quizzes/{resource_id}/grade` (AI/ML resource quizzes)
- **Video MCQ Tests & SDE Adaptive Routing (`app/api/video_tests.py`, prefix `/api/v2`):**
  - `GET /students/{id}/videos/tests`, `GET /students/{id}/videos/{vid}/test`, `GET/POST /students/{id}/videos/{vid}/attempts`
  - `PUT /students/{id}/video-test-attempts/{aid}/answer`, `POST .../submit`, `GET .../review`
  - `GET /students/{id}/adaptive-state`, `GET /students/{id}/offers`, `POST .../offers/{oid}/accept\|decline`, `POST /students/{id}/revision/complete`
- **Adaptive Diagnostic & Legacy UI (`app/api/ui_routes.py`, prefix `/api`):**
  - `POST /diagnostic/start`, `GET /diagnostic/{id}/next`, `POST /diagnostic/{id}/answer`
  - `POST /chat`, `GET /proposals/{id}`, `POST /proposals/{id}/{pid}/decide`, `GET /students`, `GET /goals`, `POST /roadmap/generate`, `GET /roadmap/{id}`
- **Student / Core-to-Core / M.Tech (`app/api/student.py`, prefix `/api/student`):**
  - `POST /onboard`, `GET/POST /{id}/diagnostic`, `GET /{id}/diagnostic/next`, `POST /{id}/diagnostic/answer`, `POST /{id}/micro-task/submit`
  - `GET/POST /{id}/plan`, `GET /{id}/mismatch`, `GET /{id}/learn`, `GET /{id}/learn/today`, `GET /{id}/roadmap/weekly`, `GET /{id}/roadmap/versions`, `GET /{id}/proposals`, `POST /{id}/proposals/{pid}/decide`, `GET /{id}/mastery`, `POST /{id}/chat`
  - Core-to-Core: `GET /{id}/budget`, `GET /{id}/weekly-focus`, `POST /{id}/reflection`, `GET /{id}/research-areas`, `GET /{id}/readiness-gate`, `GET /{id}/taster-tasks`, `POST /{id}/taster-tasks/submit`, `GET /{id}/core-progress`, `GET /{id}/faculty-matches`, `GET /{id}/faculty-projects`, `POST/PATCH /{id}/approach`, `GET /{id}/papers`, `GET /{id}/paper/{pid}`, `POST /{id}/paper/{pid}/quiz\|summary`, `POST /{id}/project/kickoff\|log`, `GET /{id}/industry-roadmap`
  - Core-to-M.Tech: `GET /{id}/mtech`, `POST /{id}/mtech/mocks`, `POST /{id}/mtech/post-result`, `POST /{id}/mtech/interview/evaluate`
- **Core to MBA (`app/api/mba.py`, prefix `/api/mba`):**
  - `GET /journey`, `GET /exams`, `POST /colleges`, `POST /decision`, `GET /career-map`
  - `POST /diagnostic/start`, `POST /diagnostic/answer`, `GET /diagnostic/report/{session_id}`
  - `POST /profile-audit`, `POST /plan`, `POST /story/evaluate`, `POST /mocks/record`, `GET /mocks/band/{id}`, `GET /shortlist/{id}`
  - `GET /conflicts`, `GET /checklist/{id}`, `POST /checklist/{id}/update`, `GET /deadlines`, `GET /interview/topics`, `POST /interview/start\|answer`, `POST /wat/evaluate`, `POST /replan/result\|switch-back`
- **Simulator (`app/api/simulator.py`, prefix `/api/sim`):**
  - `GET /presets`, `POST /{id}/preset/{strong_quiz|weak_quiz|course_rejection|goal_switch}`, `POST /{id}/compare/quiz`, `POST /{id}/quiz`
  - Scenario hooks for Core (`midsem-stress`, `professor-no-reply`, `goal-pivot`), MBA (`mba/strong-vs-weak-mock`, `verbal-gap`, `mba/placement-clash`, `results-below-target`, `switch-back-to-core`), and M.Tech (`mtech/strong-vs-weak-mock`, `mtech/placement-clash`, `mtech/result-below-target`, `mtech/route-switch-psu`).
- **Recommender (`app/recommender/api.py`):** `POST /recommend`
- **Admin (`app/api/admin.py`, prefix `/api/admin`, token-gated when `ADMIN_TOKEN` is set):**
  - `GET /overview`, `GET /stats`, `GET /personas`, `GET /students`, `GET/PATCH /students/{id}`, `PATCH /students/{id}/evidence`, `POST /students/{id}/reprocess`
  - `GET /courses`, `GET /courses/added`, `GET/PATCH /courses/{cid}`, `POST /courses`, `POST /courses/tag-preview`, `GET /slots`
  - `GET /rules`, `PATCH /rules/{rid}`, `GET/PATCH /faculty`, `GET /papers`, `GET /core-submissions`, `PATCH /students/{id}/core-submissions/{sub_id}`
  - `GET/PATCH /mba/*`, `GET/PATCH /mtech/*`, `POST /mtech/students/{id}/reprocess`, `GET /reprocess-log`, `POST /reset`

---

## 11. Known Data Gaps, Limitations & Conventions for Editing

1. **Duplicate Course Codes (`ML4L001–ML4L003`):** Official MME curriculum uses the same 3 codes for both Sem VII core courses and electives. Stored internally as `ML4L001_CORE` / `ML4L001_ELEC` etc., with `course_notes` displaying a department confirmation warning wherever shown.
2. **MME Semesters I–II Missing:** Source document starts at Sem III. Planner assumes the institute common first year (`assumed_common_first_year`) for Year-1 MME plans only, never for transcript completion inference.
3. **Unverified / Sample Modules:**
   - **Core-to-M.Tech:** All 17 tables carry `SAMPLE-` prefixes and `verified=FALSE`.
   - **Core-to-MBA:** Team-written practice items (`draft_for_review`) and aggregated cut-offs/programmes are marked `verified=FALSE` (`ISSUE_MBA_REVIEWER_ATTRIBUTION`).
   - **Core-to-Core:** 44 faculty rows and 120 papers need human verification (lab names/emails/URLs follow generated patterns; paper-to-skill links are unreviewed placeholders).
   - **Institute Rules:** Credit caps (`26.0` regular, `18.0` probation, `30.0` overload at CGPA `>= 8.50`, minor at CGPA `>= 8.00`) are `unsourced_baseline` — treated as labelled warnings in the validator, not hard blocks.
4. **Empty Survey & Optional Precomputed Embeddings:** `data/raw/higher_studies/survey_responses.csv` has 0 response rows. `data/seed/embeddings/kb_embeddings.jsonl` is optional (built via `scripts/build_embeddings.py`; falls back to keyword overlap without an embedding key).
5. **Conventions When Modifying Code:**
   - Keep all business decisions deterministic; never import `litellm` outside `app/llm/client.py`.
   - Never add external CDN URLs or name the real institute/city in any tracked file.
   - Always run `python -m pytest tests -q` and `python scripts/verify_all_75_profiles.py` (or `bash scripts/ci.sh`) after changes.
