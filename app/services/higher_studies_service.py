import re
from typing import List, Dict, Optional, Any

from app.kb.core_to_core_repo import core_kb_repo
from app.kb.higher_studies_repo import higher_studies_repo
from app.kb.repositories import GoalRepo
from app.engine.faculty_matcher import faculty_matcher_engine
from app.engine.readiness_gate import readiness_gate_engine
from app.services.paper_reader_service import paper_reader_service
from app.services.approach_service import approach_service
from app.services.project_kickoff_service import project_kickoff_service
from app.services.onboarding_service import onboarding_service
from app.services.diagnostic_service import diagnostic_service


def normalize_doi_url(raw_url: Optional[str]) -> Optional[str]:
    """Fixes double-prefixed DOI URLs like 'https://doi.org/http://dx.doi.org/...'."""
    if not raw_url:
        return None
    u = raw_url.strip()
    if not u:
        return None
    for prefix in ("https://doi.org/http://", "https://doi.org/https://", "http://doi.org/http://"):
        if u.lower().startswith(prefix):
            return u[len("https://doi.org/") if u.lower().startswith("https://doi.org/") else len("http://doi.org/"):]
    if u.startswith("10."):
        return f"https://doi.org/{u}"
    return u


class HigherStudiesService:
    """
    Unified Higher Studies & Faculty Research Service.
    Combines verified IIT Bhubaneswar faculty profiles, sponsored/consultancy research projects,
    indexed research papers (with OA-compliant guided reader), faculty publications,
    deterministic faculty matching, readiness gating, and approach draft preparation.
    """

    def __init__(self):
        self.core_repo = core_kb_repo
        self.hs_repo = higher_studies_repo
        self.goal_repo = GoalRepo()

    @staticmethod
    def _dept_from_programme(programme_id: Optional[str]) -> str:
        if not programme_id:
            return "EE"
        p = programme_id.upper()
        return "MM" if ("MM" in p or "MET" in p or "MAT" in p) else "EE"

    def _serialize_paper_summary(self, paper_id: str) -> Optional[Dict[str, Any]]:
        paper = self.core_repo.papers.get(paper_id)
        if not paper:
            return None
        skills = self.core_repo.get_skills_for_paper(paper_id)
        return {
            "paper_id": paper.id,
            "department": "MM" if paper.id.startswith("PAPER_MM") else "EE",
            "title": paper.title,
            "year": paper.year,
            "venue": paper.venue,
            "authors": self.core_repo.get_authors_for_paper(paper.id),
            "doi_or_url": paper.doi_or_url,
            "doi_url": normalize_doi_url(paper.doi_or_url),
            "abstract": paper.abstract,
            "open_access": paper.open_access,
            "licence": paper.licence,
            "source_url": paper.source_url,
            "verified": paper.verified,
            "skills": [
                {
                    "skill_id": ps.skill_id,
                    "skill_name": ps.skill_id.replace("SKILL_", "").replace("_", " ").title(),
                    "required_level": ps.level,
                }
                for ps in skills
            ],
        }

    def _build_faculty_summary(
        self,
        faculty_id: str,
        match_obj: Optional[Any] = None,
    ) -> Dict[str, Any]:
        fac = self.core_repo.get_faculty_by_id(faculty_id)
        if not fac:
            raise ValueError(f"Faculty '{faculty_id}' not found in verified database.")

        fac_areas = self.core_repo.get_faculty_areas(fac.id)
        areas = []
        for fa in fac_areas:
            area = self.core_repo.research_areas.get(fa.area_id)
            if area:
                areas.append({
                    "area_id": area.area_id,
                    "name": area.name,
                    "description": area.description,
                    "weight": fa.weight,
                })

        projects = self.hs_repo.get_projects_for_faculty(fac.id)
        consultancies = self.hs_repo.get_consultancies_for_faculty(fac.id)
        indexed_papers = self.core_repo.get_papers_for_faculty(fac.id)
        selected_pubs = self.hs_repo.get_publications_for_faculty(fac.id)
        raw_metrics = self.hs_repo.raw_faculty_metrics.get(fac.id, {})

        total_grant = sum(p["grant_lakhs"] for p in projects if p.get("grant_lakhs") is not None)
        keywords: List[str] = []
        for p in projects:
            for kw in p.get("keywords", []):
                if kw not in keywords:
                    keywords.append(kw)

        summary = {
            "faculty_id": fac.id,
            "name": fac.name,
            "department": fac.department,
            "designation": fac.designation,
            "lab_name": fac.lab_name,
            "profile_url": fac.profile_url,
            "email_public": fac.email_public,
            "takes_ug_students": fac.takes_ug_students,
            "source_url": fac.source_url,
            "retrieved_on": fac.retrieved_on,
            "verified": fac.verified,
            "research_areas": areas,
            "main_research_areas_summary": raw_metrics.get("main_research_areas"),
            "google_scholar_citations": raw_metrics.get("google_scholar_citations"),
            "scholar_url": raw_metrics.get("scholar_url"),
            "project_count": len(projects),
            "consultancy_count": len(consultancies),
            "total_grant_lakhs": round(total_grant, 2),
            "indexed_paper_count": len(indexed_papers),
            "selected_publication_count": len(selected_pubs),
            "total_papers_and_pubs": len(indexed_papers) + len(selected_pubs),
            "top_keywords": keywords[:6],
        }

        if match_obj is not None:
            summary["match_score"] = match_obj.match_score
            summary["score_breakdown"] = match_obj.score_breakdown
            summary["match_reason"] = match_obj.match_reason

        return summary

    def get_overview(self, student_id: str) -> Dict[str, Any]:
        student = onboarding_service.ensure_student_onboarded(student_id)
        dept = self._dept_from_programme(student.programme_id)
        active_goal = onboarding_service.goals.get(student_id)

        dept_faculty = self.core_repo.get_faculty_by_department(dept)
        dept_projects = [p for p in self.hs_repo.projects.values() if p["department"] == dept]
        dept_papers = [p for p in self.core_repo.papers.values() if p.id.startswith(f"PAPER_{dept}_")]
        dept_pubs = [p for p in self.hs_repo.publications.values() if p["department"] == dept]
        oa_papers_all = sum(1 for p in self.core_repo.papers.values() if p.open_access)

        # Research areas (both granular core_to_core and project areas across EE and MM)
        granular_areas = [
            {
                "area_id": a.area_id,
                "name": a.name,
                "department": a.department,
                "description": a.description,
            }
            for a in self.core_repo.research_areas.values()
        ]
        project_areas = [
            {
                "area_id": aid,
                "name": name,
                "department": "MM" if aid.startswith("AREA_MM") else "EE",
            }
            for aid, name in self.hs_repo.research_areas.items()
        ]

        # Higher studies goals from KB
        hs_goals = [
            {
                "goal_id": g.goal_id,
                "name": g.name,
                "category": g.category,
                "description": g.description,
                "status": g.status,
            }
            for g in self.goal_repo.list_all()
            if g.category == "higher_studies"
        ]

        # Fellowships and graduate timelines (canonical source in ProjectKickoffService)
        pathways = project_kickoff_service.get_fellowships_and_timelines()

        return {
            "student": {
                "student_id": student.student_id,
                "name": student.name,
                "programme_id": student.programme_id,
                "department": dept,
                "current_semester": student.current_semester,
                "cgpa": student.cgpa,
                "active_goal_id": active_goal.goal_id if active_goal else None,
                "active_goal_name": active_goal.name if active_goal else None,
            },
            "stats": {
                "total_faculty": len(self.core_repo.faculty),
                "dept_faculty": len(dept_faculty),
                "total_projects": len(self.hs_repo.projects),
                "dept_projects": len(dept_projects),
                "total_indexed_papers": len(self.core_repo.papers),
                "dept_indexed_papers": len(dept_papers),
                "total_selected_publications": len(self.hs_repo.publications),
                "dept_selected_publications": len(dept_pubs),
                "open_access_papers": oa_papers_all,
                "total_consultancies": sum(len(v) for v in self.hs_repo.consultancies_by_faculty.values()),
            },
            "granular_research_areas": granular_areas,
            "project_research_areas": project_areas,
            "higher_studies_goals": hs_goals,
            "pathways_and_fellowships": pathways,
        }

    def list_professors(
        self,
        department: Optional[str] = None,
        area_id: Optional[str] = None,
        query: Optional[str] = None,
        takes_ug: Optional[str] = None,
        student_id: Optional[str] = None,
        rank_for_student: bool = False,
    ) -> Dict[str, Any]:
        # Determine matching scores if requested
        match_by_id: Dict[str, Any] = {}
        if rank_for_student and student_id:
            student = onboarding_service.ensure_student_onboarded(student_id)
            dept_rank = department.upper() if department and department.upper() in ("EE", "MM") else self._dept_from_programme(student.programme_id)
            states = diagnostic_service.skill_states.get(student_id, [])
            if area_id:
                target_areas = [area_id]
            else:
                target_areas = [
                    a.area_id for a in self.core_repo.research_areas.values() if a.department.upper() == dept_rank
                ][:3]
            ranked = faculty_matcher_engine.rank_faculty(
                student_department=dept_rank,
                target_area_ids=target_areas,
                skill_states=states,
                top_k=len(self.core_repo.faculty),
            )
            match_by_id = {m.faculty_id: m for m in ranked}

        q_lower = query.strip().lower() if query else ""
        results = []
        for fac in self.core_repo.faculty.values():
            if department and department.upper() in ("EE", "MM") and fac.department.upper() != department.upper():
                continue
            if takes_ug and takes_ug.lower() in ("yes", "no", "unknown") and fac.takes_ug_students.lower() != takes_ug.lower():
                continue
            if area_id:
                fac_area_ids = [fa.area_id for fa in self.core_repo.get_faculty_areas(fac.id)]
                fac_proj_areas = [p.get("area_id") for p in self.hs_repo.get_projects_for_faculty(fac.id)]
                if area_id not in fac_area_ids and area_id not in fac_proj_areas:
                    continue

            summary = self._build_faculty_summary(fac.id, match_obj=match_by_id.get(fac.id))

            if q_lower:
                # Search across name, lab, research areas, project titles, project keywords, and paper titles
                haystack_parts = [
                    fac.name,
                    fac.lab_name or "",
                    fac.designation,
                    summary.get("main_research_areas_summary") or "",
                    " ".join(a["name"] for a in summary["research_areas"]),
                    " ".join(summary["top_keywords"]),
                    " ".join(p["title"] for p in self.hs_repo.get_projects_for_faculty(fac.id)),
                    " ".join(p.title for p in self.core_repo.get_papers_for_faculty(fac.id)),
                    " ".join(p["title"] for p in self.hs_repo.get_publications_for_faculty(fac.id)),
                ]
                if q_lower not in " ".join(haystack_parts).lower():
                    continue

            results.append(summary)

        if rank_for_student and match_by_id:
            results.sort(key=lambda r: (-(r.get("match_score") or 0.0), -r["project_count"], r["name"]))
        else:
            results.sort(key=lambda r: (-r["project_count"], -r["total_papers_and_pubs"], r["name"]))

        return {
            "count": len(results),
            "professors": results,
        }

    def get_professor_detail(self, faculty_id: str) -> Dict[str, Any]:
        fac = self.core_repo.get_faculty_by_id(faculty_id)
        if not fac:
            raise ValueError(f"Faculty ID '{faculty_id}' not found in verified database.")

        summary = self._build_faculty_summary(faculty_id)
        projects = self.hs_repo.get_projects_for_faculty(faculty_id)
        consultancies = self.hs_repo.get_consultancies_for_faculty(faculty_id)

        indexed_papers = []
        for p in self.core_repo.get_papers_for_faculty(faculty_id):
            serialized = self._serialize_paper_summary(p.id)
            if serialized:
                indexed_papers.append(serialized)

        selected_publications = self.hs_repo.get_publications_for_faculty(faculty_id)

        return {
            "professor": summary,
            "projects": projects,
            "consultancies": consultancies,
            "indexed_papers": indexed_papers,
            "selected_publications": selected_publications,
        }

    def list_projects(
        self,
        department: Optional[str] = None,
        area_id: Optional[str] = None,
        faculty_id: Optional[str] = None,
        query: Optional[str] = None,
        funded_only: bool = False,
        detail_level: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        q_lower = query.strip().lower() if query else ""
        filtered = []
        for proj in self.hs_repo.projects.values():
            if department and department.upper() in ("EE", "MM") and proj["department"] != department.upper():
                continue
            if area_id and proj["area_id"] != area_id:
                continue
            if faculty_id and not any(m["faculty_id"] == faculty_id for m in proj["faculty_members"]):
                continue
            if funded_only and proj.get("grant_lakhs") is None:
                continue
            if detail_level and detail_level in ("full", "title_only") and proj.get("detail_level") != detail_level:
                continue
            if q_lower:
                haystack = " ".join([
                    proj["project_id"],
                    proj["title"],
                    proj["funding_agency"],
                    proj["area_name"],
                    proj["scope_text"],
                    " ".join(proj["keywords"]),
                    " ".join(m["name"] for m in proj["faculty_members"]),
                ]).lower()
                if q_lower not in haystack:
                    continue
            filtered.append(proj)

        filtered.sort(key=lambda p: (-(p.get("start_year") or 0), -(p.get("grant_lakhs") or 0.0), p["project_id"]))
        total = len(filtered)
        sliced = filtered[offset: offset + limit]
        return {
            "total": total,
            "count": len(sliced),
            "projects": sliced,
        }

    def list_papers(
        self,
        department: Optional[str] = None,
        faculty_id: Optional[str] = None,
        open_access_only: bool = False,
        query: Optional[str] = None,
        include_publications: bool = True,
        limit: int = 100,
        offset: int = 0,
    ) -> Dict[str, Any]:
        q_lower = query.strip().lower() if query else ""

        if faculty_id:
            if faculty_id not in self.core_repo.faculty:
                raise ValueError(f"Faculty ID '{faculty_id}' not found in verified database.")
            candidate_papers = self.core_repo.get_papers_for_faculty(faculty_id)
        else:
            candidate_papers = list(self.core_repo.papers.values())

        indexed_results = []
        for p in candidate_papers:
            dept = "MM" if p.id.startswith("PAPER_MM") else "EE"
            if department and department.upper() in ("EE", "MM") and dept != department.upper():
                continue
            if open_access_only and not p.open_access:
                continue
            serialized = self._serialize_paper_summary(p.id)
            if not serialized:
                continue
            if q_lower:
                haystack = " ".join([
                    serialized["paper_id"],
                    serialized["title"],
                    serialized["venue"],
                    serialized["authors"],
                    serialized["abstract"] or "",
                    " ".join(s["skill_name"] for s in serialized["skills"]),
                ]).lower()
                if q_lower not in haystack:
                    continue
            indexed_results.append(serialized)

        indexed_results.sort(key=lambda x: (-x["year"], x["paper_id"]))

        pub_results = []
        if include_publications and not open_access_only:
            pubs = (
                self.hs_repo.get_publications_for_faculty(faculty_id)
                if faculty_id
                else list(self.hs_repo.publications.values())
            )
            for pub in pubs:
                if department and department.upper() in ("EE", "MM") and pub["department"] != department.upper():
                    continue
                if q_lower:
                    haystack = " ".join([
                        pub["publication_id"],
                        pub["title"],
                        pub["journal_or_venue"],
                        pub["faculty_name"],
                    ]).lower()
                    if q_lower not in haystack:
                        continue
                pub_results.append(pub)
            pub_results.sort(key=lambda x: (-(x.get("year") or 0), -(x.get("approx_citations") or 0), x["publication_id"]))

        return {
            "total_indexed_papers": len(indexed_results),
            "indexed_papers": indexed_results[offset: offset + limit],
            "total_selected_publications": len(pub_results),
            "selected_publications": pub_results[offset: offset + limit],
        }

    def get_paper_detail(self, paper_id: str) -> Dict[str, Any]:
        insights = paper_reader_service.get_paper_insights(paper_id)
        insights["authors"] = self.core_repo.get_authors_for_paper(paper_id)
        insights["doi_url"] = normalize_doi_url(insights.get("doi_or_url"))
        insights["department"] = "MM" if paper_id.startswith("PAPER_MM") else "EE"
        return insights

    def grade_paper_quiz(self, paper_id: str, answers: Dict[str, str]) -> Dict[str, Any]:
        insights = paper_reader_service.get_paper_insights(paper_id)
        quiz = insights.get("comprehension_quiz", [])
        expected = {q["question_id"]: q["correct_option"] for q in quiz}

        total = len(expected)
        correct = 0
        details = []
        for q in quiz:
            qid = q["question_id"]
            user_ans = (answers.get(qid) or "").strip()
            # Accept either "A" or "A) ..." matching prefix
            letter = user_ans[:1].upper() if user_ans else ""
            is_right = letter == q["correct_option"].upper()
            if is_right:
                correct += 1
            details.append({
                "question_id": qid,
                "is_correct": is_right,
                "expected": q["correct_option"],
            })

        score = (correct / total * 100.0) if total > 0 else 0.0
        passed = score >= 60.0
        return {
            "paper_id": paper_id,
            "score": round(score, 1),
            "correct_count": correct,
            "total_questions": total,
            "passed": passed,
            "details": details,
            "feedback": (
                "Comprehension verified. You are well prepared to discuss this paper with faculty."
                if passed
                else "Please review the paper abstract, glossary, and citation guidelines and retry."
            ),
        }

    def create_approach_draft(
        self,
        student_id: str,
        faculty_id: str,
        available_hours_weekly: float = 12.0,
    ) -> Dict[str, Any]:
        student = onboarding_service.ensure_student_onboarded(student_id)
        states = diagnostic_service.skill_states.get(student_id, [])
        draft = approach_service.generate_approach_package(
            student=student,
            faculty_id=faculty_id,
            skill_states=states,
            available_hours_weekly=available_hours_weekly,
        )
        return draft.model_dump()

    def check_readiness(self, student_id: str, area_id: Optional[str] = None) -> Dict[str, Any]:
        student = onboarding_service.ensure_student_onboarded(student_id)
        dept = self._dept_from_programme(student.programme_id)
        target_area = area_id or ("AREA_EE_POWER_SYS" if dept == "EE" else "AREA_MM_ALLOYS")
        states = diagnostic_service.skill_states.get(student_id, [])
        ev_list = diagnostic_service.evidence_ledger.get(student_id, [])
        res = readiness_gate_engine.evaluate_gate(
            student_id=student_id,
            target_area_id=target_area,
            skill_states=states,
            evidence_ledger=ev_list,
        )
        return res.model_dump()

    def build_faculty_chat_summary(self, query_text: str) -> Optional[Dict[str, Any]]:
        """
        Matches a professor mentioned by name or ID in a chat query and builds a grounded
        summary including their lab, research areas, verified projects, and papers/publications.
        """
        q_lower = query_text.lower()
        matched_fac = None
        for fac in self.core_repo.faculty.values():
            clean_name = re.sub(r"\(.*?\)", "", fac.name).replace("Dr.", "").replace("Prof.", "").strip().lower()
            parts = [p for p in clean_name.split() if len(p) > 2]
            if fac.name.lower() in q_lower or fac.id.lower() in q_lower or (clean_name and clean_name in q_lower):
                matched_fac = fac
                break
            # Match last name if unambiguous with "prof"/"dr"/"project"/"paper" context
            if parts and len(parts[-1]) >= 4 and re.search(rf"\b{re.escape(parts[-1])}\b", q_lower):
                matched_fac = fac
                break

        if not matched_fac:
            return None

        detail = self.get_professor_detail(matched_fac.id)
        prof = detail["professor"]
        projs = detail["projects"]
        papers = detail["indexed_papers"]
        pubs = detail["selected_publications"]

        areas_str = ", ".join(a["name"] for a in prof["research_areas"]) or "Core Department Research"
        lines = [
            f"**Faculty Profile — {prof['name']} ({prof['faculty_id']}):**",
            f"- **Designation:** {prof['designation']} | **Department:** {prof['department']}",
            f"- **Lab:** {prof['lab_name'] or 'Department Research Facility'}",
            f"- **Research Areas:** {areas_str}",
            f"- **UG Mentorship:** {prof['takes_ug_students'].capitalize()}",
            f"- **Verified Profile:** {prof['profile_url']}",
        ]

        if projs:
            lines.append(f"\n**Research Projects ({len(projs)} recorded):**")
            for p in projs[:3]:
                grant_str = f"₹{p['grant_lakhs']} Lakhs" if p.get("grant_lakhs") is not None else "Grant undisclosed"
                dur_str = (
                    f"{p['start_year']}–{p['end_year']}"
                    if p.get("start_year") or p.get("end_year")
                    else "Years undisclosed"
                )
                lines.append(
                    f"- **[{p['project_id']}] {p['title']}** ({p['role']} | {p['funding_agency']} | {grant_str} | {dur_str})"
                )
                if p.get("scope_text"):
                    lines.append(f"  *Scope:* {p['scope_text'][:220]}{'...' if len(p['scope_text']) > 220 else ''}")
        else:
            lines.append("\n**Research Projects:** None recorded in the current seed database.")

        all_works = []
        for pa in papers:
            all_works.append(f"[{pa['paper_id']}] {pa['title']} ({pa['year']}, {pa['venue']})")
        for pb in pubs:
            cit = f", ~{pb['approx_citations']} citations" if pb.get("approx_citations") is not None else ""
            all_works.append(f"[{pb['publication_id']}] {pb['title']} ({pb.get('year') or 'N/A'}, {pb['journal_or_venue']}{cit})")

        if all_works:
            lines.append(f"\n**Research Papers & Publications ({len(all_works)} recorded):**")
            for w in all_works[:4]:
                lines.append(f"- {w}")

        lines.append("\n*(Explore full project scopes, abstracts, and guided paper quizzes on the Higher Studies & Research tab: /higher-studies)*")
        cited = [prof["faculty_id"]] + [p["project_id"] for p in projs[:2]] + [pa["paper_id"] for pa in papers[:2]]
        return {
            "faculty_id": prof["faculty_id"],
            "response": "\n".join(lines),
            "cited_codes": cited,
        }

    def answer_research_chat_query(self, query_text: str, programme_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Handles professor lookups and general higher-studies / research-project / research-paper
        queries for Tutor Chat while strictly citing verified KB IDs.
        """
        prof_match = self.build_faculty_chat_summary(query_text)
        if prof_match:
            return prof_match

        q_lower = query_text.lower()
        research_triggers = [
            "professor", "faculty", "research project", "research paper",
            "publications", "higher studies", "phd", "ms(", "m.tech", "surge", "daad", "mitacs"
        ]
        if not any(t in q_lower for t in research_triggers):
            return None

        dept = self._dept_from_programme(programme_id)
        # Extract meaningful search keywords if any
        stop_words = {
            "what", "which", "show", "tell", "about", "the", "for", "and", "are", "with",
            "professor", "professors", "faculty", "research", "project", "projects",
            "paper", "papers", "publications", "higher", "studies", "details", "can", "you"
        }
        tokens = [w for w in re.findall(r"[a-z0-9]+", q_lower) if len(w) >= 3 and w not in stop_words]

        matched_projects = []
        for t in tokens:
            res = self.list_projects(department=dept, query=t, limit=3)
            for p in res["projects"]:
                if p not in matched_projects:
                    matched_projects.append(p)
        if not matched_projects:
            matched_projects = self.list_projects(department=dept, funded_only=True, limit=3)["projects"]

        matched_papers = []
        for t in tokens:
            res = self.list_papers(department=dept, query=t, include_publications=False, limit=3)
            for pa in res["indexed_papers"]:
                if pa not in matched_papers:
                    matched_papers.append(pa)
        if not matched_papers:
            matched_papers = self.list_papers(department=dept, open_access_only=True, include_publications=False, limit=3)["indexed_papers"]

        lines = [
            f"**Higher Studies & Faculty Research Summary (Department: {dept}):**",
            "All entries below are grounded in verified IIT Bhubaneswar institutional records.",
        ]
        if matched_projects:
            lines.append("\n**Relevant Professor Research Projects:**")
            for p in matched_projects[:3]:
                pis = ", ".join(m["name"] for m in p["faculty_members"]) or "Department Faculty"
                grant = f"₹{p['grant_lakhs']} Lakhs" if p.get("grant_lakhs") is not None else "Grant undisclosed"
                lines.append(f"- **[{p['project_id']}] {p['title']}** — {pis} ({p['funding_agency']}, {grant})")
        if matched_papers:
            lines.append("\n**Relevant Research Papers:**")
            for pa in matched_papers[:3]:
                oa = "Open Access" if pa["open_access"] else "Abstract/Metadata Only"
                lines.append(f"- **[{pa['paper_id']}] {pa['title']}** ({pa['year']}, {pa['venue']} — {oa})")

        lines.append("\n👉 Visit the **Higher Studies & Research** page (`/higher-studies`) to browse all 44 professors, 196 projects, 120+ papers, and generate editable approach drafts.")
        cited = [p["project_id"] for p in matched_projects[:3]] + [pa["paper_id"] for pa in matched_papers[:3]]
        return {
            "response": "\n".join(lines),
            "cited_codes": cited,
        }


higher_studies_service = HigherStudiesService()
