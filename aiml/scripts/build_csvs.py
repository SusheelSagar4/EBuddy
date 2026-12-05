"""
Build the AI/ML knowledge base CSVs under aiml/output/curriculum/ from
data/source/AI_ML_Roadmap_with_Playlists.xlsx using header-name column mapping.
"""
import csv
import os
import re
from typing import Any, Dict, List

import openpyxl

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXCEL_FILE = os.path.join(REPO_ROOT, "data", "source", "AI_ML_Roadmap_with_Playlists.xlsx")
OUTPUT_DIR = os.path.join(REPO_ROOT, "aiml", "output", "curriculum")

HOURS_PER_STEP = 12.0  # Design default (matching SDE track convention)

PHASES: List[Dict[str, Any]] = [
    {
        "phase_order": 1,
        "phase_id": "0_Foundations",
        "phase_name": "Foundations: Python, Data & Maths",
        "steps": [1, 2, 3, 4, 5, 6, 7, 8],
        "phase_objective": (
            "Build essential computational and mathematical foundations across Python programming, "
            "NumPy, Pandas, EDA, linear algebra, multivariable calculus, and probability & statistics."
        ),
        "learner_outcome": (
            "The learner can write idiomatic Python, manipulate and visualise tabular datasets, "
            "and apply linear algebra, gradient calculus, and probability to ML workflows."
        ),
        "recommended_next_phase": "1_Classical_ML",
    },
    {
        "phase_order": 2,
        "phase_id": "1_Classical_ML",
        "phase_name": "Classical Machine Learning",
        "steps": [9, 10, 11, 12],
        "phase_objective": (
            "Master supervised and unsupervised machine learning fundamentals, core algorithms, "
            "evaluation metrics, feature engineering, hyperparameter tuning, and scikit-learn pipelines."
        ),
        "learner_outcome": (
            "The learner can train, evaluate, tune, and compare classical supervised and clustering "
            "models using rigorous validation and leak-free pipelines."
        ),
        "recommended_next_phase": "2_Deep_Learning",
    },
    {
        "phase_order": 3,
        "phase_id": "2_Deep_Learning",
        "phase_name": "Deep Learning & Computer Vision",
        "steps": [13, 14, 15],
        "phase_objective": (
            "Understand neural network mechanics, backpropagation, PyTorch training loops, "
            "and convolutional architectures for computer vision."
        ),
        "learner_outcome": (
            "The learner can implement and debug neural networks in PyTorch and fine-tune "
            "convolutional models on vision tasks."
        ),
        "recommended_next_phase": "3_NLP_and_GenAI",
    },
    {
        "phase_order": 4,
        "phase_id": "3_NLP_and_GenAI",
        "phase_name": "NLP, LLMs & Generative AI",
        "steps": [16, 17, 18],
        "phase_objective": (
            "Master NLP, attention, transformers, large language model fine-tuning and evaluation, "
            "and retrieval-augmented generation (RAG) with tool-using AI agents."
        ),
        "learner_outcome": (
            "The learner can adapt transformer and LLM models safely and build evaluated RAG "
            "and agentic workflows over custom documents."
        ),
        "recommended_next_phase": "4_MLOps_and_Projects",
    },
    {
        "phase_order": 5,
        "phase_id": "4_MLOps_and_Projects",
        "phase_name": "MLOps & Applied Projects",
        "steps": [19, 20],
        "phase_objective": (
            "Deploy ML models cleanly with FastAPI, Docker, experiment tracking, and CI/CD, "
            "and ship reproducible end-to-end projects and Kaggle workflows."
        ),
        "learner_outcome": (
            "The learner can serve containerized ML APIs, monitor models in production, and "
            "publish well-documented, reproducible ML projects."
        ),
        "recommended_next_phase": "5_Interview_Readiness",
    },
    {
        "phase_order": 6,
        "phase_id": "5_Interview_Readiness",
        "phase_name": "Interview Readiness",
        "steps": [21],
        "phase_objective": (
            "Consolidate ML concepts, coding proficiency, ML system design, and concise project "
            "storytelling for technical interviews."
        ),
        "learner_outcome": (
            "The learner can explain projects clearly and handle ML conceptual, coding, and "
            "system design interviews."
        ),
        "recommended_next_phase": "END",
    },
]

STEP_TO_PHASE: Dict[int, Dict[str, Any]] = {
    step: p for p in PHASES for step in p["steps"]
}

TIER_META: Dict[str, tuple[str, str]] = {
    "A": ("Standard introduction", "Start here"),
    "B": ("Conceptual / alternative explanation", "Use if A is unclear"),
    "C": ("Practice / applied", "Practice and build along"),
}


def _norm_header(val: Any) -> str:
    return re.sub(r"\s+", " ", str(val or "").strip()).lower()


def _header_index(ws, aliases: Dict[str, List[str]]) -> Dict[str, int]:
    """Map canonical field names to 1-based column indices using header row text."""
    row1 = {_norm_header(ws.cell(1, c).value): c for c in range(1, ws.max_column + 1)}
    out: Dict[str, int] = {}
    for canonical, candidates in aliases.items():
        for cand in candidates:
            if cand in row1:
                out[canonical] = row1[cand]
                break
        if canonical not in out:
            # Prefix match fallback for headers with parenthetical hints
            for hdr, col in row1.items():
                if any(hdr.startswith(cand) for cand in candidates):
                    out[canonical] = col
                    break
        if canonical not in out:
            raise ValueError(f"Missing expected column '{canonical}' in sheet '{ws.title}'. Found: {list(row1.keys())}")
    return out


def _cell_url(cell) -> str:
    if cell.hyperlink and cell.hyperlink.target:
        return str(cell.hyperlink.target).strip()
    val = str(cell.value or "").strip()
    if val.startswith(("http://", "https://")):
        return val
    return ""


def build(excel_path: str = EXCEL_FILE, output_dir: str = OUTPUT_DIR) -> Dict[str, int]:
    if not os.path.exists(excel_path):
        raise FileNotFoundError(f"AI/ML workbook not found at {excel_path}")

    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws_roadmap = wb["Roadmap"]
    ws_playlists = wb["Playlists"]

    rm_cols = _header_index(
        ws_roadmap,
        {
            "step": ["step"],
            "skill": ["skill (in learning order)", "skill"],
            "what_to_cover": ["what to cover"],
            "checkpoint": ["checkpoint (how to know you are ready)", "checkpoint"],
        },
    )
    pl_cols = _header_index(
        ws_playlists,
        {
            "step": ["step"],
            "skill": ["skill"],
            "tier": ["tier"],
            "purpose": ["purpose"],
            "playlist": ["playlist / resource", "playlist", "resource"],
            "creator": ["creator"],
            "link": ["link"],
            "link_type": ["link type"],
            "notes": ["notes"],
        },
    )

    steps: Dict[int, Dict[str, Any]] = {}
    for r in range(2, ws_roadmap.max_row + 1):
        raw_step = ws_roadmap.cell(r, rm_cols["step"]).value
        if raw_step is None:
            continue
        sn = int(raw_step)
        steps[sn] = {
            "step_number": sn,
            "skill": str(ws_roadmap.cell(r, rm_cols["skill"]).value or "").strip(),
            "what_to_cover": str(ws_roadmap.cell(r, rm_cols["what_to_cover"]).value or "").strip(),
            "checkpoint": str(ws_roadmap.cell(r, rm_cols["checkpoint"]).value or "").strip(),
        }

    if len(steps) != 21:
        raise ValueError(f"Expected 21 roadmap steps, parsed {len(steps)}")

    # 1. 01_roadmap.csv
    roadmap_rows: List[Dict[str, Any]] = []
    for p in PHASES:
        p_steps = p["steps"]
        topics = [steps[s]["skill"] for s in p_steps]
        roadmap_rows.append({
            "phase_order": p["phase_order"],
            "phase_id": p["phase_id"],
            "phase_name": p["phase_name"],
            "step_range": f"{p_steps[0]}-{p_steps[-1]}" if len(p_steps) > 1 else str(p_steps[0]),
            "number_of_topics": len(p_steps),
            "phase_objective": p["phase_objective"],
            "topics_covered": " | ".join(topics),
            "learner_outcome": p["learner_outcome"],
            "total_estimated_hours": round(len(p_steps) * HOURS_PER_STEP, 1),
            "recommended_next_phase": p["recommended_next_phase"],
        })

    # 2. 02_phase_resources.csv
    resource_rows: List[Dict[str, Any]] = []
    for r in range(2, ws_playlists.max_row + 1):
        raw_step = ws_playlists.cell(r, pl_cols["step"]).value
        if raw_step is None:
            continue
        sn = int(raw_step)
        tier = str(ws_playlists.cell(r, pl_cols["tier"]).value or "").strip().upper()
        purpose = str(ws_playlists.cell(r, pl_cols["purpose"]).value or "").strip()
        title = str(ws_playlists.cell(r, pl_cols["playlist"]).value or "").strip()
        creator = str(ws_playlists.cell(r, pl_cols["creator"]).value or "").strip()
        url = _cell_url(ws_playlists.cell(r, pl_cols["link"]))
        link_type = str(ws_playlists.cell(r, pl_cols["link_type"]).value or "").strip()
        notes = str(ws_playlists.cell(r, pl_cols["notes"]).value or "").strip()
        p = STEP_TO_PHASE[sn]
        st_info = steps[sn]
        tier_meaning, usage_guidance = TIER_META.get(tier, ("Standard introduction", "Start here"))

        resource_rows.append({
            "phase_order": p["phase_order"],
            "phase_id": p["phase_id"],
            "step_number": sn,
            "resource_id": f"AIML-R{sn:02d}{tier}",
            "domain_sub_track": st_info["skill"],
            "what_to_learn": st_info["what_to_cover"],
            "tier": tier,
            "purpose": purpose,
            "tier_meaning": tier_meaning,
            "usage_guidance": usage_guidance,
            "resource_title": title,
            "platform_author": creator,
            "url_or_access_reference": url,
            "link_type": link_type,
            "link_verified": "FALSE",
            "notes": notes,
            "checkpoint_text": st_info["checkpoint"],
            "estimated_hours": round(HOURS_PER_STEP, 1),
        })

    resource_rows.sort(key=lambda x: (int(x["step_number"]), x["tier"]))
    if len(resource_rows) != 63:
        raise ValueError(f"Expected 63 playlists (21x3), parsed {len(resource_rows)}")

    # 3. 03_prerequisites.csv (strict Excel step order 1..21)
    prereq_rows: List[Dict[str, Any]] = []
    for sn in sorted(steps.keys()):
        st_info = steps[sn]
        p = STEP_TO_PHASE[sn]
        prev_st = steps.get(sn - 1)
        prev_p = STEP_TO_PHASE.get(sn - 1)
        prereq_rows.append({
            "phase_order": p["phase_order"],
            "phase_id": p["phase_id"],
            "step_number": sn,
            "resource_id": f"AIML-R{sn:02d}A",
            "resource_title": st_info["skill"],
            "prerequisite_kind": "NONE" if sn == 1 else "STEP",
            "prerequisite_resource_id": "" if sn == 1 else f"AIML-R{sn - 1:02d}A",
            "prerequisite_title": "No prerequisites" if not prev_st else prev_st["skill"],
            "prerequisite_phase_id": "" if not prev_p else prev_p["phase_id"],
            "prerequisite_detail": "Maths steps (6-8) may also be studied alongside Steps 2-10, while curriculum order follows Steps 1-21.",
        })

    os.makedirs(output_dir, exist_ok=True)
    files = {
        "01_roadmap.csv": roadmap_rows,
        "02_phase_resources.csv": resource_rows,
        "03_prerequisites.csv": prereq_rows,
    }
    for fname, data in files.items():
        fpath = os.path.join(output_dir, fname)
        with open(fpath, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0].keys()))
            writer.writeheader()
            writer.writerows(data)
    print(
        f"Built AI/ML CSVs in {output_dir}: "
        f"{len(roadmap_rows)} phases, {len(resource_rows)} resources, {len(prereq_rows)} prerequisites"
    )
    return {"phases": len(roadmap_rows), "resources": len(resource_rows), "prerequisites": len(prereq_rows)}


if __name__ == "__main__":
    build()
