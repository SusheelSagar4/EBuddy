"""
Deterministic SDE adaptive routing service (no LLM calls, no question generation).

Evaluates submitted SDE step quiz outcomes, maintains per-student tier ('A' | 'B' | 'C'),
prioritizes learning offers (SWITCH -> RETURN -> RELEARN), and tracks active step revisions.
"""
from __future__ import annotations

import logging
import threading
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from app.config import (
    MIN_TYPE_QUESTIONS,
    RELEARN_BELOW,
    RETURN_AT_OR_ABOVE,
    STREAK_LEN,
    SWITCH_BELOW,
)
from app.db import video_test_persistence
from app.kb.video_test_repo import video_test_repo

logger = logging.getLogger("ebuddy.adaptive_routing")

VALID_TIERS = ("A", "B", "C")
TIER_LABELS: Dict[str, str] = {
    "A": "Tier A — Standard intro",
    "B": "Tier B — Conceptual / alternative explanation",
    "C": "Tier C — Practice-oriented",
}
TIER_MEANINGS: Dict[str, str] = {
    "A": "Standard introduction",
    "B": "Conceptual / alternative explanation",
    "C": "Practice-oriented",
}
KIND_PRIORITY: Dict[str, int] = {
    "switch": 3,
    "return": 2,
    "relearn": 1,
}
# Track-specific steps excluded from adaptive offers and return streaks:
# - SDE: Step 27 (mixed algorithmic patterns), Step 35 (no MCQ test)
# - AI/ML: Step 20 (Projects & Kaggle), Step 21 (Interview preparation)
EXCLUDED_STEPS = frozenset({27, 35})
TRACK_EXCLUDED_STEPS: Dict[str, frozenset[int]] = {
    "sde": frozenset({27, 35}),
    "aiml": frozenset({20, 21}),
}
SUPPORTED_DOMAINS = ("sde", "aiml")
DOMAIN_DISPLAY: Dict[str, str] = {
    "sde": "SDE",
    "aiml": "AI/ML",
}


def _repo():
    import sys
    vts_mod = sys.modules.get("app.services.video_test_service")
    if vts_mod is not None and getattr(vts_mod, "video_test_repo", None) is not None:
        return vts_mod.video_test_repo
    return video_test_repo


class OfferNotFoundError(KeyError):
    pass


class OfferForbiddenError(PermissionError):
    pass


class OfferConflictError(ValueError):
    pass


class RevisionNotFoundError(KeyError):
    pass


_CLOCK_LOCK = threading.Lock()
_LAST_DT: Optional[datetime] = None


def _now_iso() -> str:
    global _LAST_DT
    with _CLOCK_LOCK:
        now = datetime.now(timezone.utc)
        if _LAST_DT is not None and now <= _LAST_DT:
            now = _LAST_DT + timedelta(microseconds=1)
        _LAST_DT = now
        return now.isoformat()


def _parse_iso(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    try:
        dt = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _thresholds_dict() -> Dict[str, Any]:
    return {
        "relearn_below": RELEARN_BELOW,
        "switch_below": SWITCH_BELOW,
        "streak_len": STREAK_LEN,
        "return_at_or_above": RETURN_AT_OR_ABOVE,
        "min_type_questions": MIN_TYPE_QUESTIONS,
    }


class AdaptiveRoutingService:
    """In-memory + PostgreSQL-backed deterministic adaptive routing manager."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._loaded_students: set[str] = set()
        self._tiers: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._offers: Dict[str, Dict[str, Any]] = {}
        self._offers_by_student_domain: Dict[Tuple[str, str], List[str]] = {}
        self._offers_by_student: Dict[str, List[str]] = {}
        self._revisions_by_student_domain: Dict[Tuple[str, str], Dict[int, Dict[str, Any]]] = {}
        self._pre_reset_attempt_ids: Dict[Tuple[str, str], set[str]] = {}

    def reset(self) -> None:
        """Clear in-memory cache (used by tests)."""
        with self._lock:
            self._loaded_students.clear()
            self._tiers.clear()
            self._offers.clear()
            self._offers_by_student_domain.clear()
            self._offers_by_student.clear()
            self._revisions_by_student_domain.clear()
            self._pre_reset_attempt_ids.clear()

    @staticmethod
    def _norm_domain(domain: Optional[str]) -> str:
        d = str(domain or "sde").strip().lower()
        return d if d in SUPPORTED_DOMAINS else "sde"

    def _is_step_excluded(self, domain: str, step: Optional[int], test: Optional[Dict[str, Any]] = None) -> bool:
        if step is None:
            return True
        if int(step) in TRACK_EXCLUDED_STEPS.get(domain, EXCLUDED_STEPS):
            return True
        if test and test.get("test_mode") == "none":
            return True
        return False

    def _ensure_loaded(self, student_id: str, domain: Optional[str] = None) -> None:
        dom = self._norm_domain(domain)
        if student_id not in self._loaded_students:
            tier_rows = video_test_persistence.load_student_tiers(student_id)
            for row in tier_rows:
                rdom = self._norm_domain(row.get("domain"))
                self._tiers[(student_id, rdom)] = {
                    "tier": row.get("tier") if row.get("tier") in VALID_TIERS else "A",
                    "streak_reset_at": row.get("streak_reset_at"),
                }

            offers = video_test_persistence.load_student_offers(student_id)
            all_oids: List[str] = []
            for off in offers:
                oid = off["offer_id"]
                odom = self._norm_domain(off.get("domain"))
                off["domain"] = odom
                self._offers[oid] = off
                all_oids.append(oid)
                self._offers_by_student_domain.setdefault((student_id, odom), []).append(oid)
            self._offers_by_student[student_id] = all_oids

            revs = video_test_persistence.load_student_revisions(student_id)
            for r in revs:
                rdom = self._norm_domain(r.get("domain"))
                r["domain"] = rdom
                self._revisions_by_student_domain.setdefault((student_id, rdom), {})[int(r["step_number"])] = r
            self._loaded_students.add(student_id)

        self._tiers.setdefault((student_id, dom), {"tier": "A", "streak_reset_at": None})
        self._offers_by_student.setdefault(student_id, [])
        self._offers_by_student_domain.setdefault((student_id, dom), [])
        self._revisions_by_student_domain.setdefault((student_id, dom), {})
        self._pre_reset_attempt_ids.setdefault((student_id, dom), set())

    def get_tier(self, student_id: str, domain: str = "sde") -> str:
        dom = self._norm_domain(domain)
        with self._lock:
            self._ensure_loaded(student_id, dom)
            return self._tiers[(student_id, dom)]["tier"]

    def get_pending_offers(self, student_id: str, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            self._ensure_loaded(student_id, domain)
            if domain is not None:
                dom = self._norm_domain(domain)
                oids = self._offers_by_student_domain.get((student_id, dom), [])
            else:
                oids = self._offers_by_student.get(student_id, [])
            return [
                dict(self._offers[oid])
                for oid in oids
                if oid in self._offers and self._offers[oid].get("status") == "pending"
            ]

    def list_offers(self, student_id: str, domain: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._lock:
            self._ensure_loaded(student_id, domain)
            if domain is not None:
                dom = self._norm_domain(domain)
                oids = self._offers_by_student_domain.get((student_id, dom), [])
            else:
                oids = self._offers_by_student.get(student_id, [])
            return [dict(self._offers[oid]) for oid in oids if oid in self._offers]

    def get_active_revision(self, student_id: str, domain: str = "sde") -> Optional[Dict[str, Any]]:
        dom = self._norm_domain(domain)
        with self._lock:
            self._ensure_loaded(student_id, dom)
            revs = self._revisions_by_student_domain.get((student_id, dom), {})
            active = [r for r in revs.values() if r.get("status") == "active"]
            if not active:
                return None
            active.sort(key=lambda r: int(r["step_number"]))
            return dict(active[0])

    @staticmethod
    def _attempt_step_and_domain(att: Dict[str, Any]) -> Tuple[Optional[int], str]:
        repo = _repo()
        test = repo.get_test_by_id(att.get("test_id", "")) or {}
        vmeta = repo.get_video(att.get("video_id", "")) or {}
        step = test.get("step_number") or vmeta.get("step_number")
        domain = test.get("domain") or vmeta.get("domain") or (
            "aiml" if str(att.get("video_id") or "").startswith("AIML-R") else "sde"
        )
        return (int(step) if step is not None else None), str(domain).lower()

    def _qualifying_submitted_attempts(
        self,
        student_id: str,
        submitted_attempts: List[Dict[str, Any]],
        domain: str = "sde",
    ) -> List[Dict[str, Any]]:
        """Return student's submitted attempts for `domain` (newest first) excluding capstone/reset attempts."""
        dom = self._norm_domain(domain)
        repo = _repo()
        with self._lock:
            self._ensure_loaded(student_id, dom)
            reset_iso = self._tiers[(student_id, dom)].get("streak_reset_at")
            reset_dt = _parse_iso(reset_iso)
            pre_reset_ids = self._pre_reset_attempt_ids.get((student_id, dom), set())

        qualifying: List[Tuple[datetime, int, Dict[str, Any]]] = []
        for idx, att in enumerate(submitted_attempts):
            if att.get("student_id") and att.get("student_id") != student_id:
                continue
            if att.get("status") != "submitted" or att.get("score_percentage") is None:
                continue
            aid = att.get("attempt_id")
            if aid and aid in pre_reset_ids:
                continue
            step, att_dom = self._attempt_step_and_domain(att)
            test = repo.get_test_by_id(att.get("test_id", "")) or {}
            if att_dom != dom or self._is_step_excluded(dom, step, test):
                continue
            sub_dt = _parse_iso(att.get("submitted_at")) or _parse_iso(att.get("started_at")) or datetime.min.replace(tzinfo=timezone.utc)
            if reset_dt is not None and sub_dt <= reset_dt:
                continue
            qualifying.append((sub_dt, -idx, att))

        qualifying.sort(key=lambda row: (row[0], row[1]), reverse=True)
        return [row[2] for row in qualifying]

    def compute_streak(
        self,
        student_id: str,
        submitted_attempts: List[Dict[str, Any]],
        domain: str = "sde",
    ) -> int:
        """Count trailing consecutive qualifying submitted tests in `domain` at >= RETURN_AT_OR_ABOVE since last reset."""
        dom = self._norm_domain(domain)
        qualifying = self._qualifying_submitted_attempts(student_id, submitted_attempts, domain=dom)
        streak = 0
        for att in qualifying:
            if float(att["score_percentage"]) >= RETURN_AT_OR_ABOVE:
                streak += 1
            else:
                break
        return streak

    def get_adaptive_state(
        self,
        student_id: str,
        submitted_attempts: Optional[List[Dict[str, Any]]] = None,
        domain: str = "sde",
    ) -> Dict[str, Any]:
        dom = self._norm_domain(domain)
        with self._lock:
            self._ensure_loaded(student_id, dom)
            tier = self._tiers[(student_id, dom)]["tier"]
            reset_at = self._tiers[(student_id, dom)].get("streak_reset_at")
            pending = self.get_pending_offers(student_id, domain=dom)
            active_rev = self.get_active_revision(student_id, domain=dom)
            all_revs = [
                dict(r) for _, r in sorted(self._revisions_by_student_domain.get((student_id, dom), {}).items())
            ]
        attempts = submitted_attempts
        if attempts is None:
            attempts = video_test_persistence.load_student_attempts(student_id)
        streak = self.compute_streak(student_id, attempts, domain=dom)
        return {
            "student_id": student_id,
            "domain": dom,
            "tier": tier,
            "tier_label": TIER_LABELS.get(tier, TIER_LABELS["A"]),
            "tier_meaning": TIER_MEANINGS.get(tier, TIER_MEANINGS["A"]),
            "streak_count": streak,
            "streak_target": STREAK_LEN,
            "streak_reset_at": reset_at,
            "pending_offer": pending[0] if pending else None,
            "pending_offers": pending,
            "active_revision": active_rev,
            "revisions": all_revs,
            "thresholds": _thresholds_dict(),
        }

    def get_planner_context(
        self,
        student_id: str,
        tests_summary: Optional[List[Dict[str, Any]]] = None,
        domain: str = "sde",
    ) -> Dict[str, Any]:
        """Lightweight snapshot for Planner._plan_track and buddy endpoints."""
        dom = self._norm_domain(domain)
        with self._lock:
            self._ensure_loaded(student_id, dom)
            tier = self._tiers[(student_id, dom)]["tier"]
            active_rev = self.get_active_revision(student_id, domain=dom)
            pending = self.get_pending_offers(student_id, domain=dom)

        completed_steps: Dict[int, Optional[str]] = {}
        if tests_summary is not None:
            for t in tests_summary:
                sn = t.get("step_number")
                if sn is not None and (t.get("attempt_count") or 0) > 0:
                    completed_steps[int(sn)] = t.get("latest_submitted_tier") or "A"

        return {
            "domain": dom,
            "tier": tier,
            "tier_label": TIER_LABELS.get(tier, TIER_LABELS["A"]),
            "active_revision": active_rev,
            "pending_offer": pending[0] if pending else None,
            "pending_offers": pending,
            "completed_steps": completed_steps,
        }

    def evaluate_submission(
        self,
        student_id: str,
        att: Dict[str, Any],
        submitted_attempts: List[Dict[str, Any]],
        subtopic_breakdown: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Evaluate a newly submitted attempt against deterministic priority rules:
        1. Lift any active revision matching this step_number.
        2. Ignore steps 27 and 35 (and non-SDE tests) for offers & streaks.
        3. Evaluate candidates in strict order: SWITCH -> RETURN -> RELEARN.
        4. Avoid duplicate pending same (student, kind); higher priority expires older lower-priority pending offers.
        """
        step, domain = self._attempt_step_and_domain(att)
        if domain not in SUPPORTED_DOMAINS or step is None:
            return None

        test = _repo().get_test_by_id(att.get("test_id", "")) or {}
        with self._lock:
            self._ensure_loaded(student_id, domain)
            # Re-attempting/submitting the step under revision completes the revision automatically
            revs = self._revisions_by_student_domain.setdefault((student_id, domain), {})
            if step in revs and revs[step].get("status") == "active":
                revs[step]["status"] = "done"
                revs[step]["updated_at"] = _now_iso()
                video_test_persistence.upsert_student_revision(
                    student_id=student_id,
                    step_number=step,
                    status="done",
                    weak_subtopics=revs[step].get("weak_subtopics", []),
                    source_offer_id=revs[step].get("source_offer_id"),
                    domain=domain,
                )

            if self._is_step_excluded(domain, step, test):
                return None

            current_tier = self._tiers[(student_id, domain)]["tier"]
            score_pct = float(att.get("score_percentage") or 0.0)
            conceptual_pct = att.get("conceptual_pct")
            applied_pct = att.get("applied_pct")
            vmeta = _repo().get_video(att.get("video_id", "")) or {}
            topic = vmeta.get("topic_skill") or test.get("title") or f"Step {step}"

            weak_subtopics = [
                str(s["sub_topic"])
                for s in (subtopic_breakdown or [])
                if s.get("sub_topic") and float(s.get("accuracy_percentage", 0.0)) < 70.0
            ]

            candidate: Optional[Dict[str, Any]] = None
            qualifying = self._qualifying_submitted_attempts(student_id, submitted_attempts, domain=domain)

            # Priority 1: SWITCH — requires EXACTLY STREAK_LEN qualifying attempts post-reset, all < SWITCH_BELOW
            if len(qualifying) >= STREAK_LEN:
                window = qualifying[:STREAK_LEN]
                c_low_all = all(
                    a.get("conceptual_pct") is not None and float(a["conceptual_pct"]) < SWITCH_BELOW
                    for a in window
                )
                a_low_all = all(
                    a.get("applied_pct") is not None and float(a["applied_pct"]) < SWITCH_BELOW
                    for a in window
                )
                overall_low_all = all(
                    float(a.get("score_percentage") or 0.0) < SWITCH_BELOW
                    and (
                        a.get("conceptual_pct") is None
                        or a.get("applied_pct") is None
                        or (float(a["conceptual_pct"]) < SWITCH_BELOW or float(a["applied_pct"]) < SWITCH_BELOW)
                    )
                    for a in window
                )
                c_vals = [float(a["conceptual_pct"]) for a in window if a.get("conceptual_pct") is not None]
                a_vals = [float(a["applied_pct"]) for a in window if a.get("applied_pct") is not None]
                avg_c = (sum(c_vals) / len(c_vals)) if c_vals else None
                avg_a = (sum(a_vals) / len(a_vals)) if a_vals else None

                switch_target: Optional[str] = None
                switch_reason: Optional[str] = None
                if c_low_all and a_low_all:
                    if (avg_c or 0.0) <= (avg_a or 0.0):
                        switch_target = "B"
                        switch_reason = (
                            f"Your last {STREAK_LEN} tests were below {int(SWITCH_BELOW)}%, mostly in conceptual questions. "
                            f"Tier B has concept-focused videos."
                        )
                    else:
                        switch_target = "C"
                        switch_reason = (
                            f"Your last {STREAK_LEN} tests were below {int(SWITCH_BELOW)}%, mostly in applied questions. "
                            f"Tier C has practice-focused videos."
                        )
                elif c_low_all:
                    switch_target = "B"
                    switch_reason = (
                        f"Your last {STREAK_LEN} tests were below {int(SWITCH_BELOW)}%, mostly in conceptual questions. "
                        f"Tier B has concept-focused videos."
                    )
                elif a_low_all:
                    switch_target = "C"
                    switch_reason = (
                        f"Your last {STREAK_LEN} tests were below {int(SWITCH_BELOW)}%, mostly in applied questions. "
                        f"Tier C has practice-focused videos."
                    )
                elif overall_low_all:
                    if avg_c is not None and avg_a is not None:
                        switch_target = "B" if avg_c <= avg_a else "C"
                    elif avg_c is not None and avg_c < SWITCH_BELOW:
                        switch_target = "B"
                    elif avg_a is not None and avg_a < SWITCH_BELOW:
                        switch_target = "C"
                    else:
                        switch_target = "B" if current_tier != "B" else "C"
                    focus_label = "conceptual" if switch_target == "B" else "applied"
                    tier_desc = "concept-focused videos" if switch_target == "B" else "practice-focused videos"
                    switch_reason = (
                        f"Your last {STREAK_LEN} tests were below {int(SWITCH_BELOW)}%, mostly in {focus_label} questions. "
                        f"Tier {switch_target} has {tier_desc}."
                    )

                if switch_target and switch_target != current_tier:
                    candidate = {
                        "kind": "switch",
                        "step_number": step,
                        "payload": {
                            "from_tier": current_tier,
                            "target_tier": switch_target,
                            "target_tier_label": TIER_LABELS[switch_target],
                            "step_number": step,
                            "topic": topic,
                            "streak_count": STREAK_LEN,
                            "score_percentage": score_pct,
                            "conceptual_pct": conceptual_pct,
                            "applied_pct": applied_pct,
                            "weak_subtopics": weak_subtopics,
                            "reason": switch_reason,
                        },
                    }

            # Priority 2: RETURN — on Tier B/C with EXACTLY STREAK_LEN qualifying attempts post-reset, all >= RETURN_AT_OR_ABOVE
            if candidate is None and current_tier != "A" and len(qualifying) >= STREAK_LEN:
                window = qualifying[:STREAK_LEN]
                if all(float(a["score_percentage"]) >= RETURN_AT_OR_ABOVE for a in window):
                    candidate = {
                        "kind": "return",
                        "step_number": step,
                        "payload": {
                            "from_tier": current_tier,
                            "target_tier": "A",
                            "target_tier_label": TIER_LABELS["A"],
                            "step_number": step,
                            "topic": topic,
                            "streak_count": STREAK_LEN,
                            "score_percentage": score_pct,
                            "reason": (
                                f"Your last {STREAK_LEN} tests scored {int(RETURN_AT_OR_ABOVE)}%+ on Tier {current_tier}. "
                                f"Tier A resumes the standard intro track."
                            ),
                        },
                    }

            # Priority 3: RELEARN (single attempt strictly below RELEARN_BELOW)
            if candidate is None and score_pct < RELEARN_BELOW:
                sub_note = f" Weak sub-topics: {', '.join(weak_subtopics[:4])}." if weak_subtopics else ""
                candidate = {
                    "kind": "relearn",
                    "step_number": step,
                    "payload": {
                        "step_number": step,
                        "topic": topic,
                        "score_percentage": score_pct,
                        "weak_subtopics": weak_subtopics,
                        "reason": (
                            f"You scored {score_pct:.0f}% (below {int(RELEARN_BELOW)}%) on Step {step} ({topic}). "
                            f"Revise these topics before moving ahead.{sub_note}"
                        ),
                    },
                }

            if candidate is None:
                return None

            cand_kind = candidate["kind"]
            cand_prio = KIND_PRIORITY[cand_kind]
            pending = self.get_pending_offers(student_id, domain=domain)

            # Never create duplicate pending same (student, domain, kind), and do not emit lower priority beneath an active higher one
            for p in pending:
                p_kind = p.get("kind", "")
                if p_kind == cand_kind:
                    return None
                if KIND_PRIORITY.get(p_kind, 0) > cand_prio:
                    return None

            # Higher priority expires older lower-priority pending offers (without resetting streak)
            now = _now_iso()
            for p in pending:
                if KIND_PRIORITY.get(p.get("kind", ""), 0) < cand_prio:
                    pid = p["offer_id"]
                    self._offers[pid]["status"] = "expired"
                    self._offers[pid]["resolved_at"] = now
                    video_test_persistence.update_student_offer_status(pid, "expired", now)

            offer_id = f"OFR_{uuid.uuid4().hex[:12].upper()}"
            offer = {
                "offer_id": offer_id,
                "student_id": student_id,
                "domain": domain,
                "kind": cand_kind,
                "step_number": candidate["step_number"],
                "payload": candidate["payload"],
                "status": "pending",
                "source_attempt_id": att.get("attempt_id"),
                "created_at": now,
                "resolved_at": None,
            }
            self._offers[offer_id] = offer
            self._offers_by_student.setdefault(student_id, []).insert(0, offer_id)
            self._offers_by_student_domain.setdefault((student_id, domain), []).insert(0, offer_id)
            video_test_persistence.insert_student_offer(offer)
            return dict(offer)

    def _get_owned_offer(self, student_id: str, offer_id: str) -> Dict[str, Any]:
        self._ensure_loaded(student_id)
        off = self._offers.get(offer_id)
        if not off:
            raise OfferNotFoundError(f"Offer {offer_id} not found")
        if off.get("student_id") != student_id:
            raise OfferForbiddenError("You do not have access to this offer")
        return off

    def _mark_streak_reset(
        self,
        student_id: str,
        resolved_at: str,
        submitted_attempts: Optional[List[Dict[str, Any]]] = None,
        domain: str = "sde",
    ) -> None:
        dom = self._norm_domain(domain)
        self._ensure_loaded(student_id, dom)
        self._tiers[(student_id, dom)]["streak_reset_at"] = resolved_at
        if submitted_attempts:
            seen = self._pre_reset_attempt_ids.setdefault((student_id, dom), set())
            for a in submitted_attempts:
                if a.get("status") == "submitted" and a.get("attempt_id"):
                    _, adom = self._attempt_step_and_domain(a)
                    if adom == dom:
                        seen.add(a["attempt_id"])
        video_test_persistence.upsert_student_tier(
            student_id=student_id,
            tier=self._tiers[(student_id, dom)]["tier"],
            streak_reset_at=resolved_at,
            domain=dom,
        )

    @staticmethod
    def _rebuild_plan_non_fatal(student_id: str, trigger: str, reason: str) -> None:
        try:
            from app.services.onboarding_service import onboarding_service
            from app.services.plan_service import plan_service

            if student_id not in onboarding_service.students or student_id not in onboarding_service.goals:
                return
            plan_service.create_or_update_plan(
                student_id,
                trigger=trigger,
                reasons=[reason],
            )
        except Exception as exc:
            logger.warning("Non-fatal error updating plan after adaptive action for %s: %s", student_id, exc)

    def accept_offer(
        self,
        student_id: str,
        offer_id: str,
        submitted_attempts: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            off = self._get_owned_offer(student_id, offer_id)
            if off.get("status") != "pending":
                raise OfferConflictError(f"Offer {offer_id} is already {off.get('status')}")

            now = _now_iso()
            dom = self._norm_domain(off.get("domain"))
            self._ensure_loaded(student_id, dom)
            off["status"] = "accepted"
            off["resolved_at"] = now
            video_test_persistence.update_student_offer_status(offer_id, "accepted", now)

            kind = off["kind"]
            payload = off.get("payload") or {}
            msg = ""
            plan_reason = ""
            dom_label = DOMAIN_DISPLAY.get(dom, dom.upper())

            if kind in ("switch", "return"):
                target_tier = payload.get("target_tier") or "A"
                if target_tier not in VALID_TIERS:
                    target_tier = "A"
                self._tiers[(student_id, dom)]["tier"] = target_tier
                msg = (
                    f"Switched upcoming {dom_label} steps to {TIER_LABELS[target_tier]}."
                    if kind == "switch"
                    else f"Returned upcoming {dom_label} steps to {TIER_LABELS['A']}."
                )
                plan_reason = msg
            elif kind == "relearn":
                step_num = int(off.get("step_number") or payload.get("step_number") or 1)
                weak = list(payload.get("weak_subtopics") or [])
                rev = {
                    "student_id": student_id,
                    "domain": dom,
                    "step_number": step_num,
                    "status": "active",
                    "weak_subtopics": weak,
                    "source_offer_id": offer_id,
                    "updated_at": now,
                }
                self._revisions_by_student_domain.setdefault((student_id, dom), {})[step_num] = rev
                video_test_persistence.upsert_student_revision(
                    student_id=student_id,
                    step_number=step_num,
                    status="active",
                    weak_subtopics=weak,
                    source_offer_id=offer_id,
                    domain=dom,
                )
                msg = f"Step {step_num} marked for Revision; later steps placed On hold until you finish revising."
                plan_reason = msg

            self._mark_streak_reset(student_id, now, submitted_attempts=submitted_attempts, domain=dom)

        self._rebuild_plan_non_fatal(student_id, f"adaptive:{kind}_accepted", plan_reason)
        state = self.get_adaptive_state(student_id, submitted_attempts=submitted_attempts, domain=dom)
        return {
            "offer": dict(off),
            "domain": dom,
            "tier": state["tier"],
            "tier_label": state["tier_label"],
            "active_revision": state["active_revision"],
            "streak_count": state["streak_count"],
            "message": msg,
        }

    def decline_offer(
        self,
        student_id: str,
        offer_id: str,
        submitted_attempts: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            off = self._get_owned_offer(student_id, offer_id)
            if off.get("status") != "pending":
                raise OfferConflictError(f"Offer {offer_id} is already {off.get('status')}")

            now = _now_iso()
            dom = self._norm_domain(off.get("domain"))
            off["status"] = "declined"
            off["resolved_at"] = now
            video_test_persistence.update_student_offer_status(offer_id, "declined", now)
            self._mark_streak_reset(student_id, now, submitted_attempts=submitted_attempts, domain=dom)

        state = self.get_adaptive_state(student_id, submitted_attempts=submitted_attempts, domain=dom)
        return {
            "offer": dict(off),
            "domain": dom,
            "tier": state["tier"],
            "tier_label": state["tier_label"],
            "active_revision": state["active_revision"],
            "streak_count": state["streak_count"],
            "message": "Offer declined. Continuing on your current roadmap.",
        }

    def complete_revision(
        self,
        student_id: str,
        step_number: Optional[int] = None,
        action: str = "done_revising",
        submitted_attempts: Optional[List[Dict[str, Any]]] = None,
        domain: str = "sde",
    ) -> Dict[str, Any]:
        """Lift an active step revision ('Done revising, continue' / 'Move ahead') and unhold later steps."""
        dom = self._norm_domain(domain)
        with self._lock:
            self._ensure_loaded(student_id, dom)
            revs = self._revisions_by_student_domain.get((student_id, dom), {})
            if step_number is not None:
                rev = revs.get(int(step_number))
                if not rev or rev.get("status") != "active":
                    raise RevisionNotFoundError(f"No active revision found for step {step_number}")
            else:
                active = [r for r in revs.values() if r.get("status") == "active"]
                if not active:
                    raise RevisionNotFoundError("No active revision to complete")
                active.sort(key=lambda r: int(r["step_number"]))
                rev = active[0]

            now = _now_iso()
            rev["status"] = "done"
            rev["updated_at"] = now
            snum = int(rev["step_number"])
            video_test_persistence.upsert_student_revision(
                student_id=student_id,
                step_number=snum,
                status="done",
                weak_subtopics=rev.get("weak_subtopics", []),
                source_offer_id=rev.get("source_offer_id"),
                domain=dom,
            )

        msg = (
            f"Completed revision for Step {snum}; later steps are unlocked."
            if action != "move_ahead"
            else f"Moved ahead past Step {snum} revision; later steps are unlocked."
        )
        self._rebuild_plan_non_fatal(student_id, "adaptive:revision_done", msg)
        state = self.get_adaptive_state(student_id, submitted_attempts=submitted_attempts, domain=dom)
        return {
            "revision": dict(rev),
            "domain": dom,
            "tier": state["tier"],
            "tier_label": state["tier_label"],
            "active_revision": state["active_revision"],
            "message": msg,
        }


adaptive_routing_service = AdaptiveRoutingService()
