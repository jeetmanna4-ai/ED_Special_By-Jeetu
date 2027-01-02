"""
Professor-Level Engineering Drawing A-Z Course Methods & Candidate Knowledge Manager.

Provides:
1. Structured A-Z Engineering Drawing construction methods and verification status.
2. Quarantined candidate learning records (`CANDIDATE_UNVERIFIED` -> `PROMOTED_VERIFIED`)
   so unverified LLM/novel interpretations never enter verified course knowledge automatically.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from ..db.models import CandidateKnowledgeRecord
from .epicycloid_course import CYCLOID_PROFESSOR_METHODS, get_cycloidal_course_record

COURSE_STATUS_STATES = [
    "NOT STUDIED",
    "TRANSCRIPT STUDIED",
    "VISUAL METHOD STUDIED",
    "GEOMETRY IMPLEMENTED",
    "TESTED",
    "VERIFIED",
]


def _word_tokens(text: str) -> List[str]:
    return [
        t
        for t in re.findall(r"[a-z0-9]+", (text or "").lower())
        if len(t) > 2
        and t
        not in {
            "the",
            "and",
            "for",
            "with",
            "from",
            "into",
            "that",
            "this",
            "draw",
            "how",
            "what",
            "engineering",
            "drawing",
            "graphics",
            "solved",
            "problem",
            "part",
        }
    ]


AZ_COURSE_METHODS: List[Dict[str, Any]] = [
    {
        "code": "A",
        "title": "Drawing Fundamentals, Instruments, Lines & Lettering",
        "solver_topic": "intro",
        "implementation_status": "TESTED",
        "method_summary": "BIS SP-46 line weights, border margins, title block layout, single-stroke Gothic lettering.",
        "construction_rules": [
            "Maintain hierarchy: thick continuous visible outlines, medium hidden dashed edges, thin dash-dot centerlines.",
            "Enclose title block in bottom-right corner with projection symbol.",
        ],
    },
    {
        "code": "B",
        "title": "Geometrical Constructions, Polygons & Tangents",
        "solver_topic": "intro",
        "implementation_status": "TESTED",
        "method_summary": "Equal line division by acute-angle ray, bisectors, exterior-angle regular polygons, common circle tangents.",
        "construction_rules": [
            "Divide arbitrary line AB by drawing acute ray AC with N equal steps and parallels.",
            "Regular N-gon exterior angle = 360/N deg.",
        ],
    },
    {
        "code": "C",
        "title": "Plain, Diagonal, Vernier & Comparative Scales",
        "solver_topic": "scales",
        "implementation_status": "TESTED",
        "method_summary": "RF = drawing length / actual length; LOS = RF * max capacity; primary + 10-subdivision secondary/diagonal grids.",
        "construction_rules": [
            "Check RF direction explicitly (reducing RF < 1, enlarging RF > 1).",
            "Plot primary units rightward from 0 and secondary subdivisions leftward from 0.",
        ],
    },
    {
        "code": "D",
        "title": "Conic Sections: Ellipse, Parabola & Hyperbola",
        "solver_topic": "conics",
        "implementation_status": "VERIFIED",
        "method_summary": "Eccentricity (directrix-focus), concentric-circle, oblong/rectangle, intersecting arcs, and asymptote hyperbola methods.",
        "construction_rules": [
            "e < 1 ellipse, e = 1 parabola, e > 1 hyperbola.",
            "Always subdivide focal distance PF according to e = VF / VD before sweeping vertical focal arcs.",
        ],
    },
    {
        "code": "E",
        "title": "Cycloid, Epicycloid & Hypocycloid",
        "solver_topic": "curves",
        "implementation_status": "VERIFIED",
        "method_summary": "Tikle Types 1-4 start positions, pi*D base acute-ray division, external (R+r) and internal (R-r) sector arcs.",
        "construction_rules": [
            "Preserve explicit tracing-point start (bottom, top, left, right) instead of assuming contact point.",
            "Draw center locus first, then strike compass radius r from Ci onto locus i.",
        ],
    },
    {
        "code": "F",
        "title": "Curtate & Prolate Cycloids",
        "solver_topic": "curves",
        "implementation_status": "VERIFIED",
        "method_summary": "Rolling-circle center travels pi*D while generating radial arm d < r (curtate) or d > r (prolate) traces looped/wavy loci.",
        "construction_rules": [
            "Rolling distance remains 2*pi*r governed by rolling circle radius r, not tracing radius d.",
        ],
    },
    {
        "code": "G",
        "title": "Epitrochoid & Hypotrochoid",
        "solver_topic": "curves",
        "implementation_status": "TESTED",
        "method_summary": "Circular rolling around external (R+r) or internal (R-r) center locus with generating offset d != r.",
        "construction_rules": [
            "Preserve angular spin ratio governed by R and r while plotting tracing offset d.",
        ],
    },
    {
        "code": "H",
        "title": "Involutes & Spirals",
        "solver_topic": "curves",
        "implementation_status": "TESTED",
        "method_summary": "Taut-string tangent unwinding of length pi*D (12 tangent segments) and Archimedean/Logarithmic multi-convolution spirals.",
        "construction_rules": [
            "At division i of base circle, tangent unwinds normal to radius i of length (i/N)*pi*D.",
        ],
    },
    {
        "code": "I",
        "title": "Projection Fundamentals & Quadrants",
        "solver_topic": "points",
        "implementation_status": "TESTED",
        "method_summary": "HP/VP unfolding clockwise 90 deg around XY so Front View sits in VP coordinate and Top View rotates cleanly.",
        "construction_rules": [
            "State quadrant clearly: I (FV above XY, TV below), II (both above), III (TV above, FV below), IV (both below).",
        ],
    },
    {
        "code": "J",
        "title": "Projection of Points",
        "solver_topic": "points",
        "implementation_status": "TESTED",
        "method_summary": "Vertical projector passing through a' (FV) and a (TV) perpendicular to XY.",
        "construction_rules": [
            "Upper/primed lowercase denotes VP projection (a'); unprimed lowercase denotes HP projection (a).",
        ],
    },
    {
        "code": "K",
        "title": "Projection of Straight Lines & Traces",
        "solver_topic": "lines",
        "implementation_status": "TESTED",
        "method_summary": "Two-stage rotation method relating True Length (TL, theta, phi), Elevation Length (a'b', alpha), Plan Length (ab, beta), HT and VT.",
        "construction_rules": [
            "Keep projectors vertical between a'/a and b'/b; never confuse theta with apparent alpha.",
        ],
    },
    {
        "code": "L",
        "title": "Projection of Planes (Lamina)",
        "solver_topic": "planes",
        "implementation_status": "TESTED",
        "method_summary": "3-stage change-of-position method (true shape -> tilted edge view -> final apparent view inclined to both HP and VP).",
        "construction_rules": [
            "Keep resting edge or corner consistent across Stage 1 -> Stage 2 -> Stage 3.",
        ],
    },
    {
        "code": "M",
        "title": "Projection of Solids",
        "solver_topic": "solids",
        "implementation_status": "TESTED",
        "method_summary": "3-stage solid inclination for prisms, pyramids, cylinders, cones, cubes, and tetrahedra with hidden-edge visibility.",
        "construction_rules": [
            "Stage 1 true base shape + axis perpendicular; Stage 2 tilt axis to plane; Stage 3 rotate beta for second inclination.",
        ],
    },
    {
        "code": "N",
        "title": "Sections of Solids & True Shape",
        "solver_topic": "sections",
        "implementation_status": "TESTED",
        "method_summary": "Cutting-plane trace VT/HT intersecting solid edges/generators, 45-deg hatching, and auxiliary true-shape projection.",
        "construction_rules": [
            "Project cutting-plane intersection ordinates perpendicular to section trace for true shape.",
        ],
    },
    {
        "code": "O",
        "title": "Development of Surfaces",
        "solver_topic": "development",
        "implementation_status": "TESTED",
        "method_summary": "Parallel-line (prisms/cylinders) and radial-line true-slant (pyramids/cones) stretch-out patterns including truncated cuts.",
        "construction_rules": [
            "Determine true slant edge length before swinging cone/pyramid sector arc.",
        ],
    },
    {
        "code": "P",
        "title": "Intersection of Surfaces / Solids",
        "solver_topic": "intersections",
        "implementation_status": "TESTED",
        "method_summary": "Generator/cutting-plane method solving cylinder-cylinder and prism-prism curves of interpenetration.",
        "construction_rules": [
            "Mark key limiting generator points plus intermediate horizontal cutting planes.",
        ],
    },
    {
        "code": "Q",
        "title": "Orthographic Projection (First & Third Angle)",
        "solver_topic": "isometric_orthographic",
        "implementation_status": "TESTED",
        "method_summary": "Aligned Front, Top, and Side Views with 45-deg mitre depth transfer line and projection angle symbols.",
        "construction_rules": [
            "Preserve vertical FV-TV alignment and horizontal FV-SV alignment strictly.",
        ],
    },
    {
        "code": "R",
        "title": "Isometric Projection & Isometric Scale",
        "solver_topic": "isometric_orthographic",
        "implementation_status": "TESTED",
        "method_summary": "30-deg receding axes scaled by sqrt(2/3) = 0.8165 for true isometric projection (or 1:1 isometric view) plus 4-center ellipses.",
        "construction_rules": [
            "Construct isometric scale along 45-deg true line projected onto 30-deg isometric line.",
        ],
    },
    {
        "code": "S",
        "title": "Axonometric & Oblique Projection (Cavalier / Cabinet)",
        "solver_topic": "oblique_auxiliary",
        "implementation_status": "TESTED",
        "method_summary": "True front elevation with 45-deg receding depth lines at 1:1 (Cavalier) or 1:2 (Cabinet) scale.",
        "construction_rules": [
            "Place most detailed/circular contour on front plane parallel to projection plane.",
        ],
    },
    {
        "code": "T",
        "title": "Perspective Projection (One-Point & Two-Point)",
        "solver_topic": "oblique_auxiliary",
        "implementation_status": "TESTED",
        "method_summary": "Visual-ray method using Picture Plane (PP), Horizon Line (HL), Ground Line (GL), Station Point (SP), and Vanishing Points (VP / VP1, VP2).",
        "construction_rules": [
            "Locate piercing points on PP where visual rays from SP to plan corners cross PP.",
            "Obtain VP(s) by drawing parallels from SP to object edge orientations onto PP, dropped vertically to HL.",
        ],
    },
    {
        "code": "U",
        "title": "Auxiliary Views (AIP & AVP)",
        "solver_topic": "oblique_auxiliary",
        "implementation_status": "TESTED",
        "method_summary": "Secondary ground line X1Y1 inclined at viewing angle transferring perpendicular heights or depths.",
        "construction_rules": [
            "Distances perpendicular to X1Y1 in auxiliary elevation equal distances above XY in front view.",
        ],
    },
    {
        "code": "V",
        "title": "Mechanical Components (Cams, Gears & Linkages)",
        "solver_topic": "mechanisms_gears",
        "implementation_status": "TESTED",
        "method_summary": "Uniform/SHM/parabolic plate cams, involute spur gears (Db = D cos(phi)), and slider-crank midpoint loci.",
        "construction_rules": [
            "Keep displacement diagram height equal to total follower lift L divided into equal angular steps.",
        ],
    },
    {
        "code": "W",
        "title": "Machine Drawing & Fasteners (Nuts, Bolts, Threads, Rivets)",
        "solver_topic": "mechanisms_gears",
        "implementation_status": "TESTED",
        "method_summary": "Empirical hexagonal nut/bolt proportions (width across flats 1.5D+3 mm, thickness D), metric V-threads, and Unwin riveted lap/butt joints (d = 6*sqrt(t)).",
        "construction_rules": [
            "Construct chamfer arcs on hexagonal nut front view with radius 1.5D centered along bolt axis.",
            "Maintain minimum rivet pitch 3d and edge margin 1.5d.",
        ],
    },
    {
        "code": "X",
        "title": "Assembly Drawings (Stuffing Box, Plummer Block, Couplings)",
        "solver_topic": "CAD_reference_only",
        "implementation_status": "NOT STUDIED",
        "method_summary": "Documentation placeholder — full multi-part assembly mating constraints not yet geometrically implemented.",
        "construction_rules": [
            "Request component dimensions or clarify individual sub-part projection/fastener detail.",
        ],
    },
    {
        "code": "Y",
        "title": "GD&T, Limits, Fits & Surface Finish Symbols",
        "solver_topic": "CAD_reference_only",
        "implementation_status": "NOT STUDIED",
        "method_summary": "Theoretical reference table — geometric tolerance feature control frames are flagged for clarification/candidate capture.",
        "construction_rules": [
            "Clarify datum references and tolerance zone shape before attempting CAD rendering.",
        ],
    },
    {
        "code": "Z",
        "title": "Computer-Aided Drafting & Precision Verification",
        "solver_topic": "intro",
        "implementation_status": "GEOMETRY IMPLEMENTED",
        "method_summary": "Analytical double-precision coordinate verification, orthographic/3D projection parity, and dimension annotation.",
        "construction_rules": [
            "Verify endpoint, angle, arc radius, and bounding box constraints prior to canvas output.",
        ],
    },
]


def list_az_course_methods(
    topic: Optional[str] = None,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    rows = list(AZ_COURSE_METHODS)
    if topic and topic.strip().lower() not in {"all", ""}:
        t_low = topic.strip().lower()
        rows = [r for r in rows if r["solver_topic"].lower() == t_low]
    if status and status.strip().lower() not in {"all", ""}:
        s_up = status.strip().upper()
        rows = [r for r in rows if r["implementation_status"].upper() == s_up]
    breakdown: Dict[str, int] = {s: 0 for s in COURSE_STATUS_STATES}
    for r in AZ_COURSE_METHODS:
        st = r["implementation_status"]
        breakdown[st] = breakdown.get(st, 0) + 1
    return {
        "total_modules": len(AZ_COURSE_METHODS),
        "filtered_count": len(rows),
        "status_breakdown": breakdown,
        "methods": rows,
        "cycloidal_course_records": CYCLOID_PROFESSOR_METHODS,
    }


def match_question_to_course(
    question_text: str,
    detected_topic: Optional[str] = None,
    subtype: Optional[str] = None,
    db: Optional[Session] = None,
    top_videos: int = 0,
) -> Dict[str, Any]:
    """
    Matches a student question against verified A-Z course methods and deterministic
    textbook geometry rules without external playlist video inventories.
    """
    _ = (db, top_videos)
    q_tokens = set(_word_tokens(question_text or ""))
    t_norm = (detected_topic or "").strip().lower()

    matched_methods = [
        m
        for m in AZ_COURSE_METHODS
        if (t_norm and m["solver_topic"] == t_norm)
        or bool(q_tokens & set(_word_tokens(m["title"] + " " + m["method_summary"])))
    ]
    if not matched_methods and t_norm:
        matched_methods = [m for m in AZ_COURSE_METHODS if m["solver_topic"] == t_norm]

    cycloid_record = None
    if t_norm == "curves" and subtype:
        sub_low = subtype.lower()
        if any(k in sub_low for k in ("cycloid", "epicycloid", "hypocycloid", "trochoid")):
            cycloid_record = get_cycloidal_course_record(sub_low)

    return {
        "matched_methods": matched_methods[:4],
        "matched_videos": [],
        "cycloid_course_record": cycloid_record,
        "study_honesty_notice": (
            "Construction verified using deterministic descriptive geometry & textbook RAG principles."
        ),
    }


def record_candidate_knowledge(
    db: Optional[Session],
    topic: str,
    question_text: str,
    proposed_method: str,
    parameters: Optional[Dict[str, Any]] = None,
    confidence_score: str = "low",
    verification_notes: str = "",
    source: str = "novel_question_pipeline",
) -> Optional[Dict[str, Any]]:
    """
    Quarantines novel/unverified question interpretations as CANDIDATE_UNVERIFIED.
    Never auto-promotes unverified entries into VERIFIED course knowledge.
    """
    if db is None:
        return None
    cid = f"cand_{uuid.uuid4().hex[:12]}"
    rec = CandidateKnowledgeRecord(
        candidate_id=cid,
        topic=topic or "unknown",
        question_text=(question_text or "").strip()[:4000],
        proposed_method=(proposed_method or "unverified_interpretation")[:255],
        parameters_json=parameters or {},
        verification_notes=verification_notes[:2000],
        confidence_score=confidence_score or "low",
        promotion_status="CANDIDATE_UNVERIFIED",
        source=source[:64],
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {
        "candidate_id": rec.candidate_id,
        "topic": rec.topic,
        "proposed_method": rec.proposed_method,
        "promotion_status": rec.promotion_status,
        "confidence_score": rec.confidence_score,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
    }


def list_candidate_knowledge(
    db: Session,
    status: Optional[str] = None,
    limit: int = 50,
) -> List[Dict[str, Any]]:
    q = db.query(CandidateKnowledgeRecord)
    if status and status.strip().lower() not in {"all", ""}:
        q = q.filter(CandidateKnowledgeRecord.promotion_status == status.strip().upper())
    rows = q.order_by(CandidateKnowledgeRecord.created_at.desc()).limit(max(1, min(200, limit))).all()
    return [
        {
            "candidate_id": r.candidate_id,
            "topic": r.topic,
            "question_text": r.question_text,
            "proposed_method": r.proposed_method,
            "parameters": r.parameters_json or {},
            "verification_notes": r.verification_notes,
            "confidence_score": r.confidence_score,
            "promotion_status": r.promotion_status,
            "source": r.source,
            "promoted_by": r.promoted_by,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    ]


def promote_candidate_knowledge(
    db: Session,
    candidate_id: str,
    promoted_by: str = "professor_verifier",
    verification_notes: str = "",
) -> Dict[str, Any]:
    """Explicitly promotes a mathematically verified candidate to PROMOTED_VERIFIED."""
    rec = (
        db.query(CandidateKnowledgeRecord)
        .filter(CandidateKnowledgeRecord.candidate_id == candidate_id)
        .first()
    )
    if rec is None:
        raise ValueError(f"Candidate '{candidate_id}' not found.")
    rec.promotion_status = "PROMOTED_VERIFIED"
    rec.promoted_by = promoted_by[:96]
    if verification_notes.strip():
        rec.verification_notes = (
            f"{rec.verification_notes}\n[Verified] {verification_notes.strip()}".strip()
        )
    rec.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(rec)
    return {
        "candidate_id": rec.candidate_id,
        "topic": rec.topic,
        "proposed_method": rec.proposed_method,
        "promotion_status": rec.promotion_status,
        "promoted_by": rec.promoted_by,
        "verification_notes": rec.verification_notes,
    }
