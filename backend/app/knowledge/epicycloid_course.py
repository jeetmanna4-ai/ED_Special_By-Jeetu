"""
Professor-Verified Cycloidal Curves Course Knowledge Module.

Encodes the exact drafting procedures, acute-angle ray base divisions, point
numbering conventions (1..12, C1..C12, P0..P12), and mathematical closure theorems
observed in user-provided Tikle's Academy reference screenshots and validated
against `backend/app/geometry/curves.py`.
"""

from typing import Dict, List, Any


CYCLOID_PROFESSOR_METHODS: Dict[str, Dict[str, Any]] = {
    "cycloid_bottom": {
        "name": "Ordinary Cycloid — Tracing Point at Bottom Contact (Type 1)",
        "playlist_videos": [
            {"index": 408, "video_id": "L8FDY_GsfB4", "status": "NOT STUDIED (video/caption unavailable without user upload)"},
            {"index": 412, "video_id": "Chlwit5JfoQ", "status": "VISUAL METHOD STUDIED (Problem #5 8-division screenshot)"},
        ],
        "formula": "L = pi * D; x(theta) = R*(theta - sin(theta)), y(theta) = R*(1 - cos(theta))",
        "numbering_convention": "Bottom contact P = 0; circle numbered clockwise 1..11; base divided via acute-angle ray into N equal parts C1..CN.",
        "steps": [
            "Draw generating circle of diameter D resting tangent to horizontal directing line at P0.",
            "Measure rolling travel L = pi * D horizontally from P0 along the directing line.",
            "Divide L into N equal parts (12 standard, 8 in Problem #5) using the acute-angle ray method.",
            "Divide the circle into N equal angular parts and draw horizontal loci rightward.",
            "Mark center positions C1..CN on the center locus at height R = D/2.",
            "With compass radius R and center Ci, cut the i-th horizontal locus line to locate Pi.",
            "Draw smooth cycloid curve P0 -> P1 -> ... -> PN tangent to the ground at ends.",
        ],
        "study_status": "VERIFIED",
        "verified_by": ["user_uploaded_screenshot_problem_5", "pytest_curves_cycloid"],
    },
    "cycloid_top": {
        "name": "Ordinary Cycloid — Tracing Point at Top (Type 2)",
        "playlist_videos": [
            {"index": 409, "video_id": "k-lEnnsk5g8", "status": "VISUAL METHOD STUDIED (Tikle Type 2 P-at-top solved screenshot)"},
        ],
        "formula": "L = pi * D; x(theta) = R*(theta + sin(theta)), y(theta) = R*(1 + cos(theta))",
        "numbering_convention": "Top point P0, clockwise numbering 1..11 (6 at bottom contact); curve dips to ground at P6 then rises back to height D at P12.",
        "steps": [
            "Draw generating circle of diameter D tangent to base line; mark tracing point P at top (y = D).",
            "Divide circle clockwise 1..11 from P (6 at bottom contact) and project horizontal loci.",
            "Divide base line length L = pi * D via acute-angle ray into 12 parts and erect C1..C12.",
            "From Ci step compass radius R onto locus i: P1..P5 descend, P6 touches base, P7..P12 rise back to y = D.",
        ],
        "study_status": "VERIFIED",
        "verified_by": ["user_uploaded_screenshot_top_p", "pytest_curves_cycloid"],
    },
    "cycloid_left": {
        "name": "Ordinary Cycloid — Tracing Point at Left (Type 3)",
        "playlist_videos": [
            {"index": 410, "video_id": "b_UWFfDY8Co", "status": "VISUAL METHOD STUDIED (Problem #3 16:39 Type 3 screenshot)"},
        ],
        "formula": "x(theta) = R*(theta - cos(theta)), y(theta) = R*(1 + sin(theta)) relative to start center (0, R)",
        "numbering_convention": "Leftmost point P0 (3 at top, 6 at right, 9 at bottom); curve rises over crest at P3, touches base at P9, ends at P12 = (L - R, R).",
        "steps": [
            "Locate initial tracing point P on the leftmost horizontal quadrant of the circle.",
            "Number circle clockwise 1..12 starting from P (3 at top, 6 at right, 9 at bottom).",
            "Roll right by L = pi * D with C1..C12 along the center axis.",
            "Swing compass radius R from each Ci to cut locus i: crest at P3, ground tangency at P9.",
        ],
        "study_status": "VERIFIED",
        "verified_by": ["user_uploaded_screenshot_problem_3", "pytest_curves_cycloid"],
    },
    "cycloid_right": {
        "name": "Ordinary Cycloid — Tracing Point at Right (Type 4)",
        "playlist_videos": [
            {"index": 411, "video_id": "dHDSgK4rm10", "status": "VISUAL METHOD STUDIED (right-start reference screenshot)"},
        ],
        "formula": "x(theta) = R*(theta + cos(theta)), y(theta) = R*(1 - sin(theta)) relative to start center (0, R)",
        "numbering_convention": "Rightmost point P0 (3 at bottom, 6 at left, 9 at top); curve descends to base at P3, reaches crest P9, ends at P12 = (L + R, R).",
        "steps": [
            "Place initial point P at rightmost extremity (+R, R) — never force P0 onto bottom ground line.",
            "Divide circle clockwise from P (3 at bottom, 9 at top) into 12 equal parts.",
            "Transfer center C1..C12 across base travel pi * D.",
            "Locate P0=(R,R), P3=(0.5*pi*R, 0), P9=(1.5*pi*R, 2R), P12=(2*pi*R+R, R).",
        ],
        "study_status": "VERIFIED",
        "verified_by": ["user_uploaded_screenshot_right_p", "pytest_curves_right_p"],
    },
    "epicycloid": {
        "name": "Epicycloid & Epitrochoid (External Circular Rolling)",
        "playlist_videos": [
            {"index": 381, "video_id": "5zqbXgAae8k", "status": "NOT STUDIED (video/caption unavailable without user upload)"},
            {"index": 382, "video_id": "WpoWfqcngzM", "status": "NOT STUDIED (video/caption unavailable without user upload)"},
        ],
        "formula": "Central sector theta = 360 * (r / R) deg per revolution; Rc = R + r; exact closure in k = den(r/R) revolutions",
        "numbering_convention": "Directing arc subdivided radially into N sectors C1..CN; concentric circular loci from base center O replace straight horizontal loci.",
        "steps": [
            "Compute central angle theta = 360 * r / R for one revolution (or closed fractional multirevolution k = den(r/R)).",
            "Draw directing circle arc of radius R and rolling circle center arc of radius Rc = R + r.",
            "Divide sector angle theta and rolling circle each into 12 equal angular intervals.",
            "Swing compass radius r from each C1..C12 onto corresponding concentric arc from O to locate P0..P12.",
            "For tangent & normal at P: swing radius r onto Rc arc to find C, join C to O cutting directing arc at contact M, join M-P for Normal.",
        ],
        "study_status": "TESTED",
        "verified_by": ["pytest_curves_epicycloid_closure"],
    },
    "hypocycloid": {
        "name": "Hypocycloid & Hypotrochoid (Internal Circular Rolling & Tusi Straight-Line Case)",
        "playlist_videos": [
            {"index": 393, "video_id": "vqkgV9MCWlI", "status": "NOT STUDIED (video/caption unavailable without user upload)"},
            {"index": 394, "video_id": "UfgH7h58yBw", "status": "NOT STUDIED (video/caption unavailable without user upload)"},
        ],
        "formula": "Rc = R - r; central angle theta = 360 * (r / R) deg; if R = 2*r locus degenerates to a straight diameter.",
        "numbering_convention": "Rolling circle placed inside directing arc; centers C1..C12 lie on inner concentric arc of radius R - r.",
        "steps": [
            "Draw directing arc of radius R spanning central angle theta = 360 * r / R.",
            "Draw internal center arc at radius R - r and divide into N equal sectors C1..CN.",
            "Draw concentric arcs through rolling circle divisions and strike radius r from Ci to locate Pi.",
        ],
        "study_status": "TESTED",
        "verified_by": ["pytest_curves_hypocycloid"],
    },
}


def get_cycloidal_course_record(subtype: str) -> Dict[str, Any]:
    key = (subtype or "").strip().lower()
    if key in CYCLOID_PROFESSOR_METHODS:
        return CYCLOID_PROFESSOR_METHODS[key]
    for k, rec in CYCLOID_PROFESSOR_METHODS.items():
        if key in k or k in key:
            return rec
    return CYCLOID_PROFESSOR_METHODS["cycloid_bottom"]


def list_cycloidal_course_records() -> List[Dict[str, Any]]:
    return [{"id": k, **v} for k, v in CYCLOID_PROFESSOR_METHODS.items()]
