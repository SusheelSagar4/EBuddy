# Adobe Personalised Learning Buddy (IIT Bhubaneswar)
## Comprehensive Project Summary: Core to Core, Core to MBA & Higher Studies Faculty Research

> **Event:** Inter IIT Tech Meet 15.0 — Adobe Problem Statement (PS)  
> **Target Cohort:** Undergraduate Students at IIT Bhubaneswar (B.Tech Electrical Engineering & B.Tech Metallurgical and Materials Engineering)  
> **Repository:** `SusheelSagar4/EBuddy`  
> **Active Branch:** `core_to_mba` (pushed to `origin/core_to_mba`; `main` untouched)  
> **Author Identity:** Strictly `shirii8 <194623831+shirii8@users.noreply.github.com>` (Zero AI / collaborator entries)  
> **Status:** All Hard PS Constraints Satisfied, 100% Air-Gapped, Zero Hallucinations, 45/45 Automated Tests Passing, 100% Pass Rate across 32 Synthetic Student Profiles per Scorecard.

---

## 1. System Overview & The Learning Loop

The system guides core engineering students through the complete Adobe PS learning cycle: **Assess → Personalise → Learn → Practise → Adapt → Demonstrate Mastery**.

```mermaid
flowchart TD
    Assess["1. Assess<br/>(IRT Aptitude Diagnostic, BKT Skill Baseline, Profile Audit)"] --> Personalise["2. Personalise<br/>(Free-Hours Budget, Semester DAG, Verbal-Gap Protocol)"]
    Personalise --> Learn["3. Learn<br/>(Prerequisite Depth, Guided Paper Reader, Daily Reading)"]
    Learn --> Practise["4. Practise<br/>(Taster Tasks, Branch Technical Viva, Mock Exams)"]
    Practise --> Adapt["5. Adapt<br/>(CGPA Protection, Midsem/Endsem Throttling, Error Log)"]
    Adapt --> Mastery["6. Demonstrate Mastery<br/>(Readiness Gate, Faculty Research Explorer, Shortlist)"]
```

---

## 2. Track 1: Core to Core Engineering & Research Track

Designed for core branch undergraduates continuing inside their discipline:

### A. Core Research Route
- **Faculty Matching (Zero Hallucination):** Deterministic matching against **44 verified IIT Bhubaneswar faculty** (27 EE, 17 MM) across 16 research areas, citing real lab names, ongoing projects, and profile URLs (`app/engine/faculty_matcher.py`).
- **Guided Paper Reader (Copyright & Ethics Compliant):** Curated **120 verified research papers** (`app/services/paper_reader_service.py`). Full text chunks are rendered strictly for open-access publications (`open_access = True`); non-open-access papers strictly display public metadata, abstracts, and DOI links.
- **Objective Readiness Gate (No Self-Pass):** Requires $\ge 75\%$ tested mastery in domain prerequisites, $\ge 60\%$ on 2 hands-on taster tasks, and $\ge 60\%$ on 1 guided paper reading exercise before approaching faculty. Self-declarations are capped at $\le 40\%$.
- **Summer Research Internships:** Structured milestones and verified eligibility for SURGE, DAAD WISE (Germany), Mitacs Globalink (Canada), and IISc/TIFR VSRP.

### B. Core Industry & PSU Route
- **GATE Syllabus Foundations:** Aligns current semester subjects with GATE topics.
- **Industrial Simulation Tools:** Mastery tracks for MATLAB/Simulink, PSCAD, ANSYS, and Thermo-Calc.
- **Project Clubs & PSUs:** Prepares students for technical societies (Formula Student, SAE BAJA) and PSU recruitment criteria.

---

## 3. Higher Studies & Faculty Research Explorer (`#higher-studies`)

Integrated directly into `/app/#higher-studies` (with REST endpoints under `/api/higher-studies/*`, linked from Academic Plan `#plan` and Core to MBA `#mba`, and grounded inside Tutor Chat):

- **Data Repository (`app/kb/higher_studies_repo.py` & `app/kb/core_to_core_repo.py`):**
  - **44 Verified Faculty Profiles** (27 EE, 17 MM) with designations, lab names, UG mentorship status, research areas, and optional raw Scholar citation metrics (`data/raw/mme/faculty_profiles.csv`).
  - **196 Research Projects** (`research_project.csv`, `project_faculty.csv`, `project_keyword.csv`): Full project titles, roles (`PI`, `Co-PI`, `Team member`), funding agencies, grant amounts in Lakhs (`₹`), start/end years, full technical scopes (`scope_text`), searchable keywords, co-investigators, and record confidence flags.
  - **Consultancy Engagements** (`consultancy_engagement.csv`): Industrial clients, consultant faculty, amounts, and durations.
  - **120 Indexed Library Papers + 102 Selected Faculty Publications** (`papers.csv`, `paper_authors.csv`, `publication.csv`): Author mapping enriched from library records, citation counts, venues, normalized DOI links, Open-Access Guided Reader excerpts, technical glossaries, and comprehension quizzes.
- **Service & API Layer (`app/services/higher_studies_service.py` & `app/api/higher_studies.py`):**
  - `GET /api/higher-studies/overview`, `GET /api/higher-studies/professors`, `GET /api/higher-studies/professors/{faculty_id}`
  - `GET /api/higher-studies/projects`, `GET /api/higher-studies/papers`, `GET /api/higher-studies/papers/{paper_id}`
  - `POST /api/higher-studies/papers/{paper_id}/quiz`, `POST /api/higher-studies/approach`, `GET /api/higher-studies/readiness/{student_id}`
- **Tutor Chat Grounding (`app/services/chat_service.py`):** Professor, project, and research paper queries return verified `FAC_*`, `PROJ_*`, `PAPER_*`, and `PUB_*` records directly inside chat.
- **Interactive Multi-Tab UI (`web/src/screens/higher_studies.js`):** Filterable and diagnosic-ranked *Professors & Labs* cards with full detail drilldown, *Research Projects Explorer*, *Research Papers & Guided Reader*, and *Pathways, Readiness & Fellowships*.

---

## 4. Track 2: Core to MBA Management Pathway & Prep Buddy (`#mba`)

Designed for core branch undergraduates considering management careers, built around their engineering foundation:

1. **Decision View & Comparative Timelines (`app/engine/mba_decision.py`):** Neutral side-by-side comparison of 5 routes (*Stay Core Research*, *Stay Core Industry*, *Core Higher Studies / GATE*, *MBA Now*, *MBA After 2–3 Years Core Work Experience*).
2. **Core-to-Management Career Map (`app/engine/mba_career_map.py`):** Verified EE & MM management pathways with zero unverified salary or placement claims.
3. **Adaptive Aptitude Diagnostic & Profile Audit (`app/engine/mba_diagnostic.py`, `app/engine/mba_profile_audit.py`):** 1PL IRT adaptive test (max 15 items across QA/DILR/VARC) + 6-criterion × 4-level profile audit.
4. **Weekly Guidance & CGPA Protection (`app/engine/mba_planner.py`):** Zero rigid time-of-day schedules (`\b\d{1,2}:\d{2}\b`). Throttles MBA hours to $\le 2$h during exam weeks (weeks 7–8, 14–16) or low CGPA/backlogs, and activates the 45% VARC Verbal-Gap protocol when needed.
5. **Story Builder (`app/engine/mba_story.py`):** STAR coaching and 5-criterion rubric scoring with strictly zero ghostwriting.
6. **Mock Calibration & Shortlist Tiering (`app/engine/mba_mocks_shortlist.py`):** Requires $\ge 2$ full mocks for score-band calibration; suppresses `verified=FALSE` programmes; outputs Reach / Target / Safe tiers.
7. **Technical Viva & PI/WAT Prep (`app/engine/mba_interview.py`):** Branch-specific engineering viva + WAT evaluation.
8. **Post-Result Re-Planning & Lateral Switch-Back (`app/engine/mba_replan.py`):** Switch-back to core routes preserves 100% of verified evidence with explicit plan version diffs.

---

## 5. Multi-Schema Seed Repositories

- **Core to Core (`data/seed/core_to_core/`):** `academic_calendar.csv` (16 weeks), `research_areas.csv` (16), `area_skills.csv` (23), `faculty.csv` (44), `faculty_areas.csv` (88), `papers.csv` (120), `paper_authors.csv` (120), `paper_chunks.csv` (120), `paper_skills.csv` (120), `taster_tasks.csv` (8), `industry_milestones.csv` (12).
- **Institutional Research & Publications KB (`data/seed/kb/`):** `research_project.csv` (196), `project_faculty.csv`, `project_keyword.csv`, `consultancy_engagement.csv`, `publication.csv` (102), `faculty.csv`, `research_area.csv`.
- **General MBA (`data/seed/mba/` — 17 tables)** & **Core to MBA Specialized (`data/seed/core_to_mba/` — 7 tables).**

---

## 6. Automated Verification & Scorecard Benchmarks

### A. Automated Pytest Suite (45/45 Passing)
- **`tests/test_higher_studies_feature.py`:** **6/6 passed** (App shell nav/assets, overview EE/MM stats, professor filters & ranking, full project/consultancy/publication/indexed-paper details & 404 check, OA vs non-OA compliance & DOI normalization, paper quiz, readiness gate, approach draft, chat lookup).
- **`tests/test_core_to_mba.py`:** **15/15 passed** (Zero rigid timetables, zero-leak guarantee, minimum 2 mocks rule, verbal-gap protocol, switch-back diff).
- **`tests/test_core_to_core.py`:** **15/15 passed** (Free-hours budget, calendar scaling, taster tasks, OA compliance, readiness gate).
- **`tests/test_db_free.py`:** **9/9 passed** (Curriculum DAG, entity counts, syntax compliance).

### B. Evaluation Scorecards (32 Synthetic Student Profiles Each)
- **Core to Core (`docs/core_to_core_scorecard.md`):** 100.0% across all 6 verification gates.
- **Core to MBA (`docs/core_to_mba_scorecard.md`):** 100.0% across all 7 verification gates.

---

## 7. Git Branch & Contributor Status

- **Branch:** `core_to_mba` (updated with Higher Studies Explorer and pushed to `origin/core_to_mba`; `main` untouched).
- **Author & Committer Cleanliness:** Strictly `shirii8 <194623831+shirii8@users.noreply.github.com>`. Zero AI collaborator traces.
