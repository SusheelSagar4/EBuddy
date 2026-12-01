import os
import csv
from typing import List, Dict, Optional, Any


class HigherStudiesRepo:
    """
    Read-only Knowledge Base repository for Higher Studies & Faculty Research data.
    Loads institutional research projects, faculty-project assignments, project keywords,
    consultancy engagements, and faculty publications from data/seed/kb/.
    Zero fabrication: every field maps directly to stored CSV rows.
    """

    def __init__(self, seed_dir: str = "data/seed/kb"):
        self.seed_dir = seed_dir
        self.research_areas: Dict[str, str] = {}
        self.kb_faculty: Dict[str, Dict[str, Any]] = {}
        self.projects: Dict[str, Dict[str, Any]] = {}
        self.faculty_projects: Dict[str, List[Dict[str, Any]]] = {}
        self.project_keywords: Dict[str, List[str]] = {}
        self.consultancies_by_faculty: Dict[str, List[Dict[str, Any]]] = {}
        self.publications_by_faculty: Dict[str, List[Dict[str, Any]]] = {}
        self.publications: Dict[str, Dict[str, Any]] = {}
        self.raw_faculty_metrics: Dict[str, Dict[str, Any]] = {}
        self._load()

    @staticmethod
    def _parse_optional_float(val: Optional[str]) -> Optional[float]:
        if val is None:
            return None
        s = val.strip()
        if not s:
            return None
        try:
            return float(s)
        except ValueError:
            return None

    @staticmethod
    def _parse_optional_int(val: Optional[str]) -> Optional[int]:
        if val is None:
            return None
        s = val.strip()
        if not s:
            return None
        try:
            return int(float(s))
        except ValueError:
            return None

    def _load(self):
        # 1. Research Areas
        ra_path = os.path.join(self.seed_dir, "research_area.csv")
        if os.path.exists(ra_path):
            with open(ra_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    self.research_areas[r["area_id"].strip()] = r["name"].strip()

        # 2. KB Faculty (individuals + groups)
        fac_path = os.path.join(self.seed_dir, "faculty.csv")
        if os.path.exists(fac_path):
            with open(fac_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    fid = r["faculty_id"].strip()
                    self.kb_faculty[fid] = {
                        "faculty_id": fid,
                        "display_name": r["display_name"].strip(),
                        "title": (r.get("title") or "").strip(),
                        "group_name": (r.get("group_name") or "").strip(),
                        "is_person": (r.get("is_person") or "true").strip().lower() == "true",
                    }

        # 3. Project Keywords
        pk_path = os.path.join(self.seed_dir, "project_keyword.csv")
        if os.path.exists(pk_path):
            with open(pk_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    pid = r["project_id"].strip()
                    kw = r["keyword"].strip()
                    if kw and kw not in self.project_keywords.get(pid, []):
                        self.project_keywords.setdefault(pid, []).append(kw)

        # 4. Research Projects
        rp_path = os.path.join(self.seed_dir, "research_project.csv")
        if os.path.exists(rp_path):
            with open(rp_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    pid = r["project_id"].strip()
                    area_id = (r.get("area_id") or "").strip()
                    dept = "MM" if pid.startswith("PROJ_MM") or area_id.startswith("AREA_MM") else "EE"
                    self.projects[pid] = {
                        "project_id": pid,
                        "department": dept,
                        "area_id": area_id,
                        "area_name": self.research_areas.get(area_id, area_id or "General Research"),
                        "title": r["title"].strip(),
                        "funding_agency": (r.get("funding_agency") or "").strip() or "Not disclosed",
                        "grant_lakhs": self._parse_optional_float(r.get("grant_lakhs")),
                        "start_year": self._parse_optional_int(r.get("start_year")),
                        "end_year": self._parse_optional_int(r.get("end_year")),
                        "scope_text": (r.get("scope_text") or "").strip(),
                        "source_id": (r.get("source_id") or "").strip(),
                        "detail_level": (r.get("detail_level") or "title_only").strip(),
                        "verified": (r.get("verified") or "false").strip().lower() == "true",
                        "source_confidence": (r.get("source_confidence") or "compiled_secondary").strip(),
                        "legibility": (r.get("legibility") or "clear").strip(),
                        "amount_suspect": (r.get("amount_suspect") or "false").strip().lower() == "true",
                        "duplicate_of": (r.get("duplicate_of") or "").strip() or None,
                        "alt_value": (r.get("alt_value") or "").strip() or None,
                        "keywords": self.project_keywords.get(pid, []),
                        "faculty_members": [],
                    }

        # 5. Project-Faculty Links
        pf_path = os.path.join(self.seed_dir, "project_faculty.csv")
        if os.path.exists(pf_path):
            with open(pf_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    pid = r["project_id"].strip()
                    fid = r["faculty_id"].strip()
                    role = (r.get("role") or "PI").strip()
                    proj = self.projects.get(pid)
                    if not proj:
                        continue
                    fac_meta = self.kb_faculty.get(fid, {})
                    fac_name = fac_meta.get("display_name", fid)
                    proj["faculty_members"].append({
                        "faculty_id": fid,
                        "name": fac_name,
                        "role": role,
                        "is_person": fac_meta.get("is_person", True),
                    })
                    proj_copy = dict(proj)
                    proj_copy["role"] = role
                    self.faculty_projects.setdefault(fid, []).append(proj_copy)

        # 6. Consultancy Engagements
        ce_path = os.path.join(self.seed_dir, "consultancy_engagement.csv")
        if os.path.exists(ce_path):
            with open(ce_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    fid = (r.get("faculty_id") or "").strip()
                    entry = {
                        "engagement_id": r["engagement_id"].strip(),
                        "faculty_id": fid,
                        "consultant_name": (r.get("consultant_name") or "").strip(),
                        "client": (r.get("client") or "").strip() or "Not disclosed",
                        "amount_lakhs": self._parse_optional_float(r.get("amount_lakhs")),
                        "amount_raw": (r.get("amount_raw") or "").strip(),
                        "duration_years": (r.get("duration_years") or "").strip(),
                        "start_year": self._parse_optional_int(r.get("start_year")),
                        "end_year": self._parse_optional_int(r.get("end_year")),
                        "source_id": (r.get("source_id") or "").strip(),
                    }
                    if fid:
                        self.consultancies_by_faculty.setdefault(fid, []).append(entry)

        # 7. Selected Faculty Publications
        pub_path = os.path.join(self.seed_dir, "publication.csv")
        if os.path.exists(pub_path):
            with open(pub_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    pub_id = r["publication_id"].strip()
                    fid = (r.get("faculty_id") or "").strip()
                    dept = "MM" if "MM" in pub_id or "MM" in fid else "EE"
                    pub = {
                        "publication_id": pub_id,
                        "faculty_id": fid,
                        "faculty_name": self.kb_faculty.get(fid, {}).get("display_name", fid),
                        "department": dept,
                        "title": r["title"].strip(),
                        "journal_or_venue": (r.get("journal_or_venue") or "").strip(),
                        "year": self._parse_optional_int(r.get("year")),
                        "approx_citations": self._parse_optional_int(r.get("approx_citations")),
                        "citations_as_of": (r.get("citations_as_of") or "").strip(),
                        "selection_only": (r.get("selection_only") or "true").strip().lower() == "true",
                        "doi": (r.get("doi") or "").strip(),
                        "source_id": (r.get("source_id") or "").strip(),
                    }
                    self.publications[pub_id] = pub
                    if fid:
                        self.publications_by_faculty.setdefault(fid, []).append(pub)

        # 8. Optional raw MME scholar metrics (read-only enrichment if present)
        raw_mme_path = os.path.join("data", "raw", "mme", "faculty_profiles.csv")
        if os.path.exists(raw_mme_path):
            with open(raw_mme_path, "r", encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    fid = (r.get("faculty_id") or "").strip()
                    if fid:
                        self.raw_faculty_metrics[fid] = {
                            "google_scholar_citations": self._parse_optional_int(r.get("google_scholar_citations")),
                            "main_research_areas": (r.get("main_research_areas") or "").strip(),
                            "scholar_url": (r.get("profile_url") or "").strip(),
                        }

    def get_projects_for_faculty(self, faculty_id: str) -> List[Dict[str, Any]]:
        projects = list(self.faculty_projects.get(faculty_id, []))
        projects.sort(key=lambda p: (-(p.get("start_year") or 0), -(p.get("grant_lakhs") or 0.0), p["project_id"]))
        return projects

    def get_consultancies_for_faculty(self, faculty_id: str) -> List[Dict[str, Any]]:
        return list(self.consultancies_by_faculty.get(faculty_id, []))

    def get_publications_for_faculty(self, faculty_id: str) -> List[Dict[str, Any]]:
        pubs = list(self.publications_by_faculty.get(faculty_id, []))
        pubs.sort(key=lambda p: (-(p.get("year") or 0), -(p.get("approx_citations") or 0), p["publication_id"]))
        return pubs


higher_studies_repo = HigherStudiesRepo()
