from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, Optional
from app.services.higher_studies_service import higher_studies_service

router = APIRouter(prefix="/api/higher-studies", tags=["Higher Studies"])


class HigherStudiesApproachRequest(BaseModel):
    student_id: str
    faculty_id: str
    available_hours_weekly: float = 12.0


class HigherStudiesPaperQuizRequest(BaseModel):
    student_id: Optional[str] = None
    answers: Dict[str, str]


@router.get("/overview")
def get_higher_studies_overview(student_id: str = Query("STU_EE_2026_01")):
    """Returns student context, research KPIs, areas, higher-studies goals, and fellowship pathways."""
    return higher_studies_service.get_overview(student_id)


@router.get("/professors")
def list_higher_studies_professors(
    department: Optional[str] = Query(None),
    area_id: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    takes_ug: Optional[str] = Query(None),
    student_id: Optional[str] = Query(None),
    rank: bool = Query(False),
):
    """Lists verified faculty with project/paper counts and optional personalized ranking."""
    return higher_studies_service.list_professors(
        department=department,
        area_id=area_id,
        query=query,
        takes_ug=takes_ug,
        student_id=student_id,
        rank_for_student=rank,
    )


@router.get("/professors/{faculty_id}")
def get_higher_studies_professor_detail(faculty_id: str):
    """Returns full professor profile, sponsored/consultancy research projects, and research papers."""
    try:
        return higher_studies_service.get_professor_detail(faculty_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/projects")
def list_higher_studies_projects(
    department: Optional[str] = Query(None),
    area_id: Optional[str] = Query(None),
    faculty_id: Optional[str] = Query(None),
    query: Optional[str] = Query(None),
    funded_only: bool = Query(False),
    detail_level: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=250),
    offset: int = Query(0, ge=0),
):
    """Lists and filters verified institutional research projects across EE and MM."""
    return higher_studies_service.list_projects(
        department=department,
        area_id=area_id,
        faculty_id=faculty_id,
        query=query,
        funded_only=funded_only,
        detail_level=detail_level,
        limit=limit,
        offset=offset,
    )


@router.get("/papers")
def list_higher_studies_papers(
    department: Optional[str] = Query(None),
    faculty_id: Optional[str] = Query(None),
    open_access_only: bool = Query(False),
    query: Optional[str] = Query(None),
    include_publications: bool = Query(True),
    limit: int = Query(100, ge=1, le=250),
    offset: int = Query(0, ge=0),
):
    """Lists indexed research papers and faculty selected publications."""
    try:
        return higher_studies_service.list_papers(
            department=department,
            faculty_id=faculty_id,
            open_access_only=open_access_only,
            query=query,
            include_publications=include_publications,
            limit=limit,
            offset=offset,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/papers/{paper_id}")
def get_higher_studies_paper_detail(paper_id: str):
    """Returns guided paper reader insights (OA-compliant snippets or abstract-only notice, glossary, quiz)."""
    try:
        return higher_studies_service.get_paper_detail(paper_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/papers/{paper_id}/quiz")
def submit_higher_studies_paper_quiz(paper_id: str, req: HigherStudiesPaperQuizRequest):
    """Grades a paper comprehension quiz against verified paper metadata."""
    try:
        return higher_studies_service.grade_paper_quiz(paper_id, req.answers)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/approach")
def create_higher_studies_approach_draft(req: HigherStudiesApproachRequest):
    """Generates an editable professor approach draft (never auto-sends on student's behalf)."""
    try:
        return higher_studies_service.create_approach_draft(
            student_id=req.student_id,
            faculty_id=req.faculty_id,
            available_hours_weekly=req.available_hours_weekly,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/readiness/{student_id}")
def get_higher_studies_readiness(student_id: str, area_id: Optional[str] = Query(None)):
    """Evaluates deterministic research readiness gate for the student."""
    return higher_studies_service.check_readiness(student_id, area_id=area_id)
