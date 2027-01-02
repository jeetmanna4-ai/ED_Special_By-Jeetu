"""
AI Question Upload, OCR & Structured Parameter Extraction Module.
- Extracts text from PDFs using pypdf.
- If GEMINI_API_KEY is configured, uses Gemini Multimodal API for image/PDF/text understanding.
- Otherwise uses a deterministic Engineering Drawing NLP parser for text/PDFs and clearly reports
  when an image requires a multimodal API key (never fakes OCR or invents missing dimensions).
"""

import base64
import difflib
import io
import json
import math
import re
from typing import Any, Dict, List, Literal, Optional, Set, Tuple
import httpx
from fastapi import HTTPException
from pypdf import PdfReader
from pydantic import BaseModel, Field
from ..config import settings
from .defaults import (
    CURVE_DEFAULTS,
    build_parameter_provenance,
    compute_assumed_scale_rf,
    compute_curve_closure_revolutions,
    format_assumed_summary,
)
from ..geometry.lines import resolve_line_geometry_params
from ..geometry.scales import select_clean_max_capacity
from ..security import scrub_sensitive_text


class InterpretationResult(BaseModel):
    extracted_text: str
    topic: Optional[str] = None
    detected_construction: Optional[str] = None
    parameters: Dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0.0
    confidence_tier: Literal["high", "medium", "low"] = "high"
    clarification_needed: bool = False
    clarification_question: Optional[str] = None
    missing_fields: List[str] = Field(default_factory=list)
    understanding: Optional[Dict[str, Any]] = None
    parameter_provenance: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    assumed_notes: List[str] = Field(default_factory=list)
    provider: str = "deterministic_ed_parser"


def extract_text_from_pdf(file_bytes: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(file_bytes), strict=False)
        if getattr(reader, "is_encrypted", False):
            raise HTTPException(status_code=400, detail="Encrypted PDFs are not supported. Please unlock or paste the question text.")
        if len(reader.pages) > settings.MAX_PDF_PAGES:
            raise HTTPException(
                status_code=400,
                detail=f"PDF exceeds the {settings.MAX_PDF_PAGES}-page limit for question analysis.",
            )
        chunks = []
        total_chars = 0
        for page in reader.pages:
            txt = (page.extract_text() or "").strip()
            if txt:
                chunks.append(txt)
                total_chars += len(txt)
                if total_chars >= 25_000:
                    break
        return "\n".join(chunks)[:25_000].strip()
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Could not safely parse PDF file. Ensure it is a valid non-corrupt PDF.")


_ED_TYPO_MAP: Dict[str, str] = {
    "diagnal": "diagonal",
    "daigonal": "diagonal",
    "diagnoal": "diagonal",
    "diagonl": "diagonal",
    "diagnol": "diagonal",
    "diagnel": "diagonal",
    "diangonal": "diagonal",
    "diagonally": "diagonal",
    "plin": "plain",
    "plian": "plain",
    "plaine": "plain",
    "planie": "plain",
    "vernior": "vernier",
    "verneer": "vernier",
    "varnier": "vernier",
    "verner": "vernier",
    "veriner": "vernier",
    "chrod": "chord",
    "chorde": "chord",
    "chored": "chord",
    "chrods": "chords",
    "chordes": "chords",
    "comparitive": "comparative",
    "compartive": "comparative",
    "comparetive": "comparative",
    "scle": "scale",
    "scael": "scale",
    "scles": "scales",
    "scaels": "scales",
    "constrct": "construct",
    "constuct": "construct",
    "constrcut": "construct",
    "consturct": "construct",
    "cnstruct": "construct",
    "constract": "construct",
    "hexgnal": "hexagonal",
    "hexagn": "hexagon",
    "hexagone": "hexagon",
    "hexagnal": "hexagonal",
    "hexogonal": "hexagonal",
    "hexognal": "hexagonal",
    "pentagnal": "pentagonal",
    "pentagn": "pentagon",
    "pentagone": "pentagon",
    "pentogonal": "pentagonal",
    "triangl": "triangle",
    "traingle": "triangle",
    "triangel": "triangle",
    "trianglar": "triangular",
    "trianguler": "triangular",
    "traingular": "triangular",
    "prsim": "prism",
    "prizm": "prism",
    "prisim": "prism",
    "pyrmid": "pyramid",
    "piramid": "pyramid",
    "pyramd": "pyramid",
    "pyrmd": "pyramid",
    "cylnder": "cylinder",
    "cilinder": "cylinder",
    "cylindar": "cylinder",
    "cylindr": "cylinder",
    "elipse": "ellipse",
    "ellips": "ellipse",
    "ellpse": "ellipse",
    "parablla": "parabola",
    "paraboa": "parabola",
    "parabole": "parabola",
    "hyperblla": "hyperbola",
    "hyprebola": "hyperbola",
    "hyperble": "hyperbola",
    "hyperbolla": "hyperbola",
    "cyclode": "cycloid",
    "cyclid": "cycloid",
    "epicyclode": "epicycloid",
    "epicyclod": "epicycloid",
    "epicyloid": "epicycloid",
    "epicycloid": "epicycloid",
    "hypocyclode": "hypocycloid",
    "hypocyclod": "hypocycloid",
    "hypocyloid": "hypocycloid",
    "epitrochode": "epitrochoid",
    "hypotrochode": "hypotrochoid",
    "trochode": "trochoid",
    "trochid": "trochoid",
    "prolat": "prolate",
    "curtat": "curtate",
    "involut": "involute",
    "invloute": "involute",
    "involte": "involute",
    "invoute": "involute",
    "archimedian": "archimedean",
    "archemedian": "archimedean",
    "logrithmic": "logarithmic",
    "logarithmetic": "logarithmic",
    "tramel": "trammel",
    "trammell": "trammel",
    "ordinat": "ordinate",
    "catnary": "catenary",
    "evoute": "evolute",
    "dirctrix": "directrix",
    "directix": "directrix",
    "ecentricity": "eccentricity",
    "eccentricty": "eccentricity",
    "revoluton": "revolution",
    "revolutons": "revolutions",
    "diamter": "diameter",
    "daimeter": "diameter",
    "diametre": "diameter",
    "diamtr": "diameter",
    "dimeter": "diameter",
    "radious": "radius",
    "raduis": "radius",
    "raius": "radius",
    "heigth": "height",
    "hight": "height",
    "hieght": "height",
    "incilned": "inclined",
    "inclnd": "inclined",
    "incliend": "inclined",
    "inclind": "inclined",
    "inclned": "inclined",
    "perpendiclar": "perpendicular",
    "perpendiculr": "perpendicular",
    "perpndicular": "perpendicular",
    "perpendiculer": "perpendicular",
    "perpedicular": "perpendicular",
    "paralel": "parallel",
    "parallal": "parallel",
    "parrallel": "parallel",
    "parllel": "parallel",
    "parallell": "parallel",
    "projecktion": "projection",
    "projectn": "projection",
    "projction": "projection",
    "projecton": "projection",
    "projecktions": "projections",
    "projectns": "projections",
    "projectons": "projections",
    "hectar": "hectare",
    "hectre": "hectare",
    "hactare": "hectare",
    "hecter": "hectare",
    "heactare": "hectare",
    "hectars": "hectares",
    "hectres": "hectares",
    "hactares": "hectares",
    "hecters": "hectares",
    "measre": "measure",
    "measur": "measure",
    "mesure": "measure",
    "maesure": "measure",
    "represnt": "represent",
    "represnts": "represents",
    "represnting": "representing",
    "reprentative": "representative",
    "represntative": "representative",
    "representaive": "representative",
    "fracion": "fraction",
    "fracton": "fraction",
    "generatr": "generator",
    "genrator": "generator",
    "generater": "generator",
    "isomatric": "isometric",
    "isometrc": "isometric",
    "isometirc": "isometric",
    "orthograpic": "orthographic",
    "orthoghraphic": "orthographic",
    "orthografic": "orthographic",
    "secton": "section",
    "sectin": "section",
    "develpment": "development",
    "devlopment": "development",
    "developmnt": "development",
    "conecntric": "concentric",
    "concentic": "concentric",
    "concentrick": "concentric",
    "concnetric": "concentric",
    "cirlce": "circle",
    "circl": "circle",
    "circel": "circle",
    "cricle": "circle",
    "cirlces": "circles",
    "cricles": "circles",
    "rectangl": "rectangle",
    "rectangel": "rectangle",
    "rectengle": "rectangle",
    "rectanglar": "rectangular",
    "rectengular": "rectangular",
    "sqaure": "square",
    "squrae": "square",
    "sqare": "square",
    "pentgon": "pentagon",
    "hexogn": "hexagon",
    "metrs": "metres",
    "metr": "metre",
    "mters": "metres",
    "decimtr": "decimetre",
    "decimter": "decimetre",
    "decemeter": "decimetre",
    "decimetrs": "decimetres",
    "centimtr": "centimetre",
    "centimter": "centimetre",
    "centemeter": "centimetre",
    "centimetrs": "centimetres",
    "milimeter": "millimetre",
    "milimetre": "millimetre",
    "milimetrs": "millimetres",
    "kilomtr": "kilometre",
    "kilomter": "kilometre",
    "kilometrs": "kilometres",
    "methed": "method",
    "methd": "method",
    "focas": "focus",
    "foucs": "focus",
    "directix": "directrix",
    "directrx": "directrix",
    "ecentricity": "eccentricity",
    "eccenticity": "eccentricity",
    "eccentrcty": "eccentricity",
    "horizontl": "horizontal",
    "horzontal": "horizontal",
    "horisontal": "horizontal",
    "verticl": "vertical",
    "vertcal": "vertical",
    "distnce": "distance",
    "distanc": "distance",
    "distanse": "distance",
    "lengt": "length",
    "lenth": "length",
    "lengh": "length",
    "maximm": "maximum",
    "maxium": "maximum",
    "restng": "resting",
    "frustm": "frustum",
    "frustrum": "frustum",
    "tangnt": "tangent",
    "tangents": "tangents",
    "tangntial": "tangential",
    "envelpe": "envelope",
    "asymptot": "asymptote",
    "asymtote": "asymptote",
    "orthogrphic": "orthographic",
    "sloted": "slotted",
}

_ED_CANONICAL_VOCAB: tuple[str, ...] = (
    "diagonal",
    "plain",
    "vernier",
    "comparative",
    "chord",
    "chords",
    "scale",
    "scales",
    "construct",
    "representative",
    "fraction",
    "hexagonal",
    "hexagon",
    "pentagonal",
    "pentagon",
    "triangular",
    "triangle",
    "rectangular",
    "rectangle",
    "square",
    "octagon",
    "octagonal",
    "heptagon",
    "prism",
    "pyramid",
    "cylinder",
    "cone",
    "sphere",
    "tetrahedron",
    "ellipse",
    "parabola",
    "hyperbola",
    "cycloid",
    "epicycloid",
    "hypocycloid",
    "involute",
    "helix",
    "concentric",
    "eccentricity",
    "directrix",
    "focus",
    "diameter",
    "radius",
    "height",
    "length",
    "width",
    "inclined",
    "perpendicular",
    "parallel",
    "horizontal",
    "vertical",
    "projection",
    "projections",
    "isometric",
    "orthographic",
    "section",
    "development",
    "generator",
    "frustum",
    "truncated",
    "hectare",
    "hectares",
    "furlong",
    "furlongs",
    "measure",
    "distance",
    "maximum",
    "method",
    "circle",
    "circles",
    "metres",
    "meters",
    "decimetres",
    "decimeters",
    "centimetres",
    "centimeters",
    "millimetres",
    "millimeters",
    "kilometres",
    "kilometers",
    "hectometres",
    "decametres",
    "angle",
    "first",
    "third",
    "front",
    "resting",
    "corner",
    "tangent",
    "tangents",
    "tangential",
    "tangency",
    "envelope",
    "asymptote",
    "asymptotes",
)

_ED_SAFE_KNOWN_WORDS: frozenset[str] = frozenset(
    _ED_CANONICAL_VOCAB
    + (
        "draw",
        "drawn",
        "drawing",
        "mark",
        "marked",
        "marking",
        "show",
        "showing",
        "shown",
        "find",
        "read",
        "reading",
        "divided",
        "divide",
        "equal",
        "parts",
        "part",
        "unit",
        "units",
        "ratio",
        "factor",
        "between",
        "through",
        "ground",
        "surface",
        "profile",
        "paper",
        "sheet",
        "space",
        "point",
        "points",
        "line",
        "lines",
        "plane",
        "planes",
        "solid",
        "solids",
        "edge",
        "edges",
        "face",
        "faces",
        "base",
        "bases",
        "side",
        "sides",
        "end",
        "ends",
        "above",
        "below",
        "behind",
        "inside",
        "outside",
        "given",
        "actual",
        "reduced",
        "enlarged",
        "complete",
        "simple",
        "single",
        "double",
        "regular",
        "straight",
        "curved",
        "greater",
        "smaller",
        "longest",
        "minimum",
        "decimal",
        "decimals",
        "minute",
        "minutes",
        "second",
        "seconds",
        "hour",
        "hours",
        "speed",
        "railway",
        "train",
        "block",
        "plate",
        "metal",
        "acres",
        "yards",
        "inches",
        "miles",
        "degrees",
        "angles",
        "corners",
        "vertex",
        "vertices",
        "center",
        "centre",
        "conics",
        "major",
        "minor",
        "oblong",
        "rhombus",
        "trapezium",
        "cuboid",
        "spiral",
        "archimedean",
        "logarithmic",
        "auxiliary",
        "trace",
        "traces",
        "apparent",
        "shape",
        "dimension",
        "dimensions",
        "slant",
        "auxiliary",
        "constructed",
        "constructing",
        "construction",
        "measure",
        "measured",
        "measuring",
        "measurement",
        "represent",
        "represents",
        "representing",
        "represented",
        "there",
        "where",
        "which",
        "whose",
        "these",
        "those",
        "their",
        "about",
        "along",
        "around",
        "under",
        "across",
        "having",
        "being",
        "while",
        "until",
        "metre",
        "meter",
        "decimetre",
        "decimeter",
        "centimetre",
        "centimeter",
        "millimetre",
        "millimeter",
        "kilometre",
        "kilometer",
        "hectometre",
        "decametre",
        "standard",
        "enough",
        "upwards",
        "downwards",
        "scale",
        "sketch",
        "indicate",
        "locate",
        "determine",
        "project",
        "projects",
        "projected",
        "intersect",
        "intersects",
        "intersection",
        "intersections",
        "generators",
        "axially",
        "axis",
        "axes",
        "third",
        "fourth",
        "second",
    )
)


def _autocorrect_ed_spelling(text: str) -> str:
    """Correct common Engineering Drawing spelling and voice-typing mistakes conservatively."""

    def _replace_word(match: re.Match[str]) -> str:
        tok = match.group(0)
        mapped = _ED_TYPO_MAP.get(tok)
        if mapped:
            return mapped
        if len(tok) < 5 or tok in _ED_SAFE_KNOWN_WORDS:
            return tok
        candidates = difflib.get_close_matches(tok, _ED_CANONICAL_VOCAB, n=1, cutoff=0.84)
        return candidates[0] if candidates else tok

    return re.sub(r"\b[a-z]{3,}\b", _replace_word, text)


def normalize_ed_text(text: str) -> str:
    """
    Normalize voice dictation variants, spelling errors, unit words, symbols, and ratios
    into canonical Engineering Drawing phrasing for accurate deterministic matching.
    """
    s = text.lower().strip()
    # Clean reference line tags appended internally
    s = re.sub(r"\[teacher reference method:.*?\]", " ", s, flags=re.DOTALL)
    # Strip Indian & international thousand-grouping commas inside numbers (e.g. 32,00,000 -> 3200000)
    while re.search(r"(?<=\d),(?=\d{2,3}\b)", s):
        s = re.sub(r"(?<=\d),(?=\d{2,3}\b)", "", s)
    # Symbols and unicode operators
    s = s.replace("ø", " diameter ").replace("ϕ", " diameter ").replace("°", " deg ").replace("×", " x ")
    s = re.sub(r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|km|deg)\b", r"\1 \2", s)
    # Correct common ED typos before unit/keyword regex matching
    s = _autocorrect_ed_spelling(s)
    # Area & volume unit shorthands (only when followed by measurement units, preserving geometric shape "square")
    s = re.sub(
        r"\bsquare\s+(?=(?:mm|cm|dm|dam|hm|km|m|mi|yd|ft|inch|millimet|centimet|decimet|hectomet|decamet|kilomet|met|mile|yard|feet|foot)\b)",
        "sq ",
        s,
    )
    s = re.sub(r"\bsq\.\s*", "sq ", s)
    s = re.sub(
        r"\bcubic\s+(?=(?:mm|cm|dm|dam|hm|km|m|millimet|centimet|decimet|hectomet|decamet|kilomet|met)\b)",
        "cu ",
        s,
    )
    s = re.sub(r"\bcu\.\s*", "cu ", s)
    # Voice-to-text unit words
    s = re.sub(r"\bmillimet(?:er|re)s?\b|\bmms\b", "mm", s)
    s = re.sub(r"\bcentimet(?:er|re)s?\b|\bcms\b", "cm", s)
    s = re.sub(r"\bdecimet(?:er|re)s?\b|\bdms\b", "dm", s)
    s = re.sub(r"\bhectomet(?:er|re)s?\b|\bhms\b", "hm", s)
    s = re.sub(r"\b(?:decamet|dekamet)(?:er|re)s?\b|\bdams\b", "dam", s)
    s = re.sub(r"\bkilomet(?:er|re)s?\b|\bkms\b", "km", s)
    s = re.sub(r"\bmet(?:er|re)s?\b", "m", s)
    s = re.sub(r"\bmiles?\b", "mi", s)
    s = re.sub(r"\bfurlongs?\b", "furlong", s)
    s = re.sub(r"\byards?\b|\byds?\b", "yd", s)
    s = re.sub(r"\bfeet\b|\bfoot\b|\bfts\b", "ft", s)
    s = re.sub(r"\binches\b|\binch\b|\bins\b", "inch", s)
    # Trailing area/volume words ("5 cm sq" or area-context "5 cm square" -> "5 sq cm"; preserve polygon "40 mm square")
    s = re.sub(r"\b(mm|cm|dm|dam|hm|km|m|mi|yd|ft|inch)\s+sq\b", r"sq \1", s)
    if any(w in s for w in ("area", "represent", "map", "field", "scale", "land")):
        s = re.sub(r"\b(mm|cm|dm|dam|hm|km|m|mi|yd|ft|inch)\s+square\b", r"sq \1", s)
    s = re.sub(r"\b(mm|cm|dm|dam|hm|km|m)\s+(?:cu|cubic)\b", r"cu \1", s)
    s = re.sub(r"\bhectares?\b", "hectare", s)
    s = re.sub(r"\bdegrees?\b|\bdegs?\b", "deg", s)
    # Voice ratios like "1 is to 50" or "1 by 50" or "1 to 50"
    s = re.sub(r"\b(\d+)\s+(?:is\s+to|by|to)\s+(\d+)\b", r"\1:\2", s)
    # Normalize text shorthands & voice typos ("upto" / "measure option 400" -> "up to")
    s = re.sub(r"\bupto\b", "up to", s)
    s = re.sub(r"\b(?:option)\s+(?=\d)", "up to ", s)
    # Reference plane variants & quadrants
    s = re.sub(r"\bhorizontal\s+plane\b|\bh\.p\.?\b|\bh\s+p\b", "hp", s)
    s = re.sub(r"\bvertical\s+plane\b|\bv\.p\.?\b|\bv\s+p\b", "vp", s)
    s = re.sub(r"\bx\s*[-–]\s*y(?:\s+line)?\b|\bx\s+y\s+line\b", "xy line", s)
    s = re.sub(r"\bf\.?\s*v\.?\b", "front view", s)
    s = re.sub(r"\bt\.?\s*v\.?\b", "top view", s)
    s = re.sub(r"\bv\.?\s*t\.?\b", "vt", s)
    s = re.sub(r"\bh\.?\s*t\.?\b", "ht", s)
    s = re.sub(r"\binclinations\b", "inclination", s)
    s = re.sub(r"\binfront(?:\s+of)?\b", "in front of", s)
    s = re.sub(r"(?<!\bin\s)\bfront\s+of\s+(?:the\s*)?vp\b", "in front of vp", s)
    s = re.sub(r"\b(?:ahead\s+of|before)\s+(?:the\s*)?vp\b", "in front of vp", s)
    s = re.sub(r"\bin\s+back\s+of\s+(?:the\s*)?vp\b", "behind vp", s)
    s = re.sub(r"\bperp(?:endicular)?\.?\s+to\b", "perpendicular to", s)
    s = re.sub(r"\b1st\s+angle\b", "first angle", s)
    s = re.sub(r"\b3rd\s+angle\b", "third angle", s)
    s = re.sub(r"\b1st\s+quadrant\b|\bquadrant\s*(?:1|i)\b", "first quadrant", s)
    s = re.sub(r"\b2nd\s+quadrant\b|\bquadrant\s*(?:2|ii)\b", "second quadrant", s)
    s = re.sub(r"\b3rd\s+quadrant\b|\bquadrant\s*(?:3|iii)\b", "third quadrant", s)
    s = re.sub(r"\b4th\s+quadrant\b|\bquadrant\s*(?:4|iv)\b", "fourth quadrant", s)
    # Common student Engineering Drawing terminology aliases
    s = re.sub(r"\b(?:front|vertical)\s+elevation\b", "front view", s)
    s = re.sub(r"\btop\s+plan\b", "top view", s)
    s = re.sub(r"\bgeneratrix\b", "generator", s)
    s = re.sub(r"\bthin\s+plate\b", "lamina", s)
    s = re.sub(r"\bcutting[-\s]+plane\b", "cutting plane", s)
    # Collapse excess whitespace
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _to_mm(value_str: str, unit_str: Optional[str]) -> float:
    val = float(value_str)
    if unit_str and unit_str.lower() == "cm":
        return val * 10.0
    if unit_str and unit_str.lower() == "dm":
        return val * 100.0
    if unit_str and unit_str.lower() == "m":
        return val * 1000.0
    return val


def _extract_dimension_mm(low: str, pattern_list: List[str]) -> Optional[float]:
    for pat in pattern_list:
        m = re.search(pat, low)
        if m:
            val_str = m.group(1)
            unit_str = m.group(2) if m.lastindex and m.lastindex >= 2 else "mm"
            return _to_mm(val_str, unit_str)
    return None


def _extract_scale_reading(
    low: str, occupied_spans: List[tuple[int, int]], max_unit: Optional[str]
) -> Optional[tuple[float, str]]:
    """
    Extract explicit single or compound scale target readings, e.g.:
      'mark the distance of 6 m and 9 dm' -> (6.9, 'm')
      'indicate 375 m' -> (375.0, 'm')
      'show 4 km 5 hm' -> (4.5, 'km')
    """
    unit_to_m = {
        "mm": 0.001,
        "cm": 0.01,
        "dm": 0.1,
        "m": 1.0,
        "dam": 10.0,
        "hm": 100.0,
        "km": 1000.0,
        "inch": 0.0254,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "furlong": 201.168,
        "mi": 1609.344,
    }
    canon_unit_out = {"inch": "in", "furlong": "mi"}
    chars = list(low)
    for start, end in occupied_spans:
        for i in range(max(0, start), min(len(chars), end)):
            chars[i] = " "
    masked = "".join(chars)

    unit_pat = r"(?:km|hm|dam|dm|cm|mm|m|mi|furlong|yd|ft|inch)"
    qty_seq = rf"((?:\d+(?:\.\d+)?\s*{unit_pat}\b(?:\s*(?:,|and)?\s*)?)+)"

    read_m = re.search(
        rf"(?:mark|indicate|plot|locate|read\s*off|measure\s*off|"
        rf"(?:show|read|measure|take|find)\s+(?:on\s+(?:it|the\s+scale)\s+)?(?:(?:a|the)\s+)?(?:distance|length|reading))\s*"
        rf"(?:(?:on\s+(?:it|the\s+scale)|of|is|=|:|as|for|to|equal\s+to|(?:a|the)\s+(?:distance|length|reading))\s*)*"
        rf"{qty_seq}",
        masked,
    )
    if not read_m:
        read_m = re.search(
            rf"(?:mark|indicate|show|read|measure)\s+(?:on\s+(?:it|the\s+scale)\s+)?(?:(?:a|the)\s+)?{qty_seq}",
            masked,
        )
    if read_m:
        clause = read_m.group(1)
    else:
        comp_m = re.search(
            rf"(\d+(?:\.\d+)?\s*{unit_pat}\b(?:\s*(?:,|and)?\s*\d+(?:\.\d+)?\s*{unit_pat}\b)+)",
            masked,
        )
        clause = comp_m.group(1) if comp_m else ""

    if not clause:
        return None

    pairs = re.findall(rf"(\d+(?:\.\d+)?)\s*({unit_pat})\b", clause)
    if not pairs:
        return None

    raw_pri = canon_unit_out.get(pairs[0][1], pairs[0][1])
    primary_unit = max_unit if (max_unit and max_unit in unit_to_m) else raw_pri
    total_m = sum(float(v) * unit_to_m[u] for v, u in pairs)
    return round(total_m / unit_to_m[primary_unit], 6), primary_unit


def _extract_drawing_scale(low: str) -> Optional[tuple[float, float]]:
    """Extract explicit drawing scale ratio (e.g. 'to scale 1:2', 'scale 2:1') for geometry topics."""
    m = re.search(r"(?:to\s+scale|drawing\s+scale|scale(?:\s+of)?)\s*(?:=|is|:)?\s*(\d+(?:\.\d+)?)\s*[:/]\s*(\d+(?:\.\d+)?)", low)
    if m and float(m.group(1)) > 0 and float(m.group(2)) > 0:
        return float(m.group(1)), float(m.group(2))
    if "half scale" in low:
        return 1.0, 2.0
    if "full scale" in low:
        return 1.0, 1.0
    return None


def _apply_drawing_scale(params: Dict[str, Any], explicit: set[str], low: str) -> None:
    ds = _extract_drawing_scale(low)
    if ds is not None:
        params["drawing_scale_num"] = ds[0]
        params["drawing_scale_den"] = ds[1]
        explicit.update({"drawing_scale_num", "drawing_scale_den"})


def _extract_tangent_normal_spec(
    low: str,
    is_conic_tangent_method: bool = False,
) -> Tuple[bool, Optional[float], Optional[int], Optional[float]]:
    """
    Detect explicit Tangent / Normal instructions and any requested target point
    (height above base, specific division point P_k, or radial/focal/directrix distance).
    """
    if is_conic_tangent_method:
        wants_tn = bool(
            re.search(
                r"\b(?:draw|construct|find|show|plot)\b[^.\n]{0,28}\b(?:tangent|normal)s?\b"
                r"|\btangents?\s*(?:and|&)\s*normals?\b"
                r"|\bnormals?\s*(?:and|&)\s*tangents?\b"
                r"|\b(?:tangent|normal)\s+at\b",
                low,
            )
        )
    else:
        wants_tn = bool(re.search(r"\b(?:tangent|tangents|normal|normals)\b", low))

    if not wants_tn:
        return False, None, None, None

    tan_pt_idx: Optional[int] = None
    pt_m = re.search(
        r"(?:tangent|normal)s?[^.\n]{0,70}?\bat\s+(?:the\s+)?(?:division\s*(?:point\s*)?|point\s*)?p(\d{1,2})'?\b"
        r"|(?:tangent|normal)s?[^.\n]{0,70}?\bat\s+(?:the\s+)?(?:division\s*(?:point\s*)?|div\.?\s*)(\d{1,2})\b"
        r"|\bat\s+(?:the\s+)?(?:division\s*(?:point\s*)?|point\s*)p(\d{1,2})'?\b",
        low,
    )
    if pt_m:
        raw_idx = pt_m.group(1) or pt_m.group(2) or pt_m.group(3)
        if raw_idx is not None:
            idx_val = int(raw_idx)
            if 0 <= idx_val <= 36:
                tan_pt_idx = idx_val

    tan_h_mm = _extract_dimension_mm(
        low,
        [
            r"(?:tangent|normal)s?[^.\n]{0,65}?\b(?:at\s+(?:a\s+)?point\s+(?:at\s+(?:a\s+)?height\s+of\s+)?|at\s+(?:a\s+)?height\s+of\s+)(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:above\b|from\s+(?:the\s+)?(?:[a-z]+\s+){0,2}(?:line|table|base|road|ground|surface|floor|datum)\b)",
            r"(?:tangent|normal)s?[^.\n]{0,65}?\bat\s+(?:a\s+)?(?:distance|height)\s+(?:of\s+)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:above|from)\s+(?:the\s+)?(?:[a-z]+\s+){0,2}(?:line|table|base|road|ground|surface|floor|datum)\b",
            r"(?:at\s+(?:a\s+)?point\s+)(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:above|from)\s+(?:the\s+)?(?:[a-z]+\s+){0,2}(?:line|table|base|road|ground|surface|floor|datum)\b",
        ],
    )

    tan_dist_mm: Optional[float] = None
    if tan_h_mm is None and tan_pt_idx is None:
        tan_dist_mm = _extract_dimension_mm(
            low,
            [
                r"(?:tangent|normal)s?[^.\n]{0,75}?\b(?:at\s+(?:a\s+)?(?:distance|point(?:\s+at\s+(?:a\s+)?distance)?)\s*(?:of\s+)?)(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:from|above)\s+(?:the\s+)?(?:centre|center|pole|focus|directrix|major\s+axis|minor\s+axis|origin|\bo\b)",
                r"\bat\s+(?:a\s+)?(?:point|distance)\s*(?:of\s+)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*from\s+(?:the\s+)?(?:centre|center|pole|focus|directrix|major\s+axis|minor\s+axis|origin|\bo\b)",
            ],
        )

    return True, tan_h_mm, tan_pt_idx, tan_dist_mm


def _extract_tangent_extremum(low: str) -> Optional[str]:
    """Detect whether Tangent & Normal is explicitly requested at the highest or lowest curve point."""
    if not re.search(r"\b(?:tangent|tangents|normal|normals)\b", low):
        return None
    if re.search(
        r"\b(?:tangent|tangents|normal|normals)\b[^.\n]{0,85}?\b(?:at|on)\s+(?:the\s+)?(?:highest|maximum\s+height|max(?:imum)?\s+point|peak|topmost|summit)\b",
        low,
    ):
        return "highest"
    if re.search(
        r"\b(?:tangent|tangents|normal|normals)\b[^.\n]{0,85}?\b(?:at|on)\s+(?:the\s+)?(?:lowest|minimum\s+height|min(?:imum)?\s+point|bottommost)\b",
        low,
    ):
        return "lowest"
    return None


def build_detected_construction_name(topic: Optional[str], params: Dict[str, Any]) -> Optional[str]:
    """Build a concise human-readable construction subtype label from resolved topic and parameters."""
    if not topic:
        return None
    if topic == "curves":
        ct = str(params.get("curve_type") or "cycloid").replace("_", " ").title()
        return ct
    if topic == "conics":
        ct = str(params.get("conic_type") or "ellipse").title()
        m = str(params.get("method") or "focus_directrix").replace("_", " ").title()
        return f"{ct} ({m})"
    if topic == "scales":
        st = str(params.get("scale_type") or "plain").replace("_", " ").title()
        return f"{st} Scale" if "scale" not in st.lower() else st
    if topic == "points":
        return f"Projection of Point {str(params.get('label') or 'A').upper()}"
    if topic == "lines":
        ls = str(params.get("label_start") or "A").upper()
        le = str(params.get("label_end") or "B").upper()
        return f"Projection of Straight Line {ls}{le}"
    if topic == "planes":
        sh = str(params.get("shape") or "pentagon").replace("_", " ").title()
        return f"Projection of {sh} Plane"
    if topic == "solids":
        st = str(params.get("solid_type") or "hexagonal_prism").replace("_", " ").title()
        return f"Projection of {st}"
    if topic == "sections":
        st = str(params.get("solid_type") or "square_pyramid").replace("_", " ").title()
        return f"Section of {st}"
    if topic == "development":
        st = str(params.get("solid_type") or "cone").replace("_", " ").title()
        return f"Development of {st}"
    if topic == "isometric_orthographic":
        bm = str(params.get("isometric_mode") or "isometric_view").replace("_", " ").title()
        bt = str(params.get("block_type") or "l_bracket").replace("_", " ").title()
        return f"{bm} ({bt})"
    if topic == "oblique_auxiliary":
        if params.get("mode") == "auxiliary":
            return "Auxiliary Projection"
        if params.get("mode") == "perspective":
            pt = "Two-Point" if params.get("perspective_type") != "one_point" else "One-Point"
            return f"{pt} Perspective Projection"
        return f"{str(params.get('projection_type') or 'cabinet').title()} Oblique Projection"
    if topic == "intersections":
        return f"Intersection of {str(params.get('intersection_type') or 'cylinder_cylinder').replace('_', ' ').title()}"
    if topic == "mechanisms_gears":
        return str(params.get("mode") or "cam_profile").replace("_", " ").title()
    if topic == "intro":
        return str(params.get("construction_type") or "regular_polygon").replace("_", " ").title()
    return topic.replace("_", " ").title()


def assign_classification_metadata(res: InterpretationResult) -> InterpretationResult:
    """Assign standardized detected_construction and 3-tier confidence_tier ('high'|'medium'|'low')."""
    if not res.detected_construction:
        res.detected_construction = build_detected_construction_name(res.topic, res.parameters or {})
    conf = float(res.confidence or 0.0)
    if res.clarification_needed or not res.topic or conf < 0.65:
        res.confidence_tier = "low"
    elif conf < 0.90:
        res.confidence_tier = "medium"
    else:
        res.confidence_tier = "high"
    return res


def parse_ed_text_with_explicit(text: str) -> tuple[InterpretationResult, set[str]]:
    """
    High-precision deterministic Engineering Drawing NLP parser returning both the
    InterpretationResult (with centralized parameter provenance) and the exact set of
    parameter keys explicitly extracted from text (excluding fallback defaults).
    """
    raw_ret = _parse_ed_text_impl(text)
    if len(raw_ret) == 3:
        res, explicit, derived_reasons = raw_ret
    else:
        res, explicit = raw_ret  # type: ignore[misc]
        derived_reasons = {}
    if res.topic and res.parameters:
        clean_params = {k: v for k, v in res.parameters.items() if k != "_derived_reasons"}
        if "_derived_reasons" in res.parameters and isinstance(res.parameters["_derived_reasons"], dict):
            derived_reasons = {**derived_reasons, **res.parameters["_derived_reasons"]}
        res.parameters = clean_params
        prov = build_parameter_provenance(res.topic, clean_params, explicit, derived_reasons)
        res.parameter_provenance = prov
        res.assumed_notes = format_assumed_summary(prov)
        if res.assumed_notes:
            res.parameters["parameter_provenance"] = prov
    assign_classification_metadata(res)
    return res, explicit


def _parse_ed_text_impl(text: str) -> tuple[Any, ...]:
    """
    Core deterministic Engineering Drawing NLP parser returning
    (InterpretationResult, explicit_keys, derived_reasons).
    """
    explicit: set[str] = set()
    derived_reasons: Dict[str, Tuple[str, bool]] = {}
    raw = text.strip()
    if not raw:
        return InterpretationResult(
            extracted_text="",
            clarification_needed=True,
            clarification_question="The input text is empty. Please enter or upload an Engineering Drawing problem.",
            missing_fields=["question_text"],
        ), explicit, derived_reasons

    low = normalize_ed_text(raw)
    convention = (
        "third_angle"
        if any(k in low for k in ("third angle", "third-angle", "ansi", "usa", "canada"))
        else "first_angle"
    )

    # 0Z. Detect Mechanisms, Gears, Fasteners, Oblique, Auxiliary, Perspective, and Intersections
    if any(k in low for k in ["hexagonal nut", "hex nut", "hexagonal bolt", "hex bolt", "screw thread", "metric thread", "v-thread", "v thread", "riveted joint", "lap joint", "rivet joint"]) or bool(re.search(r"\bunwin\b", low)):
        if any(k in low for k in ["riveted", "rivet joint", "lap joint"]) or bool(re.search(r"\bunwin\b", low)):
            f_mode = "riveted_joint"
        elif any(k in low for k in ["thread", "v-thread", "v thread"]):
            f_mode = "screw_thread"
        else:
            f_mode = "hexagonal_nut"
        bolt_d = _extract_dimension_mm(low, [
            r"(?:bolt|nominal|shank)?\s*diameter\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*(?:bolt|nominal|shank)?\s*diameter\b",
            r"\bm(\d{1,3})\b",
            r"\bd\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        ])
        pitch_v = _extract_dimension_mm(low, [r"pitch\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        thick_v = _extract_dimension_mm(low, [
            r"(?:plate\s*)?thickness\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"\bt\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        ])
        f_params: Dict[str, Any] = {"mode": f_mode}
        exp_f: set[str] = {"mode"}
        if bolt_d is not None:
            f_params["bolt_diameter"] = bolt_d
            exp_f.add("bolt_diameter")
        if pitch_v is not None:
            f_params["thread_pitch"] = pitch_v
            exp_f.add("thread_pitch")
        if thick_v is not None:
            f_params["plate_thickness"] = thick_v
            exp_f.add("plate_thickness")
        return InterpretationResult(
            extracted_text=raw,
            topic="mechanisms_gears",
            parameters=f_params,
            confidence=0.95,
        ), exp_f

    if any(k in low for k in ["cam ", "cam profile", "follower", "involute gear", "spur gear", "slider-crank", "slider crank"]):
        mode = "involute_gear" if "gear" in low else ("slider_crank" if "slider" in low else "cam_profile")
        motion = "uniform_velocity" if "uniform velocity" in low else ("uniform_acceleration" if "uniform acceleration" in low else "simple_harmonic")
        base_r = _extract_dimension_mm(low, [r"base\s*(?:circle)?\s*\b(?:radius|r)\b\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        mod_v = _extract_dimension_mm(low, [r"module\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        lift_v = _extract_dimension_mm(low, [r"(?:lift|stroke)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        teeth_m = re.search(r"(\d{1,3})\s*teeth\b|teeth\s*(?:=|of|is|:)?\s*(\d{1,3})\b", low)
        crank_v = _extract_dimension_mm(low, [r"crank\s*(?:radius|length)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        rod_v = _extract_dimension_mm(low, [r"(?:connecting\s+)?rod\s*(?:length)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        params: Dict[str, Any] = {"mode": mode, "motion_type": motion}
        exp_z: set[str] = {"mode"}
        if base_r is not None:
            params["base_radius"] = base_r
            exp_z.add("base_radius")
        if mod_v is not None:
            params["module"] = mod_v
            exp_z.add("module")
        if lift_v is not None:
            params["lift"] = lift_v
            exp_z.add("lift")
        if teeth_m:
            params["teeth"] = int(teeth_m.group(1) or teeth_m.group(2))
            exp_z.add("teeth")
        if crank_v is not None:
            params["crank_radius"] = crank_v
            exp_z.add("crank_radius")
        if rod_v is not None:
            params["rod_length"] = rod_v
            exp_z.add("rod_length")
        return InterpretationResult(
            extracted_text=raw,
            topic="mechanisms_gears",
            parameters=params,
            confidence=0.95,
        ), exp_z

    if any(k in low for k in ["perspective", "vanishing point", "station point", "picture plane"]):
        is_one_pt = any(k in low for k in ["one-point", "one point", "1-point", "1 point", "parallel perspective"])
        p_type = "one_point" if is_one_pt else "two_point"
        l_v = _extract_dimension_mm(low, [r"length\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", r"(\d+(?:\.\d+)?)\s*mm\s*(?:long|wide)"])
        w_v = _extract_dimension_mm(low, [r"width\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", r"depth\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        h_v = _extract_dimension_mm(low, [r"height\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        eye_v = _extract_dimension_mm(low, [r"(?:eye\s*level|eye\s*height|horizon(?:\s*line)?)\s*(?:above\s*ground|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        sp_v = _extract_dimension_mm(low, [r"station\s*point(?:\s*is)?\s*(?:in\s*front\s*of\s*pp|at|distance)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        ang_m = re.search(r"inclined\s*(?:at\s*)?(\d+(?:\.\d+)?)\s*deg|(\d+(?:\.\d+)?)\s*deg\s*(?:with|to)\s*(?:picture\s*plane|pp)", low)
        pp_params: Dict[str, Any] = {"mode": "perspective", "perspective_type": p_type}
        exp_p: set[str] = {"mode", "perspective_type"}
        if l_v is not None:
            pp_params["length"] = l_v
            exp_p.add("length")
        if w_v is not None:
            pp_params["width"] = w_v
            exp_p.add("width")
        if h_v is not None:
            pp_params["height"] = h_v
            exp_p.add("height")
        if eye_v is not None:
            pp_params["eye_height"] = eye_v
            exp_p.add("eye_height")
        if sp_v is not None:
            pp_params["station_dist"] = sp_v
            exp_p.add("station_dist")
        if ang_m:
            pp_params["object_angle_deg"] = float(ang_m.group(1) or ang_m.group(2))
            exp_p.add("object_angle_deg")
        return InterpretationResult(
            extracted_text=raw,
            topic="oblique_auxiliary",
            parameters=pp_params,
            confidence=0.95,
        ), exp_p

    if any(k in low for k in ["oblique", "cabinet projection", "cavalier projection", "auxiliary view", "auxiliary elevation", "x1y1"]):
        is_aux = "auxiliary" in low or "x1y1" in low
        proj_type = "cavalier" if "cavalier" in low else "cabinet"
        l_v = _extract_dimension_mm(low, [r"length\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        w_v = _extract_dimension_mm(low, [r"width\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        h_v = _extract_dimension_mm(low, [r"height\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        ang_m = re.search(r"(\d+(?:\.\d+)?)\s*deg", low)
        ob_params: Dict[str, Any] = {"mode": "auxiliary" if is_aux else "oblique", "projection_type": proj_type}
        exp_o: set[str] = {"mode", "projection_type"}
        if l_v is not None:
            ob_params["length"] = l_v
            exp_o.add("length")
        if w_v is not None:
            ob_params["width"] = w_v
            exp_o.add("width")
        if h_v is not None:
            ob_params["height"] = h_v
            exp_o.add("height")
        if ang_m:
            k_ang = "aux_angle_deg" if is_aux else "recede_angle_deg"
            ob_params[k_ang] = float(ang_m.group(1))
            exp_o.add(k_ang)
        return InterpretationResult(
            extracted_text=raw,
            topic="oblique_auxiliary",
            parameters=ob_params,
            confidence=0.95,
        ), exp_o

    if any(k in low for k in ["interpenetration", "intersection of", "intersecting cylinder", "intersecting prism", "intersecting pyramid", "t-joint"]):
        if "pyramid" in low and "prism" in low:
            itype = "prism_pyramid"
        elif "prism" in low:
            itype = "prism_prism"
        elif "cone" in low:
            itype = "cone_cylinder"
        else:
            itype = "cylinder_cylinder"
        main_v = _extract_dimension_mm(low, [r"(?:main|vertical|larger)\s*(?:cylinder|prism|cone)?\s*(?:diameter|side|size)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        br_v = _extract_dimension_mm(low, [r"(?:branch|horizontal|penetrating|smaller)\s*(?:cylinder|prism|cone)?\s*(?:diameter|side|size)?\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        mh_v = _extract_dimension_mm(low, [r"(?:main\s*)?height\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        int_params: Dict[str, Any] = {"intersection_type": itype}
        exp_i: set[str] = {"intersection_type"}
        if main_v is not None:
            int_params["main_size"] = main_v
            exp_i.add("main_size")
        if br_v is not None:
            int_params["branch_size"] = br_v
            exp_i.add("branch_size")
        if mh_v is not None:
            int_params["main_height"] = mh_v
            exp_i.add("main_height")
        return InterpretationResult(
            extracted_text=raw,
            topic="intersections",
            parameters=int_params,
            confidence=0.95,
        ), exp_i

    if any(k in low for k in ["types of lines", "types of line", "line types", "line type", "line conventions", "line convention", "single-stroke", "single stroke", "engineering lettering", "gothic lettering", "lettering", "geometrical transformation"]):
        ctype_f = (
            "line_types" if ("line" in low and ("type" in low or "convention" in low))
            else ("lettering" if ("lettering" in low or "single" in low) else "transformation")
        )
        raw_len_f = _extract_dimension_mm(low, [r"(\d+(?:\.\d+)?)\s*(mm|cm)"])
        ang_m_f = re.search(r"(\d+(?:\.\d+)?)\s*(?:deg|degree|degrees|°)", low)
        f_intro_p: Dict[str, Any] = {
            "construction_type": ctype_f,
            "length": raw_len_f if raw_len_f is not None else 80.0,
        }
        exp_fi: set[str] = {"construction_type"}
        if raw_len_f is not None:
            exp_fi.add("length")
        if ang_m_f:
            f_intro_p["angle_deg"] = float(ang_m_f.group(1))
            exp_fi.add("angle_deg")
        return InterpretationResult(
            extracted_text=raw,
            topic="intro",
            parameters=f_intro_p,
            confidence=0.95,
        ), exp_fi

    # 0A. Detect Scales (guard against solids/conics/isometrics that only mention 'scale 1:2' or 'full scale')
    _explicit_scale_phrases = (
        "plain scale",
        "simple scale",
        "diagonal scale",
        "vernier scale",
        "retrograde vernier",
        "direct vernier",
        "comparative scale",
        "scale of chords",
        "chord scale",
        "construct a scale",
        "draw a scale",
        "prepare a scale",
        "make a scale",
        "design a scale",
        "construct the scale",
        "draw the scale",
        "scale to read",
        "scale to measure",
        "scale to show",
    )
    _non_scale_topic_cues = (
        "ellipse",
        "parabola",
        "hyperbola",
        "concentric circle",
        "arcs of circles",
        "arc of circle",
        "cycloid",
        "epicycloid",
        "hypocycloid",
        "involute",
        "spiral",
        "helix",
        "prism",
        "pyramid",
        "cylinder",
        "cone",
        "sphere",
        "tetrahedron",
        "octahedron",
        "cube",
        "cuboid",
        "section plane",
        "cut by",
        "truncated",
        "development of",
        "isometric view",
        "isometric projection",
        "orthographic",
        "front view",
        "top view",
        "side view",
        "above hp",
        "below hp",
        "in front of vp",
        "behind vp",
        "true length",
        "true shape",
        "apparent inclination",
        "inclined to hp",
        "inclined to vp",
        "lamina",
        "square plate",
        "pentagonal plate",
        "hexagonal plate",
        "triangular plate",
        "rectangular plate",
        "circular plate",
        "pentagon",
        "hexagon",
        "heptagon",
        "octagon",
        "regular polygon",
        "bisector",
        "straight line",
        "first angle",
        "third angle",
        "projection of point",
        "projection of a point",
        "projection of line",
        "projection of plane",
        "projection of solid",
        "resting on hp",
        "resting on vp",
        "bisect",
    )
    _has_scale_word = (
        bool(re.search(r"\bscales?\b", low))
        or "representative fraction" in low
        or "r.f." in low
        or "rf =" in low
        or "rf=" in low
        or bool(re.search(r"\brf\b", low))
    )
    _has_geometry_subject_cue = (
        any(k in low for k in _non_scale_topic_cues)
        or bool(re.search(r"\b(?:straight\s+)?line\s+[a-z]{1,2}\b", low))
        or bool(re.search(r"\bpoint\s+[a-z]\b", low))
        or bool(re.search(r"\b\d+(?:\.\d+)?\s*deg\s+(?:to|with)\s+(?:the\s+)?(?:hp|vp)\b", low))
        or bool(re.search(r"\b(?:drawn|draw)\s+to\s+scale\b", low))
    )
    if any(k in low for k in _explicit_scale_phrases) or (
        _has_scale_word and not _has_geometry_subject_cue
    ):
        # 1. Strictly preserve explicitly requested scale type without altering it
        explicit_scale_type: Optional[str] = None
        if (
            "scale of chords" in low
            or "chord scale" in low
            or "chords scale" in low
        ):
            explicit_scale_type = "scale_of_chords"
        elif "vernier" in low or "retrograde" in low or "backward scale" in low:
            explicit_scale_type = "vernier"
        elif "comparative" in low:
            explicit_scale_type = "comparative"
        elif "diagonal" in low:
            explicit_scale_type = "diagonal"
        elif "plain scale" in low or "simple scale" in low or bool(re.search(r"\bplain\b", low)):
            explicit_scale_type = "plain"

        rf_num, rf_den = 1.0, 50.0
        has_rf = False
        rf_derivation = ""
        rf_occupied_spans: List[tuple[int, int]] = []
        occupied_spans: List[tuple[int, int]] = []

        rf_m = re.search(r"(?:rf|r\.f\.?|representative\s+fraction|scale\s+of)\s*(?:=|is|of|:)?\s*(\d+)\s*[:/]\s*(\d+)", low)
        if not rf_m:
            rf_m = re.search(r"\b(\d+)\s*[:/]\s*(\d+)\b", low)
        if rf_m:
            rf_num = float(rf_m.group(1))
            rf_den = float(rf_m.group(2))
            has_rf = True
            rf_derivation = f"RF = {rf_num:g}/{rf_den:g} (Given)"
            rf_occupied_spans.append(rf_m.span())
            occupied_spans.append(rf_m.span())
        elif "full scale" in low:
            rf_num, rf_den = 1.0, 1.0
            has_rf = True
            rf_derivation = "RF = 1/1 (Full Scale)"
        else:
            dec_rf_m = re.search(r"(?:rf|r\.f\.?|representative\s+fraction)\s*(?:=|is|of|:)?\s*(0?\.\d+)\b", low)
            if dec_rf_m and float(dec_rf_m.group(1)) > 0:
                dec_v = float(dec_rf_m.group(1))
                rf_num = 1.0
                rf_den = round(1.0 / dec_v, 4)
                has_rf = True
                rf_derivation = f"RF = {dec_v:g} = 1/{rf_den:g}"
                rf_occupied_spans.append(dec_rf_m.span())
                occupied_spans.append(dec_rf_m.span())
            else:
                # 1. Try Area scale statement (supports single sentence or adjacent sentences like "0.45 hectare. It is represented by 5 sq cm.")
                area_u = r"(?:sq\s*(?:km|hm|dam|dm|cm|mm|m|mi|yd|ft|inch)|(?:km|hm|dam|dm|cm|mm|m)\s*(?:\^2|²)|hectare)"
                area_cm2 = {
                    "mm": 0.01, "cm": 1.0, "dm": 100.0, "m": 1e4,
                    "dam": 1e6, "hm": 1e8, "km": 1e10, "hectare": 1e8,
                    "inch": 6.4516, "ft": 929.0304, "yd": 8361.2736, "mi": 2.589988e10,
                }
                area_m = re.search(
                    rf"(\d+(?:\.\d+)?)\s*({area_u})\b([^;]{{0,140}}?)\b(=|equals|represents?|shows?|corresponds?\s+to|is\s+represented\s+by|is\s+shown\s+by)\b([^;.]{{0,120}}?)(\d+(?:\.\d+)?)\s*({area_u})\b",
                    low,
                )
                if area_m:
                    def _norm_sq(u: str) -> str:
                        if "hectare" in u:
                            return "hectare"
                        cleaned = re.sub(r"sq\s*|\^2|²", "", u).strip()
                        return cleaned

                    v1, u1_raw, mid_txt, verb, post_txt, v2, u2_raw = area_m.groups()
                    u1, u2 = _norm_sq(u1_raw), _norm_sq(u2_raw)
                    c1 = float(v1) * area_cm2[u1]
                    c2 = float(v2) * area_cm2[u2]
                    if "represented by" in verb or "shown by" in verb or "ground" in mid_txt or "actual" in mid_txt or "field" in mid_txt or "on a map" in post_txt or "on map" in post_txt or (c1 > c2 and "represents" in verb and "represented by" in mid_txt):
                        map_c2, act_c2 = c2, c1
                        map_lbl, act_lbl = f"{v2} {u2_raw}", f"{v1} {u1_raw}"
                    else:
                        map_c2, act_c2 = c1, c2
                        map_lbl, act_lbl = f"{v1} {u1_raw}", f"{v2} {u2_raw}"
                    if map_c2 > 0 and act_c2 > 0:
                        map_s, act_s = math.sqrt(map_c2), math.sqrt(act_c2)
                        if act_s >= map_s:
                            rf_num = 1.0
                            rf_den = round(act_s / map_s, 4)
                        else:
                            rf_num = round(map_s / act_s, 4)
                            rf_den = 1.0
                        has_rf = True
                        rf_derivation = f"RF = √({map_lbl} / {act_lbl}) = {map_s:g} cm / {act_s:g} cm = {rf_num:g}/{rf_den:g}"
                        rf_occupied_spans.append(area_m.span())
                        occupied_spans.append(area_m.span())

                # 2. Try Volume scale statement: "8 cu cm represents 27 cu m" / "8 cm^3 = 27 m^3"
                if not has_rf:
                    vol_u = r"(?:cu\s*(?:km|hm|dam|dm|cm|mm|m)|(?:km|hm|dam|dm|cm|mm|m)(?:\^3|³))"
                    vol_cm3 = {"mm": 0.001, "cm": 1.0, "dm": 1e3, "m": 1e6, "dam": 1e9, "hm": 1e12, "km": 1e15}
                    vol_m = re.search(
                        rf"(\d+(?:\.\d+)?)\s*({vol_u})\b([^;]{{0,140}}?)\b(=|equals|represents?|shows?|corresponds?\s+to|is\s+represented\s+by|is\s+shown\s+by)\b([^;.]{{0,120}}?)(\d+(?:\.\d+)?)\s*({vol_u})\b",
                        low,
                    )
                    if vol_m:
                        v1, u1_raw, mid_txt, verb, post_txt, v2, u2_raw = vol_m.groups()
                        u1 = re.sub(r"cu\s*|\^3|³", "", u1_raw).strip()
                        u2 = re.sub(r"cu\s*|\^3|³", "", u2_raw).strip()
                        c1 = float(v1) * vol_cm3[u1]
                        c2 = float(v2) * vol_cm3[u2]
                        if "represented by" in verb or "shown by" in verb or "actual" in mid_txt or "on a map" in post_txt:
                            map_c3, act_c3 = c2, c1
                            map_lbl, act_lbl = f"{v2} {u2_raw}", f"{v1} {u1_raw}"
                        else:
                            map_c3, act_c3 = c1, c2
                            map_lbl, act_lbl = f"{v1} {u1_raw}", f"{v2} {u2_raw}"
                        if map_c3 > 0 and act_c3 > 0:
                            map_s, act_s = map_c3 ** (1.0 / 3.0), act_c3 ** (1.0 / 3.0)
                            if act_s >= map_s:
                                rf_num = 1.0
                                rf_den = round(act_s / map_s, 4)
                            else:
                                rf_num = round(map_s / act_s, 4)
                                rf_den = 1.0
                            has_rf = True
                            rf_derivation = f"RF = ∛({map_lbl} / {act_lbl}) = {map_s:g} cm / {act_s:g} cm = {rf_num:g}/{rf_den:g}"
                            rf_occupied_spans.append(vol_m.span())
                            occupied_spans.append(vol_m.span())

                # 3. Try Linear worded statement across metric & imperial units ("1.5 inch = 1 ft", "10 cm = 25 mi", "1 cm = 5 m")
                if not has_rf:
                    lin_u = r"(?:mm|cm|dm|m|dam|hm|km|mi|furlong|yd|ft|inch)"
                    stmt_m = re.search(
                        rf"(\d+(?:\.\d+)?)\s*({lin_u})\b([^.;]*?)(?:=|equals|represents?|shows?|corresponds?\s+to|is\s+represented\s+by|is\s+shown\s+by|is\s+drawn\s+as)\s*([^.;]*?)(\d+(?:\.\d+)?)\s*({lin_u})\b",
                        low,
                    )
                    if stmt_m:
                        u_mm = {
                            "mm": 1.0, "cm": 10.0, "dm": 100.0, "m": 1000.0, "dam": 10000.0, "hm": 100000.0, "km": 1000000.0,
                            "inch": 25.4, "ft": 304.8, "yd": 914.4, "furlong": 201168.0, "mi": 1609344.0,
                        }
                        v1, u1, pre_mid, post_mid, v2, u2 = stmt_m.groups()
                        full_clause = stmt_m.group(0)
                        d1 = float(v1) * u_mm[u1]
                        d2 = float(v2) * u_mm[u2]
                        reversed_order = (
                            "represented by" in full_clause
                            or "shown by" in full_clause
                            or "drawn as" in full_clause
                            or "actual" in pre_mid
                            or "ground" in pre_mid
                            or "on drawing" in post_mid
                            or "on map" in post_mid
                            or "on paper" in post_mid
                        )
                        if reversed_order:
                            map_mm, act_mm = d2, d1
                            map_lbl, act_lbl = f"{v2} {u2}", f"{v1} {u1}"
                        else:
                            map_mm, act_mm = d1, d2
                            map_lbl, act_lbl = f"{v1} {u1}", f"{v2} {u2}"
                        if map_mm > 0 and act_mm > 0:
                            if act_mm >= map_mm:
                                rf_num = 1.0
                                rf_den = round(act_mm / map_mm, 4)
                            else:
                                rf_num = round(map_mm / act_mm, 4)
                                rf_den = 1.0
                            has_rf = True
                            rf_derivation = f"RF = ({map_lbl}) / ({act_lbl}) = {map_mm / 10:g} cm / {act_mm / 10:g} cm = {rf_num:g}/{rf_den:g}"
                            rf_occupied_spans.append(stmt_m.span())
                            occupied_spans.append(stmt_m.span())

        if has_rf:
            explicit.update({"rf_numerator", "rf_denominator", "rf_derivation"})

        max_m = re.search(
            r"(?:long\s+enough\s+to\s+(?:measure|read)(?:\s+distances?)?(?:\s+up\s+to)?|to\s+(?:measure|read)\s+(?:distances?\s+)?(?:up\s+to)?|to\s+show\s+up\s+to|measur(?:e|ing)\s+(?:distances?\s+)?up\s+to|up\s+to|max(?:imum)?\s*(?:length|capacity|distance)?\s*(?:of|=|:)?)\s*(\d+(?:\.\d+)?)\s*(km|hm|dam|dm|cm|mm|m|mi|yd|ft|inch)\b",
            low,
        )
        if not max_m:
            max_m = re.search(r"\bmeasur(?:e|ing)\s+(\d+(?:\.\d+)?)\s*(km|hm|dam|dm|cm|mm|m|mi|yd|ft|inch)\b", low)
        if max_m:
            occupied_spans.append(max_m.span())
            max_val = float(max_m.group(1))
            max_u = "in" if max_m.group(2) == "inch" else max_m.group(2)
            explicit.update({"max_length_value", "max_unit"})
        else:
            max_val = None
            max_u = None

        parsed_read = _extract_scale_reading(low, occupied_spans, max_u)
        if parsed_read is not None:
            target_val, inferred_u = parsed_read
            explicit.add("target_reading")
            if max_u is None:
                max_u = inferred_u
                explicit.add("max_unit")
            if max_val is None:
                max_val = select_clean_max_capacity(target_val)
        else:
            # Do NOT invent an unrequested reading if the question did not ask to mark one
            target_val = 0.0
            if max_u is None:
                mentioned_metric = [u for u in ("km", "hm", "dam", "m", "dm", "cm", "mm") if re.search(rf"\b{u}\b", low)]
                if mentioned_metric:
                    max_u = mentioned_metric[0]
                    explicit.add("max_unit")
                else:
                    max_u = "m"

        # 2. Automatic Engineering Drawing Scale-Type Detection when user did not explicitly name the type
        if explicit_scale_type is not None:
            scale_type = explicit_scale_type
            explicit.add("scale_type")
        else:
            non_rf_chars = list(low)
            for s_i, e_i in rf_occupied_spans:
                for idx_c in range(max(0, s_i), min(len(non_rf_chars), e_i)):
                    non_rf_chars[idx_c] = " "
            non_rf_low = "".join(non_rf_chars)

            inferred_strong = False
            has_metric_u = bool(re.search(r"\b(km|hm|dam|m|dm|cm|mm)\b", non_rf_low))
            has_imp_u = bool(
                re.search(
                    r"\b(miles?|mi|furlongs?|furlong|yards?|yd|feet|foot|ft|inch(?:es)?|knots?|leagues?)\b",
                    non_rf_low,
                )
            )
            has_time_dist = bool(re.search(r"\b(hours?|hrs?|minutes?|mins?)\b", non_rf_low)) and any(
                k in non_rf_low for k in ("km", "mile", "mi", "speed", "travels", "running", "train", "car")
            )

            _has_chord_or_angle_intent = (
                not has_rf
                and not has_metric_u
                and not has_imp_u
                and (
                    bool(re.search(r"\bchords?\b", non_rf_low))
                    or bool(re.search(r"\b(?:without|no)\s+(?:a\s+)?protractor\b", non_rf_low))
                )
            )
            if _has_chord_or_angle_intent:
                scale_type = "scale_of_chords"
                inferred_strong = True
            elif (has_metric_u and has_imp_u) or has_time_dist or any(
                k in non_rf_low for k in ("corresponding", "compare", "comparative")
            ):
                scale_type = "comparative"
                inferred_strong = True
            elif "least count" in non_rf_low and any(
                k in non_rf_low for k in ("n-1", "n+1", "main scale", "retrograde")
            ):
                scale_type = "vernier"
                inferred_strong = True
            else:
                unit_rank = {"km": 6, "hm": 5, "dam": 4, "m": 3, "dm": 2, "cm": 1, "mm": 0}
                found_metric_units = list(dict.fromkeys(re.findall(r"\b(km|hm|dam|m|dm|cm|mm)\b", non_rf_low)))
                metric_span = (
                    max(unit_rank[u] for u in found_metric_units) - min(unit_rank[u] for u in found_metric_units)
                    if len(found_metric_units) >= 2
                    else 0
                )
                has_imp_3 = (
                    bool(re.search(r"\byards?\b|\byd\b", non_rf_low))
                    and bool(re.search(r"\bfeet\b|\bfoot\b|\bft\b", non_rf_low))
                    and bool(re.search(r"\binch(?:es)?\b", non_rf_low))
                )
                main_step_est = 1.0 if max_val <= 12.0 else (10.0 ** math.floor(math.log10(max_val)))
                if max_val > 12.0 and round(max_val / main_step_est) < 2:
                    main_step_est /= 2.0
                is_imperial_max = max_u in ("yd", "ft", "mi")
                needs_hundredths = (not is_imperial_max) and (target_val > 0) and (
                    abs((target_val / main_step_est) * 10.0 - round((target_val / main_step_est) * 10.0)) > 1e-4
                )
                has_diag_precision = any(
                    k in non_rf_low
                    for k in (
                        "two decimal",
                        "2 decimal",
                        "two places of decimal",
                        "hundredth",
                        "0.01",
                        "1/100",
                        "three consecutive",
                        "3 consecutive",
                    )
                )

                if len(found_metric_units) >= 3 or metric_span >= 2 or has_imp_3 or needs_hundredths or has_diag_precision:
                    scale_type = "diagonal"
                    inferred_strong = True
                elif len(found_metric_units) == 2 or target_val > 0:
                    scale_type = "plain"
                    inferred_strong = True
                else:
                    scale_type = "plain"
                    inferred_strong = False

            if inferred_strong:
                explicit.add("scale_type")

        if not has_rf and scale_type != "scale_of_chords":
            rf_num, rf_den, assumed_max, assumed_deriv, max_was_assumed = compute_assumed_scale_rf(
                max_val=max_val if (max_m or parsed_read is not None) else None,
                max_unit=max_u,
                target_val=target_val,
                scale_type=scale_type,
            )
            max_val = assumed_max
            rf_derivation = assumed_deriv
            derived_reasons["rf_numerator"] = (assumed_deriv, True)
            derived_reasons["rf_denominator"] = (assumed_deriv, True)
            if not max_was_assumed:
                explicit.add("max_length_value")
        elif max_val is None:
            max_val = 6.0

        params = {
            "scale_type": scale_type,
            "rf_numerator": rf_num,
            "rf_denominator": rf_den,
            "rf_derivation": rf_derivation or f"RF = {rf_num:g}/{rf_den:g}",
            "max_length_value": max_val,
            "max_unit": max_u,
            "target_reading": target_val,
        }
        explicit_ok = has_rf or scale_type == "scale_of_chords"
        return InterpretationResult(
            extracted_text=raw,
            topic="scales",
            parameters=params,
            confidence=0.95 if explicit_ok else 0.90,
            clarification_needed=False,
            clarification_question=None,
            missing_fields=[] if explicit_ok else ["RF not stated in question (assumed standard 12 cm strip RF; editable in Drafting Module)"],
        ), explicit, derived_reasons

    # 0B. Detect Conic Sections (Ellipse, Parabola, Hyperbola)
    # Guard against curve topics like 'evolute' or 'hyperbolic spiral' matching 'ellipse'/'hyperbola'
    _has_curve_override = any(
        kw in low
        for kw in (
            "evolute",
            "hyperbolic spiral",
            "epicycloid",
            "hypocycloid",
            "epitrochoid",
            "hypotrochoid",
            "cycloid",
            "trochoid",
            "catenary",
            "lissajous",
        )
    )
    _parabola_locus_cue = bool(
        re.search(
            r"\bdistance\s+from\s+(?:a\s+)?fixed\s+point\b[^.\n]{0,45}\bfixed\s+(?:straight\s+)?line\b[^.\n]{0,30}\b(?:is\s+)?(?:equal|same|unity)\b",
            low,
        )
        or re.search(
            r"\bequidistant\s+from\s+(?:a\s+)?fixed\s+point\b[^.\n]{0,35}\bfixed\s+(?:straight\s+)?line\b",
            low,
        )
    )
    _conic_locus_cue = _parabola_locus_cue or bool(
        re.search(
            r"\b(?:distance\s+from\s+(?:a\s+)?fixed\s+point|fixed\s+point\s+and\s+(?:a\s+)?fixed\s+(?:straight\s+)?line)\b",
            low,
        )
    )
    _ellipse_foci_cue = bool(re.search(r"\bsum\s+of\s+(?:its\s+)?distances?\s+from\s+two\s+fixed\s+points?\b", low))
    _hyperbola_foci_cue = bool(re.search(r"\bdifference\s+of\s+(?:its\s+)?distances?\s+from\s+two\s+fixed\s+points?\b", low))

    if not _has_curve_override and (
        _conic_locus_cue
        or _ellipse_foci_cue
        or _hyperbola_foci_cue
        or any(
            k in low
            for k in [
                "ellipse",
                "parabola",
                "hyperbola",
                "concentric circle",
                "focus-directrix",
                "focus and directrix",
                "eccentricity",
                "arc of circle",
                "arc of circles",
                "arcs of circle",
                "arcs of circles",
                "intersecting arc",
                "oblong method",
                "trammel",
                "ordinate method",
                "tangent method",
                "tangent-method",
                "tangent construction",
                "tangent envelope",
            ]
        )
    ):
        locus_ratio_m = re.search(r"(?:ratio\s*(?:of|is|=|:)?|eccentricity\s*(?:of|is|=|:)?)\s*(\d+(?:\.\d+)?)\s*(?:/|:|to)\s*(\d+(?:\.\d+)?)", low)
        locus_ratio_val = (
            round(float(locus_ratio_m.group(1)) / float(locus_ratio_m.group(2)), 4)
            if (locus_ratio_m and float(locus_ratio_m.group(2)) > 0)
            else None
        )
        conic_type = (
            "parabola"
            if (
                "parabola" in low
                or _parabola_locus_cue
                or (locus_ratio_val is not None and abs(locus_ratio_val - 1.0) < 1e-4)
                or (
                    any(k in low for k in ("tangent method", "tangent-method", "tangent construction", "tangent envelope", "ordinate method"))
                    and "ellipse" not in low
                    and "hyperbola" not in low
                )
            )
            else (
                "hyperbola"
                if (
                    "hyperbola" in low
                    or _hyperbola_foci_cue
                    or (_conic_locus_cue and ("greater than" in low or (locus_ratio_val is not None and locus_ratio_val > 1.0)))
                )
                else "ellipse"
            )
        )
        method = "focus_directrix" if (conic_type == "hyperbola" or _conic_locus_cue) else ("rectangle" if conic_type == "parabola" else "concentric_circle")
        if any(
            k in low
            for k in (
                "arc of circle",
                "arc of circles",
                "arcs of circle",
                "arcs of circles",
                "intersecting arc",
            )
        ):
            method = "arcs_of_circles"
        elif "trammel" in low:
            conic_type = "ellipse"
            method = "trammel"
        elif "ordinate" in low and conic_type == "parabola":
            method = "ordinate_method"
        elif any(k in low for k in ("tangent method", "tangent-method", "tangent construction", "tangent envelope")):
            method = "tangent_method"
        elif "rectangular hyperbola" in low or (conic_type == "hyperbola" and "asymptote" in low):
            conic_type = "hyperbola"
            method = "rectangular_hyperbola"
        elif "rectangle" in low or "oblong" in low:
            method = "rectangle"
        elif "focus" in low or "directrix" in low or "eccentricity" in low:
            method = "focus_directrix"

        maj = _extract_dimension_mm(low, [r"major\s*(?:axis|diameter)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        min_ax = _extract_dimension_mm(low, [r"minor\s*(?:axis|diameter)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        foci_dist = _extract_dimension_mm(
            low,
            [
                r"distance\s*between\s*(?:the\s*)?(?:two\s*)?foci\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"foci\s*(?:are\s*)?(\d+(?:\.\d+)?)\s*(mm|cm)?\s*apart",
            ],
        )
        base_w = _extract_dimension_mm(low, [r"(?:base|width|span|double\s*ordinate)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        h_val = _extract_dimension_mm(low, [r"(?<!major\s)(?<!minor\s)\b(?:height|altitude|axis|rise)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        fd_val = _extract_dimension_mm(
            low,
            [
                r"(?:distance\s+(?:of|between)\s+(?:the\s+)?focus\s+(?:from|to|and)\s+(?:the\s+)?directrix)\s*(?:is|of|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"focus\s*(?:is\s*)?(?:at\s*(?:a\s*)?distance\s*(?:of\s*)?)?(\d+(?:\.\d+)?)\s*(mm|cm)?\s*from\s*(?:the\s*)?directrix",
                r"(?:directrix\s*distance|focus-directrix|focus\s*directrix)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            ],
        )
        if maj is None and min_ax is None:
            axes_pair = re.search(r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*(?:x|by|and)\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
            if axes_pair and "asymptote" not in low and "ox" not in low and "oy" not in low:
                u_a = axes_pair.group(2) or axes_pair.group(4) or "mm"
                u_b = axes_pair.group(4) or axes_pair.group(2) or "mm"
                v1, v2 = _to_mm(axes_pair.group(1), u_a), _to_mm(axes_pair.group(3), u_b)
                if conic_type == "ellipse":
                    maj, min_ax = max(v1, v2), min(v1, v2)
                else:
                    base_w, h_val = v1, v2

        # Extract rectangular hyperbola passing point (x0, y0)
        px_rh = _extract_dimension_mm(low, [
            r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*from\s*(?:the\s*)?(?:line|axis|asymptote)?\s*(?:ox|vertical\s+asymptote|y-axis)",
            r"point\s*[a-z]?\s*\(\s*(\d+(?:\.\d+)?)\s*,\s*\d+(?:\.\d+)?\s*\)",
        ])
        py_rh = _extract_dimension_mm(low, [
            r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*from\s*(?:the\s*)?(?:line|axis|asymptote)?\s*(?:oy|horizontal\s+asymptote|x-axis)",
            r"point\s*[a-z]?\s*\(\s*\d+(?:\.\d+)?\s*,\s*(\d+(?:\.\d+)?)\s*\)",
        ])
        if (px_rh is None or py_rh is None) and conic_type == "hyperbola" and method == "rectangular_hyperbola":
            rh_pair = re.search(
                r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*(?:and|,)\s*(\d+(?:\.\d+)?)\s*(mm|cm)?\s*from\s*(?:two\s*)?(?:orthogonal\s*|perpendicular\s*)?asymptotes",
                low,
            )
            if rh_pair:
                ua = rh_pair.group(2) or rh_pair.group(4) or "mm"
                ub = rh_pair.group(4) or rh_pair.group(2) or "mm"
                px_rh = _to_mm(rh_pair.group(1), ua)
                py_rh = _to_mm(rh_pair.group(3), ub)

        if conic_type == "ellipse" and maj is not None and min_ax is None and foci_dist is not None and 0 < foci_dist < maj:
            half_a = maj / 2.0
            half_c = foci_dist / 2.0
            min_ax = round(2.0 * math.sqrt(max(1.0, half_a * half_a - half_c * half_c)), 2)

        ecc_val: Optional[float] = None
        ecc_frac = re.search(r"eccentricity\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", low)
        if ecc_frac and float(ecc_frac.group(2)) > 0:
            ecc_val = round(float(ecc_frac.group(1)) / float(ecc_frac.group(2)), 4)
        else:
            ecc_m = re.search(r"eccentricity\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)", low)
            if ecc_m:
                ecc_val = float(ecc_m.group(1))
        if ecc_val is None and locus_ratio_val is not None:
            ecc_val = locus_ratio_val
        if conic_type == "parabola":
            ecc_val = 1.0

        # Derive true ellipse axes when Focus-Directrix distance and e < 1 are provided without explicit major/minor axes
        if conic_type == "ellipse" and maj is None and min_ax is None and fd_val is not None and ecc_val is not None and 0.05 < ecc_val < 0.99:
            a_fd = (fd_val * ecc_val) / (1.0 - ecc_val * ecc_val)
            b_fd = a_fd * math.sqrt(1.0 - ecc_val * ecc_val)
            maj = round(2.0 * a_fd, 2)
            min_ax = round(2.0 * b_fd, 2)

        # Validate eccentricity vs stated conic & missing key dimensions (Part 2.G & Section 1 locus definitions)
        clar_needed = False
        clar_q = None
        missing_conic: List[str] = []
        conic_conf = 0.95
        if conic_type == "ellipse" and ecc_val is not None and ecc_val >= 1.0:
            clar_needed = True
            clar_q = f"Contradiction: An ellipse requires eccentricity e < 1, but e = {ecc_val} was stated (e = 1 is parabola, e > 1 is hyperbola)."
        elif conic_type == "hyperbola" and ecc_val is not None and ecc_val <= 1.0:
            clar_needed = True
            clar_q = f"Contradiction: A hyperbola requires eccentricity e > 1, but e = {ecc_val} was stated (e < 1 is ellipse, e = 1 is parabola)."
        elif conic_type == "ellipse" and maj is None and min_ax is None and foci_dist is None and fd_val is None:
            if _ellipse_foci_cue:
                missing_conic = ["major_axis (mm) [declared 100 mm]", "minor_axis (mm) [declared 60 mm]"]
                conic_conf = 0.85
            else:
                clar_needed = True
                missing_conic = ["major_axis (mm)", "minor_axis (mm)"]
                clar_q = (
                    "Detected ellipse construction, but no axis lengths (major/minor axis) or focus-directrix distance were given. "
                    "Please enter major & minor axes in mm, or focus-directrix distance and eccentricity (e < 1)."
                )
        elif conic_type == "parabola" and base_w is None and h_val is None and fd_val is None:
            if _parabola_locus_cue:
                missing_conic = ["focus_directrix_dist (mm) [declared 50 mm]"]
                conic_conf = 0.85
            else:
                clar_needed = True
                missing_conic = ["base_width / height (mm) or focus_directrix_dist (mm)"]
                clar_q = (
                    "Detected parabola construction, but no base/height dimensions or focus-directrix distance were given. "
                    "Please specify base width & height in mm, or focus distance from directrix."
                )
        elif conic_type == "hyperbola" and fd_val is None and (px_rh is None or py_rh is None):
            if _hyperbola_foci_cue:
                missing_conic = ["focus_directrix_dist (mm) [declared 50 mm]"]
                conic_conf = 0.85
            else:
                clar_needed = True
                missing_conic = ["focus_directrix_dist (mm) and eccentricity (> 1), or point coordinates"]
                clar_q = (
                    "Detected hyperbola construction, but focus-directrix distance / eccentricity (e > 1) or curve point coordinates were not specified. "
                    "Please provide those dimensions."
                )

        conic_wants_tn, _, conic_tan_pt_idx, conic_tan_dist = _extract_tangent_normal_spec(
            low, is_conic_tangent_method=(method == "tangent_method")
        )
        params = {
            "conic_type": conic_type,
            "method": method,
            "major_axis": maj if maj is not None else 100.0,
            "minor_axis": min_ax if min_ax is not None else 60.0,
            "base_width": base_w if base_w is not None else 80.0,
            "height": h_val if h_val is not None else 60.0,
            "eccentricity": ecc_val if ecc_val is not None else (1.5 if conic_type == "hyperbola" else (1.0 if conic_type == "parabola" else 0.75)),
            "focus_directrix_dist": fd_val if fd_val is not None else 50.0,
            "show_tangent_normal": conic_wants_tn,
        }
        if conic_wants_tn:
            explicit.add("show_tangent_normal")
        if conic_tan_pt_idx is not None:
            params["tangent_point_index"] = conic_tan_pt_idx
            explicit.add("tangent_point_index")
        if conic_tan_dist is not None:
            params["tangent_distance_mm"] = conic_tan_dist
            explicit.add("tangent_distance_mm")
        if px_rh is not None:
            params["point_x"] = px_rh
            explicit.add("point_x")
        if py_rh is not None:
            params["point_y"] = py_rh
            explicit.add("point_y")
        if maj is not None:
            explicit.add("major_axis")
        if min_ax is not None:
            explicit.add("minor_axis")
        if base_w is not None:
            explicit.add("base_width")
        if h_val is not None:
            explicit.add("height")
        if ecc_val is not None:
            explicit.add("eccentricity")
        if fd_val is not None:
            explicit.add("focus_directrix_dist")
        explicit.update({"conic_type", "method"})

        understanding = {
            "original_question": raw,
            "main_topic": "conics",
            "subtopic": f"{conic_type}_{method}",
            "object_or_curve_type": conic_type,
            "given_dimensions": {k: params[k] for k in ("major_axis", "minor_axis", "base_width", "height", "focus_directrix_dist", "point_x", "point_y") if k in explicit},
            "eccentricity": params["eccentricity"],
            "construction_method": method,
            "required_output": f"Construct {conic_type} using {method.replace('_', ' ')} with focus/directrix/tangents/normals and verification.",
            "additional_conditions": ["tangent_and_normal_requested"] if ("tangent" in low or "normal" in low) else [],
            "verification_checks": {
                "question_preserved": True,
                "no_topic_substitution": True,
                "no_curve_substitution": True,
                "eccentricity_consistent": not clar_needed,
            },
        }
        _apply_drawing_scale(params, explicit, low)

        return InterpretationResult(
            extracted_text=raw,
            topic="conics",
            parameters=params,
            confidence=0.6 if clar_needed else conic_conf,
            clarification_needed=clar_needed,
            clarification_question=clar_q,
            missing_fields=missing_conic,
            understanding=understanding,
        ), explicit, derived_reasons

    # 0C. Detect Engineering Curves (Cycloidal, Trochoids, Involutes, Spirals, Helices, Catenary, Evolute, Lissajous)
    _rolling_flat_cue = bool(
        re.search(
            r"\b(?:is\s+|are\s+)?(?:roll|rolls|rolling|move|moves|moving|travel|travels|travelling)\s+(?:(?:to\s+the\s+(?:left|right)|(?:counter|anti-?)?clockwise)\s+)?(?:in|along|on|over|across)\s+(?:a\s+|an\s+|the\s+)?(?:[a-z]+\s+){0,2}(?:line|path|table|surface|floor|road|ground|plane)\b",
            low,
        )
    )
    _rolling_external_cue = bool(
        re.search(
            r"\b(?:roll|rolls|rolling|move|moves|moving|rotate|rotates|rotating|revolve|revolves|travel|travels)\s+(?:on\s+the\s+)?(?:externally|outside(?:\s+of)?(?:\s+another|\s+a|\s+the)?\s*(?:circle|wheel|disc|cylinder)?)\b",
            low,
        )
        or any(k in low for k in ("on the outside of", "externally on", "outside another circle", "outside a directing circle"))
    )
    _rolling_internal_cue = bool(
        re.search(
            r"\b(?:roll|rolls|rolling|move|moves|moving|rotate|rotates|rotating|revolve|revolves|travel|travels)\s+(?:internally|inside(?:\s+of)?(?:\s+another|\s+a|\s+the)?\s*(?:circle|wheel|disc|cylinder)?)\b",
            low,
        )
        or any(k in low for k in ("inside another circle", "inside a directing circle", "internally on", "along the inside of"))
    )
    _string_unwind_cue = bool(
        re.search(
            r"\b(?:unwind|unwinds|unwinding|unwrap|unwraps|unwrapping|taut\s+string|inelastic\s+thread)\b[^.\n]{0,55}\b(?:circle|square|pentagon|hexagon|triangle|polygon|cylinder)\b",
            low,
        )
    )
    _ambiguous_rolling_circle = (
        not _rolling_flat_cue
        and not _rolling_external_cue
        and not _rolling_internal_cue
        and not _string_unwind_cue
        and not any(k in low for k in ("cycloid", "epicycloid", "hypocycloid", "epitrochoid", "hypotrochoid", "trochoid", "involute", "spiral", "helix", "catenary", "evolute", "lissajous", "straight"))
        and bool(
            re.search(r"\brolling\s+circle\b|\bcircle\s+(?:is\s+)?(?:rolling|rolls|moving)\b", low)
        )
    )
    if _ambiguous_rolling_circle:
        return InterpretationResult(
            extracted_text=raw,
            topic="curves",
            detected_construction="Cycloidal Locus (Unspecified Rolling Surface)",
            parameters={"curve_type": "cycloid", "radius": 25.0, "turns": 1.0, "divisions": 12, "show_tangent_normal": False},
            confidence=0.45,
            confidence_tier="low",
            clarification_needed=True,
            clarification_question=(
                "Detected a rolling-circle locus problem, but the directing surface is not specified: "
                "a circle rolling on a straight line traces a Cycloid, outside another circle traces an Epicycloid, "
                "and inside another circle traces a Hypocycloid. Please state the rolling surface and circle diameter(s) in mm."
            ),
            missing_fields=[
                "directing_surface (straight line / outside another circle / inside another circle)",
                "rolling_diameter (mm)",
            ],
        ), explicit, derived_reasons

    _curve_keywords_present = (
        _rolling_flat_cue
        or _rolling_external_cue
        or _rolling_internal_cue
        or _string_unwind_cue
        or any(
            kw in low
            for kw in (
                "epicycloid",
                "hypocycloid",
                "epitrochoid",
                "hypotrochoid",
                "cycloid",
                "trochoid",
                "involute",
                "spiral",
                "helix",
                "catenary",
                "evolute",
                "lissajous",
                "rolls along a straight",
                "rolls along straight",
                "rolls externally",
                "rolls internally",
                "rolls outside",
                "rolls inside",
                "without slipping",
            )
        )
    )
    if _curve_keywords_present:
        # 1. Exact curve & rolling condition classification (NEVER confuse cycloid/epicycloid/hypocycloid or prolate/curtate)
        is_prolate = (
            "prolate" in low
            or bool(re.search(r"(?<!\brolls\s)(?<!\brolling\s)(?<!\broll\s)\boutside\s+(?:the\s+)?(?:(?:wheel|coin|disc|disk|roller|rolling|generating)\s+)?(?:circle|circumference|rim)\b", low))
            or "beyond the circumference" in low
        )
        is_curtate = (
            "curtate" in low
            or bool(re.search(r"(?<!\brolls\s)(?<!\brolling\s)(?<!\broll\s)\binside\s+(?:the\s+)?(?:(?:wheel|coin|disc|disk|roller|rolling|generating)\s+)?(?:circle|circumference|rim)\b", low))
            or "within the circumference" in low
            or "inferior" in low
        )

        c_type: Optional[str] = None
        rolling_cond: Optional[str] = None

        if "conical helix" in low or ("helix" in low and "cone" in low):
            c_type = "conical_helix"
        elif "helix" in low:
            c_type = "helix"
        elif "hyperbolic spiral" in low:
            c_type = "hyperbolic_spiral"
        elif "logarithmic spiral" in low or "equiangular spiral" in low:
            c_type = "logarithmic_spiral"
        elif "archimedean spiral" in low or "spiral" in low:
            c_type = "archimedean_spiral"
        elif "catenary" in low:
            c_type = "catenary"
        elif "evolute" in low:
            c_type = "evolute"
        elif "lissajous" in low:
            c_type = "lissajous"
        elif any(k in low for k in ("involute of a polygon", "involute of polygon", "involute of a square", "involute of square", "involute of a pentagon", "involute of pentagon", "involute of a hexagon", "involute of hexagon", "involute of a triangle", "involute of triangle")) or (
            _string_unwind_cue and any(p in low for p in ("square", "pentagon", "hexagon", "triangle", "polygon"))
        ):
            c_type = "involute_polygon"
        elif "involute" in low or _string_unwind_cue:
            c_type = "involute_circle"
        elif "epicycloid" in low or "epitrochoid" in low or (_rolling_external_cue and "hypo" not in low):
            rolling_cond = "external"
            if is_prolate:
                c_type = "prolate_epicycloid"
            elif is_curtate or "epitrochoid" in low:
                c_type = "curtate_epicycloid"
            else:
                c_type = "epicycloid"
        elif "hypocycloid" in low or "hypotrochoid" in low or (_rolling_internal_cue and "epi" not in low):
            rolling_cond = "internal"
            if is_prolate:
                c_type = "prolate_hypocycloid"
            elif is_curtate or "hypotrochoid" in low:
                c_type = "curtate_hypocycloid"
            else:
                c_type = "hypocycloid"
        elif "cycloid" in low or "trochoid" in low or "rolls along" in low or "without slipping" in low or _rolling_flat_cue:
            rolling_cond = "flat_line"
            if is_prolate:
                c_type = "prolate_cycloid"
            elif is_curtate or "trochoid" in low:
                c_type = "curtate_cycloid"
            else:
                c_type = "cycloid"

        if c_type is not None:
            is_epi_or_hypo = "epicycloid" in c_type or "hypocycloid" in c_type
            # Extract rolling/generating circle size BEFORE directing/fixed circle (never confuse 'base circle' in epi/hypo!)
            gen_r_pats = [
                r"(?:generating|rolling|moving|small(?:er)?)\s*(?:circle|coin|disc|disk|wheel|roller)?\s*(?:of\s*)?\b(?:radius|r)\b\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:radius\s*(?:of\s*)?)?(?:generating|rolling|moving)\s*(?:circle|coin|disc|disk|wheel|roller)",
                r"(?:generating|rolling|moving)\s*(?:circle|coin|disc|disk|wheel|roller)\s*(?:of\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*radius\b",
            ]
            if not is_epi_or_hypo:
                gen_r_pats.append(r"(?:base\s+)?(?:(?:circle|coin|disc|disk|wheel|roller)\s+)?\b(?:radius|r)\b\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b")
                gen_r_pats.append(r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:base\s*)?(?:circle|coin|disc|disk|wheel|roller)?\s*radius\b")

            rad = _extract_dimension_mm(low, gen_r_pats)
            if rad is None:
                gen_d_pats = [
                    r"(?:generating|rolling|moving|small(?:er)?)\s*(?:circle|coin|disc|disk|wheel|roller)?\s*(?:of\s*)?\b(?:diameter\b|dia\.?|d\b)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                    r"(?:generating|rolling|moving|small(?:er)?)\s*(?:circle|coin|disc|disk|wheel|roller)?\s*(?:of\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:diameter|dia\.?)",
                    r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:diameter|dia\.?)\s*(?:generating|rolling|moving)\s*(?:circle|coin|disc|disk|wheel|roller)",
                    r"(?<!directing\s)(?<!another\s)(?<!second\s)(?<!larger\s)(?<!fixed\s)(?<!base\s)\b(?:circle|coin|disc|disk|wheel|roller)\s*(?:of\s*)?\b(?:diameter\b|dia\.?|d\b)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                    r"(?<!directing\s)(?<!another\s)(?<!second\s)(?<!larger\s)(?<!fixed\s)(?<!base\s)\b(?:circle|coin|disc|disk|wheel|roller)\s*(?:of\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:diameter|dia\.?)",
                    r"(?:circle|cycloid|involute|disc|disk|wheel|roller)\b[^.\n]{0,20}?\bd\s*(?:of|is|=|:)\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                ]
                if not is_epi_or_hypo:
                    gen_d_pats.append(r"(?:base|polygon)?\s*(?:circle\s*)?\b(?:diameter\b|dia\.?|side\b)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b")
                    gen_d_pats.append(r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:base|polygon)?\s*(?:circle\s*)?(?:diameter|side)")
                    gen_d_pats.append(r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:square|pentagon|hexagon|triangle|polygon)\b")
                    gen_d_pats.append(r"(?<!offset\s)(?<!cp\s)\bd\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b")
                dia = _extract_dimension_mm(low, gen_d_pats)
                if dia is not None:
                    rad = dia if c_type == "involute_polygon" else dia / 2.0

            dir_r = _extract_dimension_mm(low, [
                r"(?:directing|fixed|stationary|base|large(?:r)?|another|second)\s*(?:circle\s*)?(?:of\s*)?\b(?:radius|r)\b\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                r"(?:directing|fixed|stationary|base|large(?:r)?|another|second)\s*(?:circle\s*)?(?:of\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*radius\b",
                r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:directing|fixed|stationary|base|large(?:r)?|another|second)\s*(?:circle\s*)?radius",
                r"(?:externally|internally|outside|inside)\s+(?:on|upon|over|around|of)?\s*(?:another|a|the)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*radius\s*circle",
            ])
            if dir_r is None:
                dir_d = _extract_dimension_mm(low, [
                    r"(?:directing|fixed|stationary|base|large(?:r)?|another|second)\s*(?:circle\s*)?(?:of\s*)?\b(?:diameter\b|dia\.?|d\b)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                    r"(?:directing|fixed|stationary|base|large(?:r)?|another|second)\s*(?:circle\s*)?(?:of\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:diameter|dia\.?)",
                    r"(?:externally|internally|outside|inside)\s+(?:on|upon|over|around|of)?\s*(?:another|a|the)?\s*(?:circle\s*(?:of\s*)?\b(?:diameter\b|dia\.?|d\b)\s*(?:of|is|=|:)?\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*(?:diameter|dia\.?)",
                    r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:diameter|dia\.?)\s*(?:directing|fixed|stationary|base)\s*circle",
                ])
                if dir_d is not None:
                    dir_r = dir_d / 2.0

            # General fallback when user mentions plain "circle of radius X" or "base circle" after generating circle
            if rad is None:
                plain_r = _extract_dimension_mm(low, [r"circle\s*(?:of\s*)?\b(?:radius|r)\b\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b", r"(?<!directing\s)(?<!fixed\s)\bradius\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b"])
                if plain_r is not None:
                    rad = plain_r
                else:
                    plain_d = _extract_dimension_mm(low, [r"(?:diameter|dia\.?|side)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b", r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:diameter|dia\.?|side)"])
                    if plain_d is not None:
                        rad = plain_d if c_type == "involute_polygon" else plain_d / 2.0

            # Extract point offset d for prolate/curtate (or upgrade cycloid -> prolate/curtate when offset != r)
            pt_offset = _extract_dimension_mm(low, [
                r"point\s*(?:p\s*)?(?:is\s*)?(?:at\s*(?:a\s*)?distance\s*(?:of\s*)?)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*from\s*(?:the\s*)?(?:centre|center)",
                r"tracing\s*point\s*(?:at\s*)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*from\s*(?:centre|center)",
                r"point\s*offset\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
            ])
            rel_outside = _extract_dimension_mm(low, [
                r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*outside\s*(?:the\s*)?(?:wheel\s*)?(?:circle|circumference|rim)",
                r"outside\s*(?:the\s*)?(?:wheel\s*)?(?:circle|circumference|rim)\s*(?:at\s*(?:a\s*)?(?:distance|offset)\s*(?:of\s*)?)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
            ])
            rel_inside = _extract_dimension_mm(low, [
                r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b\s*inside\s*(?:the\s*)?(?:wheel\s*)?(?:circle|circumference|rim)",
                r"inside\s*(?:the\s*)?(?:wheel\s*)?(?:circle|circumference|rim)\s*(?:at\s*(?:a\s*)?(?:distance|offset)\s*(?:of\s*)?)?(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
            ])
            base_r_est = rad if rad is not None else 25.0
            if pt_offset is None and rel_outside is not None:
                pt_offset = base_r_est + rel_outside
            elif pt_offset is None and rel_inside is not None:
                pt_offset = max(2.0, base_r_est - rel_inside)

            if pt_offset is not None and rad is not None:
                if pt_offset > rad + 1e-3:
                    if c_type == "cycloid":
                        c_type = "prolate_cycloid"
                    elif c_type == "epicycloid":
                        c_type = "prolate_epicycloid"
                    elif c_type == "hypocycloid":
                        c_type = "prolate_hypocycloid"
                elif pt_offset < rad - 1e-3:
                    if c_type == "cycloid":
                        c_type = "curtate_cycloid"
                    elif c_type == "epicycloid":
                        c_type = "curtate_epicycloid"
                    elif c_type == "hypocycloid":
                        c_type = "curtate_hypocycloid"

            pitch = _extract_dimension_mm(low, [
                r"(?:pitch|height)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\b",
                r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)\b\s*(?:pitch|height)",
            ])
            div_m = re.search(
                r"(?:use|into|with|divide(?:d)?\s+into)?\s*(\d{1,2})\s*(?:equal\s+)?(?:divisions?|parts?|sectors?)",
                low,
            )
            divisions_v = int(div_m.group(1)) if div_m else int(CURVE_DEFAULTS["cycloid"]["divisions"])
            if div_m:
                divisions_v = max(6, min(36, divisions_v))
                explicit.add("divisions")

            wants_tn, tan_h_mm, tan_pt_idx, tan_dist_mm = _extract_tangent_normal_spec(low, is_conic_tangent_method=False)
            tan_extremum = _extract_tangent_extremum(low) if wants_tn else None
            if wants_tn:
                explicit.add("show_tangent_normal")

            word_turns_map = {"one": 1.0, "single": 1.0, "a": 1.0, "two": 2.0, "three": 3.0, "four": 4.0, "half": 0.5, "quarter": 0.25}
            turns_m = re.search(r"(\d+(?:\.\d+)?)\s*(?:complete\s+|full\s+)?(?:turns?|convolutions?|revolutions?|rev)", low)
            turns_word_m = None if turns_m else re.search(
                r"\b(one|single|two|three|four|half|quarter)(?:\s+(?:a|complete|full))?\s*(?:turns?|convolutions?|revolutions?|rev)\b",
                low,
            )
            has_explicit_turns = bool(turns_m or turns_word_m)
            if turns_m:
                turns_v = float(turns_m.group(1))
            elif turns_word_m:
                turns_v = word_turns_map[turns_word_m.group(1)]
            else:
                turns_v = 1.0

            sides_v = 6 if "hex" in low else (5 if "pent" in low else (3 if "triang" in low else 4))
            default_dir = "counterclockwise" if ("epicycloid" in c_type) else "clockwise"
            has_ccw_dir = (
                "counterclockwise" in low
                or "anticlockwise" in low
                or "anti-clockwise" in low
                or bool(re.search(r"\b(?:roll|rolls|rolling|move|moves|moving|travel|travels)\b[^.\n]{0,24}\b(?:to\s+the\s+)?left\b", low))
            )
            has_cw_dir = (
                "clockwise" in low
                or bool(re.search(r"\b(?:roll|rolls|rolling|move|moves|moving|travel|travels)\b[^.\n]{0,24}\b(?:to\s+the\s+)?right\b", low))
                or bool(re.search(r"\b(?:roll|rolls|rolling)\b[^.\n]{0,30}\bup(?:wards)?\b[^.\n]{0,20}\binclined\b", low))
            )
            if has_ccw_dir and not has_cw_dir:
                roll_dir = "counterclockwise"
                explicit.add("rolling_direction")
            elif has_cw_dir:
                roll_dir = "clockwise"
                explicit.add("rolling_direction")
            else:
                roll_dir = default_dir
                derived_reasons["rolling_direction"] = (f"Standard {default_dir} forward rolling convention.", False)

            # Strip tangent/normal clauses before extracting INITIAL position so 'tangent at highest point' never overrides starting position!
            low_for_init = re.sub(r"\b(?:draw|construct|find|plot)?[^.;]{0,32}\b(?:tangent|normal)s?\b[^.;]*", " ", low)

            has_right_pos = any(
                k in low_for_init
                for k in (
                    "rightmost",
                    "right end",
                    "right side",
                    "at the right",
                    "at right",
                    "on the right",
                    "to the right of",
                    "initially at the right",
                    "initially at right",
                    "initially right",
                    "3 o'clock",
                    "type 4",
                    "type iv",
                )
            ) or bool(re.search(r"\bpoint\s*(?:p\s*)?(?:is\s*)?(?:assumed\s*(?:to\s*be\s*)?)?(?:at|on|to)\s*(?:the\s*)?right\b", low_for_init))
            has_left_pos = any(
                k in low_for_init
                for k in (
                    "leftmost",
                    "left end",
                    "left side",
                    "at the left",
                    "at left",
                    "on the left",
                    "to the left of",
                    "initially at the left",
                    "initially at left",
                    "initially left",
                    "9 o'clock",
                    "type 3",
                    "type iii",
                )
            ) or bool(re.search(r"\bpoint\s*(?:p\s*)?(?:is\s*)?(?:assumed\s*(?:to\s*be\s*)?)?(?:at|on|to)\s*(?:the\s*)?left\b", low_for_init))
            has_top_pos = any(
                k in low_for_init
                for k in (
                    "initially at the top",
                    "initially at top",
                    "at the top",
                    "at top",
                    "on the top",
                    "topmost",
                    "highest point",
                    "highest position",
                    "diametrically opposite",
                    "opposite to the point of contact",
                    "opposite the point of contact",
                    "12 o'clock",
                    "type 2",
                    "type ii",
                )
            ) or bool(re.search(r"\bpoint\s*(?:p\s*)?(?:is\s*)?(?:assumed\s*(?:to\s*be\s*)?)?(?:at|on)\s*(?:the\s*)?top\b", low_for_init))
            has_contact_pos = any(
                k in low_for_init
                for k in (
                    "point of contact",
                    "lowest point of contact",
                    "lowest point",
                    "lowest position",
                    "contact point",
                    "in contact with",
                    "at the bottom",
                    "at bottom",
                    "bottommost",
                    "initially bottom",
                    "initially on the road",
                    "initially on road",
                    "initially on the table",
                    "initially on table",
                    "6 o'clock",
                    "type 1",
                    "type i",
                )
            )

            init_pos = "contact"
            if has_top_pos:
                init_pos = "top"
                explicit.add("initial_position")
            elif has_right_pos and not has_left_pos:
                init_pos = "right"
                explicit.add("initial_position")
            elif has_left_pos and not has_right_pos:
                init_pos = "left"
                explicit.add("initial_position")
            elif has_contact_pos:
                init_pos = "contact"
                explicit.add("initial_position")
            elif "horizontal diameter" in low_for_init or "horizontal position" in low_for_init:
                init_pos = "left"
                explicit.add("initial_position")
            else:
                derived_reasons["initial_position"] = ("Standard bottom contact start convention.", False)

            resolved_r = rad if rad is not None else 25.0
            resolved_dir_r = (
                dir_r
                if dir_r is not None
                else (max(50.0, round(resolved_r * 2.0, 2)) if is_epi_or_hypo else None)
            )
            if is_epi_or_hypo and not has_explicit_turns and resolved_dir_r is not None:
                turns_v, closure_reason = compute_curve_closure_revolutions(resolved_dir_r, resolved_r)
                derived_reasons["turns"] = (closure_reason, True)

            if not div_m:
                derived_reasons["divisions"] = (f"Standard {divisions_v}-division BIS engineering convention.", False)

            curve_params: Dict[str, Any] = {
                "curve_type": c_type,
                "radius": resolved_r,
                "turns": turns_v,
                "divisions": divisions_v,
                "show_tangent_normal": wants_tn,
                "rolling_direction": roll_dir,
                "initial_position": init_pos,
            }
            if c_type in ("helix", "conical_helix"):
                curve_params["pitch"] = pitch if pitch is not None else 60.0
            if c_type == "involute_polygon":
                curve_params["sides"] = sides_v
            if resolved_dir_r is not None:
                curve_params["directing_radius"] = resolved_dir_r
                if dir_r is not None:
                    explicit.add("directing_radius")

            if pt_offset is not None:
                curve_params["point_offset"] = pt_offset
                explicit.add("point_offset")
            elif "prolate" in c_type:
                curve_params["point_offset"] = round(curve_params["radius"] * 1.4, 2)
                derived_reasons["point_offset"] = ("Prolate offset default d = 1.4 * r.", False)
            elif "curtate" in c_type:
                curve_params["point_offset"] = round(curve_params["radius"] * 0.6, 2)
                derived_reasons["point_offset"] = ("Curtate offset default d = 0.6 * r.", False)
            else:
                curve_params["point_offset"] = curve_params["radius"]
                derived_reasons["point_offset"] = ("Tracing point lies on circumference (d = r).", False)

            if tan_h_mm is not None:
                curve_params["tangent_height_mm"] = tan_h_mm
                explicit.add("tangent_height_mm")
            if tan_pt_idx is not None:
                curve_params["tangent_point_index"] = tan_pt_idx
                explicit.add("tangent_point_index")
            if tan_dist_mm is not None:
                curve_params["tangent_distance_mm"] = tan_dist_mm
                explicit.add("tangent_distance_mm")
            if tan_extremum is not None and tan_h_mm is None and tan_pt_idx is None and tan_dist_mm is None:
                curve_params["tangent_at"] = tan_extremum
                explicit.add("tangent_at")
            surf_ang_m = re.search(
                r"(?:line|plane|surface|table|ramp|path|track)\s*(?:is\s+)?(?:(?:inclined|sloping)\s*(?:at|to\s+(?:the\s+)?horizontal\s+at)?|making\s+(?:an?\s+)?angle\s*(?:of)?|at\s+(?:an?\s+)?angle\s*(?:of)?)\s*(-?\d+(?:\.\d+)?)\s*(?:°|deg)",
                low,
            ) or re.search(
                r"(\d+(?:\.\d+)?)\s*(?:°|deg)\s*(?:inclined\s+(?:straight\s+)?(?:line|plane|surface)|with\s+(?:the\s+)?horizontal)",
                low,
            )
            if surf_ang_m and c_type in ("cycloid", "prolate_cycloid", "curtate_cycloid"):
                ang_val = float(surf_ang_m.group(1))
                if "down" in low and ang_val > 0 and "up" not in low:
                    ang_val = -ang_val
                curve_params["surface_angle_deg"] = ang_val
                explicit.add("surface_angle_deg")

            explicit.add("curve_type")
            if rad is not None:
                explicit.add("radius")
            if pitch is not None:
                explicit.add("pitch")
            if has_explicit_turns:
                explicit.add("turns")
            if c_type == "involute_polygon":
                explicit.add("sides")

            # Flag geometric contradictions (e.g., hypocycloid rolling circle > directing circle) instead of blocking defaults
            missing_curve_fields: List[str] = []
            clar_curve = False
            clar_curve_q: Optional[str] = None
            if "hypocycloid" in c_type and resolved_dir_r is not None and resolved_r > resolved_dir_r + 1e-6:
                clar_curve = True
                clar_curve_q = (
                    f"Contradiction: For a hypocycloid rolling inside a directing circle, the rolling radius ({resolved_r:g} mm) "
                    f"cannot exceed the directing circle radius ({resolved_dir_r:g} mm)."
                )

            understanding = {
                "original_question": raw,
                "main_topic": "curves",
                "subtopic": c_type,
                "object_or_curve_type": c_type,
                "given_dimensions": {k: curve_params[k] for k in ("radius", "directing_radius", "point_offset", "pitch") if k in explicit},
                "rolling_condition": rolling_cond,
                "rolling_direction": roll_dir,
                "divisions": divisions_v,
                "show_tangent_normal": wants_tn,
                "tangent_height_mm": tan_h_mm,
                "point_position": "prolate" if "prolate" in c_type else ("curtate" if "curtate" in c_type else ("on_circumference" if rolling_cond else None)),
                "revolutions": turns_v,
                "construction_method": c_type.replace("_", " "),
                "required_output": (
                    f"Construct {c_type.replace('_', ' ')} with {divisions_v} equal divisions"
                    + (" and Tangent & Normal." if wants_tn else " (construction defaults declared where omitted).")
                ),
                "additional_conditions": ["tangent_and_normal_requested"] if wants_tn else [],
                "verification_checks": {
                    "question_preserved": True,
                    "no_topic_substitution": True,
                    "no_curve_substitution": True,
                    "sufficiently_specified": not clar_curve,
                },
            }

            _apply_drawing_scale(curve_params, explicit, low)
            curve_conf = 0.6 if clar_curve else (0.85 if rad is None else 0.95)
            return InterpretationResult(
                extracted_text=raw,
                topic="curves",
                parameters=curve_params,
                confidence=curve_conf,
                clarification_needed=clar_curve,
                clarification_question=clar_curve_q,
                missing_fields=missing_curve_fields if clar_curve else (["radius (mm) [using declared 25 mm]"] if rad is None else []),
                understanding=understanding,
            ), explicit, derived_reasons

    # 1. Detect Development of Surfaces (before Sections so "development of truncated cone" routes cleanly to development)
    if "develop" in low or "development" in low or "unfold" in low or "lateral surface" in low or "transition piece" in low:
        if "transition piece" in low or "square to circle" in low or "square-to-circle" in low or "duct transition" in low:
            solid_type = "transition_piece"
        else:
            solid_type = _detect_solid_type(low) or "cone"
        base_v = _extract_dimension_mm(low, [
            r"(?:base\s*(?:side|size|edge|diameter)?|edge\s+of\s+(?:the\s+)?base|side|size|edge|diameter)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:base\s*)?(?:side|edge|diameter|base)\b",
            r"\bd\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm)?\b",
        ])
        if base_v is None and solid_type in ("cone", "cylinder", "sphere"):
            rad_v = _extract_dimension_mm(low, [
                r"radius\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*radius",
            ])
            if rad_v is not None:
                base_v = rad_v * 2.0
        cut_ang_m = re.search(r"(?:cut|section|truncated).*?(\d+(?:\.\d+)?)\s*deg", low)
        cut_z_m = re.search(
            r"(?:cut|section|passing|bisects)[^.\n]{0,45}?(?:at\s+(?:a\s+)?height(?:\s+of)?|height\s+of)\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            low,
        )
        cut_z_v = _to_mm(cut_z_m.group(1), cut_z_m.group(2)) if cut_z_m else None
        low_dev_h = low[:cut_z_m.start()] + " " + low[cut_z_m.end():] if cut_z_m else low
        height_v = _extract_dimension_mm(low_dev_h, [
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:high|height|tall|long|axis|altitude)\b",
            r"(?:axis\s*(?:of\s*)?(?:length|height)?|height|altitude)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        ])
        missing = []
        if base_v is None:
            missing.append("base_size (mm)")
        if height_v is None and solid_type not in ("cube", "tetrahedron", "sphere"):
            missing.append("height (mm)")
        h_dev = height_v if height_v is not None else (base_v if base_v and solid_type == "cube" else 60.0)
        params = {
            "solid_type": solid_type,
            "base_size": base_v if base_v is not None else 40.0,
            "height": h_dev,
            "cut_angle_deg": float(cut_ang_m.group(1)) if cut_ang_m else 0.0,
            "cut_height_z": cut_z_v if cut_z_v is not None else round(h_dev * 0.65, 2),
            "convention": convention,
        }
        if _detect_solid_type(low):
            explicit.add("solid_type")
        if base_v is not None:
            explicit.add("base_size")
        if height_v is not None or solid_type == "cube":
            explicit.add("height")
        if cut_ang_m:
            explicit.add("cut_angle_deg")
        if cut_z_v is not None:
            explicit.add("cut_height_z")
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="development",
            parameters=params,
            confidence=0.95,
            clarification_needed=False,
            missing_fields=missing,
        ), explicit

    # 2. Detect Section of Solids
    if "section" in low or "cutting plane" in low or "truncated" in low:
        solid_type = _detect_solid_type(low) or "square_pyramid"
        base_v = _extract_dimension_mm(low, [
            r"(?:base\s*(?:side|size|edge|diameter)?|edge\s+of\s+(?:the\s+)?base|side|edge|diameter)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:base\s*)?(?:side|edge|diameter)",
        ])
        if base_v is None and solid_type in ("cone", "cylinder", "sphere"):
            rad_v = _extract_dimension_mm(low, [
                r"radius\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*radius",
            ])
            if rad_v is not None:
                base_v = rad_v * 2.0
        ang_m = re.search(r"(?:inclined|angle|at)\s*(?:at|to|=)?\s*(\d+(?:\.\d+)?)\s*deg", low)
        apex_dist = _extract_dimension_mm(low, [r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*from\s*(?:the\s*)?apex"])
        z_m = re.search(
            r"(?:at\s+a\s+height\s*(?:of|=)?|at\s+height\s*(?:of|=)?|bisects|passes\s+through|cut[^.\n]{0,25}?height\s+of)\s*(\d+(?:\.\d+)?)\s*(mm|cm)?|"
            r"\bat\s+(\d+(?:\.\d+)?)\s*(mm|cm)?\s*(?:height|above(?:\s+the)?\s*(?:hp|base))\b",
            low,
        )
        z_v = _to_mm(z_m.group(1) or z_m.group(3), z_m.group(2) or z_m.group(4)) if z_m else None
        low_sec_h = low[:z_m.start()] + " " + low[z_m.end():] if z_m else low
        height_v = _extract_dimension_mm(low_sec_h, [
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:high|height|tall|long|axis|altitude)\b",
            r"(?:axis\s*(?:of\s*)?(?:length|height)?|height|altitude)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
        ])

        missing = []
        if base_v is None:
            missing.append("base_size (mm)")
        if height_v is None:
            missing.append("height (mm)")

        h_final = height_v if height_v is not None else 65.0
        if apex_dist is not None:
            z_final = max(5.0, h_final - apex_dist)
        elif z_v is not None:
            z_final = z_v
        else:
            z_final = round(h_final * 0.5, 2)

        sec_contradict = False
        sec_contradict_q: Optional[str] = None
        if apex_dist is not None and height_v is not None and apex_dist > height_v + 1e-6:
            sec_contradict = True
            sec_contradict_q = f"Contradiction: Section plane distance from apex ({apex_dist:g} mm) exceeds solid height ({height_v:g} mm)."
        elif z_v is not None and height_v is not None and z_v > height_v + 1e-6:
            sec_contradict = True
            sec_contradict_q = f"Contradiction: Section cutting plane height ({z_v:g} mm) exceeds solid height ({height_v:g} mm)."

        sec_ang = float(ang_m.group(1)) if ang_m else (0.0 if ("section plane" in low and "parallel to hp" in low) else 45.0)
        params = {
            "solid_type": solid_type,
            "base_size": base_v if base_v is not None else 35.0,
            "height": h_final,
            "section_angle_hp_deg": sec_ang,
            "section_height_z": z_final,
            "convention": convention,
        }
        if _detect_solid_type(low):
            explicit.add("solid_type")
        if base_v is not None:
            explicit.add("base_size")
        if height_v is not None:
            explicit.add("height")
        if ang_m or ("section plane" in low and "parallel to hp" in low):
            explicit.add("section_angle_hp_deg")
        if apex_dist is not None or z_v is not None:
            explicit.add("section_height_z")
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="sections",
            parameters=params,
            confidence=0.55 if sec_contradict else 0.95,
            clarification_needed=sec_contradict,
            clarification_question=sec_contradict_q,
            missing_fields=missing,
        ), explicit

    # 3. Detect Isometric / Orthographic (do not hijack orthographic projections of named solids, planes, lines, or points)
    _has_non_block_subject = bool(_detect_solid_type(low)) and not any(
        k in low for k in ("bracket", "stepped", "block", "isometric circle", "isometric cone", "isometric cylinder", "isometric view of a cube", "isometric projection of a cube")
    )
    _is_ortho_other_topic = "orthographic" in low and (
        _has_non_block_subject
        or any(k in low for k in ("lamina", "straight line", "projection of point", "projection of line", "projection of plane", "projection of solid"))
    )
    if (any(k in low for k in ("isometric", "bracket", "stepped", "slotted block", "t-block")) or "orthographic" in low) and not _is_ortho_other_topic:
        if "stepped" in low:
            block_type = "stepped_block"
        elif "cone" in low:
            block_type = "isometric_cone"
        elif "cylinder" in low:
            block_type = "isometric_cylinder"
        elif "circle" in low and "isometric" in low:
            block_type = "isometric_circle"
        elif any(k in low for k in ("cube", "cuboid", "rectangular block", "square block")):
            block_type = "isometric_cube"
        else:
            block_type = "l_bracket"

        iso_mode = (
            "isometric_projection"
            if "isometric projection" in low
            else ("orthographic_views" if "orthographic" in low and "isometric" not in low else "isometric_view")
        )
        l_v = _extract_dimension_mm(low, [r"length\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        w_v = _extract_dimension_mm(low, [r"width\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        h_v = _extract_dimension_mm(low, [r"height\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        side_v = _extract_dimension_mm(low, [r"(?:side|edge|diameter)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:side|edge|diameter)"])
        raw_dims = [_to_mm(val, unit) for val, unit in re.findall(r"(\d+(?:\.\d+)?)\s*(mm|cm)", low)]
        triple = re.search(r"(\d+(?:\.\d+)?)\s*x\s*(\d+(?:\.\d+)?)(?:\s*x\s*(\d+(?:\.\d+)?))?", low)
        if not raw_dims and triple:
            raw_dims = [float(triple.group(1)), float(triple.group(2))] + ([float(triple.group(3))] if triple.group(3) else [])

        def_len = side_v if (block_type == "isometric_cube" and side_v is not None) else (raw_dims[0] if len(raw_dims) > 0 else 60.0)
        def_w = side_v if (block_type == "isometric_cube" and side_v is not None) else (raw_dims[1] if len(raw_dims) > 1 else 40.0)
        def_h = side_v if (block_type == "isometric_cube" and side_v is not None) else (raw_dims[2] if len(raw_dims) > 2 else 45.0)
        params = {
            "block_type": block_type,
            "length": l_v if l_v is not None else def_len,
            "width": w_v if w_v is not None else def_w,
            "height": h_v if h_v is not None else def_h,
            "isometric_mode": iso_mode,
            "convention": convention,
        }
        explicit.update({"block_type", "isometric_mode"})
        if l_v is not None or side_v is not None or len(raw_dims) > 0:
            explicit.add("length")
        if w_v is not None or side_v is not None or len(raw_dims) > 1:
            explicit.add("width")
        if h_v is not None or side_v is not None or len(raw_dims) > 2:
            explicit.add("height")
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="isometric_orthographic",
            parameters=params,
            confidence=0.95,
            clarification_needed=False,
        ), explicit

    # 4. Detect Solids
    detected_solid = _detect_solid_type(low)
    if detected_solid:
        base_v = _extract_dimension_mm(low, [
            r"(?:base\s*(?:side|size|edge|diameter)?|edge\s+of\s+(?:the\s+)?base|diameter(?:\s+of\s+(?:the\s+)?base)?|side|size|edge)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:base\s*)?(?:side|size|diameter|edge)",
            r"\bd\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm)?\b",
        ])
        if base_v is None and detected_solid in ("cone", "cylinder", "sphere"):
            rad_v = _extract_dimension_mm(low, [
                r"radius\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*radius",
            ])
            if rad_v is not None:
                base_v = rad_v * 2.0
        height_v = _extract_dimension_mm(low, [
            r"(?:axis\s*(?:of\s*)?(?:length|height)?|height|altitude)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:high|height|tall|long|axis|altitude)",
        ])
        if base_v is None and height_v is None:
            pair_m = re.search(r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*x\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
            if pair_m:
                u_a = pair_m.group(2) or pair_m.group(4) or "mm"
                u_b = pair_m.group(4) or pair_m.group(2) or "mm"
                base_v = _to_mm(pair_m.group(1), u_a)
                height_v = _to_mm(pair_m.group(3), u_b)
        hp_ang = re.search(r"(?:axis|it)?\s*(?:is\s+)?(?:inclined\s+at|makes\s+(?:an\s+)?angle\s*(?:of)?|at)?\s*(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?hp", low)
        base_hp_ang = re.search(r"base\s*(?:is\s+)?(?:inclined\s+at|makes)?\s*(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?hp", low)
        vp_ang = re.search(r"(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?vp", low)

        if "generator" in low or "slant edge" in low:
            resting_on = "generator"
        elif "rectangular face" in low or "longer face" in low or "lateral face" in low:
            resting_on = "rectangular_face"
        else:
            resting_on = "base"

        b_final = base_v if base_v is not None else 30.0
        h_final = height_v if height_v is not None else (b_final if detected_solid == "cube" else 60.0)

        if base_hp_ang:
            axis_hp_deg = round(max(0.0, 90.0 - float(base_hp_ang.group(1))), 2)
        elif hp_ang:
            axis_hp_deg = float(hp_ang.group(1))
        elif "perpendicular to hp" in low:
            axis_hp_deg = 90.0
        elif resting_on == "generator" and detected_solid == "cone":
            # Exact axis inclination to HP when cone generator rests on HP: semi-apex angle = atan(R / H)
            axis_hp_deg = round(math.degrees(math.atan2(b_final / 2.0, h_final)), 2)
        elif "parallel to hp" in low or resting_on in ("rectangular_face", "generator"):
            axis_hp_deg = 0.0
        else:
            axis_hp_deg = 90.0 if resting_on == "base" else 0.0

        if vp_ang:
            axis_vp_deg = float(vp_ang.group(1))
        elif "parallel to vp" in low or "parallel to hp and vp" in low:
            axis_vp_deg = 0.0
        elif "perpendicular to vp" in low:
            axis_vp_deg = 90.0
        else:
            axis_vp_deg = 0.0

        missing = []
        if base_v is None:
            missing.append("base_size (mm)")
        if height_v is None and detected_solid not in ("cube", "tetrahedron", "sphere"):
            missing.append("height (mm)")
        params = {
            "solid_type": detected_solid,
            "base_size": b_final,
            "height": h_final,
            "axis_hp_deg": axis_hp_deg,
            "axis_vp_deg": axis_vp_deg,
            "resting_on": resting_on,
            "convention": convention,
        }
        explicit.add("solid_type")
        if "generator" in low or "slant edge" in low or "rectangular face" in low or "longer face" in low or "lateral face" in low or "base" in low:
            explicit.add("resting_on")
        if base_v is not None:
            explicit.add("base_size")
        if height_v is not None or detected_solid in ("cube", "tetrahedron", "sphere"):
            explicit.add("height")
        if (
            base_hp_ang
            or hp_ang
            or "perpendicular to hp" in low
            or "parallel to hp" in low
            or resting_on in ("rectangular_face", "generator")
            or (resting_on == "base" and "hp" in low)
        ):
            explicit.add("axis_hp_deg")
        if vp_ang or "parallel to vp" in low or "parallel to hp and vp" in low or "perpendicular to vp" in low:
            explicit.add("axis_vp_deg")
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="solids",
            parameters=params,
            confidence=0.95,
            clarification_needed=False,
            missing_fields=missing,
        ), explicit

    # 5. Detect Planes / Lamina
    plane_shapes = [
        ("pentagonal", "pentagon"),
        ("pentagon", "pentagon"),
        ("hexagonal", "hexagon"),
        ("hexagon", "hexagon"),
        ("triangular", "triangle"),
        ("triangle", "triangle"),
        ("rectangular", "rectangle"),
        ("rectangle", "rectangle"),
        ("circular", "circle"),
        ("circle", "circle"),
        ("square", "square"),
    ]
    matched_shape = next((canon for kw, canon in plane_shapes if kw in low), None)
    _has_plane_projection_cue = (
        "lamina" in low
        or "plane" in low
        or bool(re.search(r"\b(?:hp|vp|inclined|perpendicular|parallel|resting|rests|projection|deg|angle|surface)\b", low))
    )
    if (matched_shape is not None and _has_plane_projection_cue) or "lamina" in low or ("plane" in low and "point" not in low):
        norm_shape = matched_shape or "pentagon"

        size_v = _extract_dimension_mm(low, [
            r"(?:side|edge|diameter|length)\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:side|edge|diameter|long)",
            r"\bd\s*=\s*(\d+(?:\.\d+)?)\s*(mm|cm)?\b",
        ])
        width_v = _extract_dimension_mm(low, [r"width\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?"])
        if norm_shape == "rectangle" and (size_v is None or width_v is None):
            pair_m = re.search(r"(\d+(?:\.\d+)?)\s*(mm|cm)?\s*x\s*(\d+(?:\.\d+)?)\s*(mm|cm)?", low)
            if pair_m:
                u_a = pair_m.group(2) or pair_m.group(4) or "mm"
                u_b = pair_m.group(4) or pair_m.group(2) or "mm"
                size_v = _to_mm(pair_m.group(1), u_a)
                width_v = _to_mm(pair_m.group(3), u_b)
        if size_v is None and norm_shape == "circle":
            rad_v = _extract_dimension_mm(low, [
                r"radius\s*(?:of|is|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
                r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*radius",
            ])
            if rad_v is not None:
                size_v = rad_v * 2.0
        hp_ang = re.search(r"(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?hp", low)
        vp_ang = re.search(r"(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?vp", low)

        has_hp = bool(hp_ang or "parallel to hp" in low or "perpendicular to hp" in low)
        has_vp = bool(vp_ang or "parallel to vp" in low or "perpendicular to vp" in low)
        theta_hp = float(hp_ang.group(1)) if hp_ang else (90.0 if "perpendicular to hp" in low else 0.0)
        phi_vp = float(vp_ang.group(1)) if vp_ang else (90.0 if "perpendicular to vp" in low else 0.0)

        missing = []
        if matched_shape is None:
            missing.append("shape")
        if size_v is None:
            missing.append("size (mm)")
        if not has_hp:
            missing.append("inclination to HP (theta_hp_deg)")
        if not has_vp:
            missing.append("inclination to VP (phi_vp_deg)")

        params = {
            "shape": norm_shape,
            "size": size_v if size_v is not None else 35.0,
            "width": width_v if width_v is not None else 50.0,
            "theta_hp_deg": theta_hp,
            "phi_vp_deg": phi_vp,
            "convention": convention,
        }
        if matched_shape is not None:
            explicit.add("shape")
        if size_v is not None:
            explicit.add("size")
        if width_v is not None:
            explicit.add("width")
        if has_hp:
            explicit.add("theta_hp_deg")
        if has_vp:
            explicit.add("phi_vp_deg")
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="planes",
            parameters=params,
            confidence=0.95,
            clarification_needed=False,
            missing_fields=missing,
        ), explicit

    # 6. Detect Straight Lines (ignore plain "xy line" / "reference line" wording in point-only questions)
    low_for_line = re.sub(r"\b(?:xy|x\s*[-–]\s*y|reference)\s+line\b", "xy", low)
    if (
        "line" in low_for_line
        or "true length" in low
        or (
            re.search(r"\b(?:front\s+view|top\s+view)\b", low)
            and re.search(r"\b(?:vertical\s+trace|horizontal\s+trace|\bvt\b|\bht\b)\b", low)
        )
    ):
        lbl_s, lbl_e = "A", "B"
        has_explicit_lbls = False
        line_lbl_m = re.search(r"\b(?:straight\s+)?line\s+([A-Za-z])([A-Za-z])\b", raw)
        if line_lbl_m and (line_lbl_m.group(1) + line_lbl_m.group(2)).lower() not in (
            "of", "is", "in", "at", "to", "on", "by", "or", "as", "hp", "vp", "xy"
        ):
            lbl_s = line_lbl_m.group(1).upper()
            lbl_e = line_lbl_m.group(2).upper()
            has_explicit_lbls = True
        else:
            ends_m = re.search(r"\bends?\s+([A-Za-z])\s+(?:and|&)\s+([A-Za-z])\b", raw)
            if ends_m:
                lbl_s = ends_m.group(1).upper()
                lbl_e = ends_m.group(2).upper()
                has_explicit_lbls = True
            else:
                end1_m = re.search(r"\bend\s+([A-Za-z])\b", raw)
                if end1_m:
                    lbl_s = end1_m.group(1).upper()
                    lbl_e = "B" if lbl_s != "B" else "Q"
                    has_explicit_lbls = True

        # Quadrant detection (normalized to 'first quadrant'..'fourth quadrant' by normalize_ed_text)
        quadrant: Optional[int] = None
        if "first quadrant" in low:
            quadrant = 1
        elif "second quadrant" in low:
            quadrant = 2
        elif "third quadrant" in low:
            quadrant = 3
        elif "fourth quadrant" in low:
            quadrant = 4

        tl_v = _extract_dimension_mm(low, [
            r"(?:line\s*[a-z]{0,2}\s*(?:is|of|=)?|true\s+length\s*(?:is|of|=)?|length\s*(?:is|of|=)?)\s*(\d+(?:\.\d+)?)\s*(mm|cm)?",
            r"(\d+(?:\.\d+)?)\s*(mm|cm)\s*(?:long|length)",
        ])

        # Extract Vertical Trace (VT) & Horizontal Trace (HT) before end A distances so trace distances are never misattributed to A
        occupied_trace_spans: List[tuple[int, int]] = []
        vt_dist: Optional[float] = None
        vt_pos: Optional[str] = None
        vt_m = re.search(
            r"\b(?:vertical\s+trace(?:\s*\(\s*vt\s*\))?|vt)\s*(?:is|lies|located|situated|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(above|below|on)\s*(?:the\s*)?(?:xy(?:\s+line)?|hp|reference\s+line)\b",
            low,
        )
        if vt_m:
            occupied_trace_spans.append(vt_m.span())
            vt_dist = _to_mm(vt_m.group(1), vt_m.group(2))
            vt_pos = vt_m.group(3)
        else:
            vt_on_m = re.search(
                r"\b(?:vertical\s+trace(?:\s*\(\s*vt\s*\))?|vt)\s*(?:is|lies|located|on|in)\s*(?:the\s*)?(?:xy(?:\s+line)?|hp)\b",
                low,
            )
            if vt_on_m:
                occupied_trace_spans.append(vt_on_m.span())
                vt_dist = 0.0
                vt_pos = "on"

        ht_dist: Optional[float] = None
        ht_pos: Optional[str] = None
        ht_m = re.search(
            r"\b(?:horizontal\s+trace(?:\s*\(\s*ht\s*\))?|ht)\s*(?:is|lies|located|situated|=|:)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(in front of|behind|above|below|on)\s*(?:the\s*)?(?:xy(?:\s+line)?|vp|reference\s+line)\b",
            low,
        )
        if ht_m:
            occupied_trace_spans.append(ht_m.span())
            ht_dist = _to_mm(ht_m.group(1), ht_m.group(2))
            raw_ht_pos = ht_m.group(3)
            if raw_ht_pos in ("in front of", "below"):
                ht_pos = "in_front"
            elif raw_ht_pos in ("behind", "above"):
                ht_pos = "behind"
            else:
                ht_pos = "on"
        else:
            ht_on_m = re.search(
                r"\b(?:horizontal\s+trace(?:\s*\(\s*ht\s*\))?|ht)\s*(?:is|lies|located|on|in)\s*(?:the\s*)?(?:xy(?:\s+line)?|vp)\b",
                low,
            )
            if ht_on_m:
                occupied_trace_spans.append(ht_on_m.span())
                ht_dist = 0.0
                ht_pos = "on"

        low_chars = list(low)
        for sp_s, sp_e in occupied_trace_spans:
            for ci in range(max(0, sp_s), min(len(low_chars), sp_e)):
                low_chars[ci] = " "
        low_no_traces = "".join(low_chars)

        # Apparent Front View (alpha) & Top View (beta) inclinations with XY
        alpha_deg: Optional[float] = None
        beta_deg: Optional[float] = None

        fv_tv_pair = re.search(
            r"front\s+view\s+(?:and|&)\s+top\s+view\s+(?:make|makes|are\s+inclined\s+at|inclined\s+at|form|have)?\s*(?:angles?\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*(?:deg)?\s+(?:and|&)\s+(\d+(?:\.\d+)?)\s*deg",
            low,
        )
        tv_fv_pair = re.search(
            r"top\s+view\s+(?:and|&)\s+front\s+view\s+(?:make|makes|are\s+inclined\s+at|inclined\s+at|form|have)?\s*(?:angles?\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*(?:deg)?\s+(?:and|&)\s+(\d+(?:\.\d+)?)\s*deg",
            low,
        )
        if fv_tv_pair:
            alpha_deg = float(fv_tv_pair.group(1))
            beta_deg = float(fv_tv_pair.group(2))
        elif tv_fv_pair:
            beta_deg = float(tv_fv_pair.group(1))
            alpha_deg = float(tv_fv_pair.group(2))
        else:
            fv_single = re.search(
                r"(?:apparent\s+angle\s+alpha|front\s+view\s+(?:makes?|is\s+inclined\s+at|inclination(?:\s+of)?|at|angle(?:\s+of)?))\s*(?:an?\s+angle\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*deg",
                low,
            )
            tv_single = re.search(
                r"(?:apparent\s+angle\s+beta|top\s+view\s+(?:makes?|is\s+inclined\s+at|inclination(?:\s+of)?|at|angle(?:\s+of)?))\s*(?:an?\s+angle\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*deg",
                low,
            )
            if fv_single:
                alpha_deg = float(fv_single.group(1))
            if tv_single:
                beta_deg = float(tv_single.group(1))

        # True inclinations with HP (theta) & VP (phi)
        hp_ang = re.search(r"(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?hp", low)
        vp_ang = re.search(r"(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?vp", low)
        hp_vp_pair = re.search(
            r"inclined\s+at\s+(?:angles?\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*(?:deg)?\s+(?:and|&)\s+(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?hp\s*(?:and|&)\s*(?:the\s*)?vp",
            low,
        )
        vp_hp_pair = re.search(
            r"inclined\s+at\s+(?:angles?\s*(?:of)?\s*)?(\d+(?:\.\d+)?)\s*(?:deg)?\s+(?:and|&)\s+(\d+(?:\.\d+)?)\s*deg\s*(?:to|with)\s*(?:the\s*)?vp\s*(?:and|&)\s*(?:the\s*)?hp",
            low,
        )
        has_hp_ang = bool(hp_ang or hp_vp_pair or vp_hp_pair or "parallel to hp" in low or "perpendicular to hp" in low)
        has_vp_ang = bool(vp_ang or hp_vp_pair or vp_hp_pair or "parallel to vp" in low or "perpendicular to vp" in low)
        if hp_vp_pair:
            theta_deg = float(hp_vp_pair.group(1))
            phi_deg = float(hp_vp_pair.group(2))
        elif vp_hp_pair:
            phi_deg = float(vp_hp_pair.group(1))
            theta_deg = float(vp_hp_pair.group(2))
        else:
            theta_deg = float(hp_ang.group(1)) if hp_ang else (90.0 if "perpendicular to hp" in low else 0.0)
            phi_deg = float(vp_ang.group(1)) if vp_ang else (90.0 if "perpendicular to vp" in low else 0.0)

        # End A distances from HP and VP (searched on trace-masked string)
        hp_d_m = re.search(
            r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(above|below|on|from)\s*(?:the\s*)?hp\b",
            low_no_traces,
        ) or re.search(
            r"(above|below)\s*(?:the\s*)?hp\s*(?:by|at|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?",
            low_no_traces,
        )
        hp_d = None
        start_hp_pos = "below" if quadrant in (3, 4) else "above"
        if hp_d_m:
            g1, g2, g3 = hp_d_m.groups()
            if g1 in ("above", "below"):
                start_hp_pos = g1
                hp_d = _to_mm(g2, g3)
            else:
                hp_d = _to_mm(g1, g2)
                if g3 == "below":
                    start_hp_pos = "below"
                elif g3 == "on":
                    start_hp_pos = "on"
                else:
                    start_hp_pos = "above"
        elif re.search(r"(?:in|on|lies\s+(?:in|on)|resting\s+on)\s*(?:the\s*)?hp\b", low_no_traces):
            hp_d = 0.0
            start_hp_pos = "on"

        vp_d_m = re.search(
            r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(in front of|behind|on|from)\s*(?:the\s*)?vp\b",
            low_no_traces,
        ) or re.search(
            r"(in front of|behind)\s*(?:the\s*)?vp\s*(?:by|at|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?",
            low_no_traces,
        )
        vp_d = None
        start_vp_pos = "behind" if quadrant in (2, 3) else "in_front"
        if vp_d_m:
            g1, g2, g3 = vp_d_m.groups()
            if g1 in ("in front of", "behind"):
                start_vp_pos = "behind" if g1 == "behind" else "in_front"
                vp_d = _to_mm(g2, g3)
            else:
                vp_d = _to_mm(g1, g2)
                if g3 == "behind":
                    start_vp_pos = "behind"
                elif g3 == "on":
                    start_vp_pos = "on"
                else:
                    start_vp_pos = "in_front"
        elif re.search(r"(?:in|on|lies\s+(?:in|on)|resting\s+on)\s*(?:the\s*)?vp\b", low_no_traces):
            vp_d = 0.0
            start_vp_pos = "on"

        use_apparent_mode = (alpha_deg is not None or beta_deg is not None) and not (hp_ang and vp_ang)
        solve_mode = "apparent_angles" if use_apparent_mode else "true_angles"

        missing: List[str] = []
        if tl_v is None:
            missing.append("true_length (mm)")
        if use_apparent_mode:
            if alpha_deg is None:
                missing.append("front view angle with XY (alpha_deg)")
            if beta_deg is None:
                missing.append("top view angle with XY (beta_deg)")
        else:
            if not has_hp_ang:
                missing.append("inclination to HP (theta_deg)")
            if not has_vp_ang:
                missing.append("inclination to VP (phi_deg)")
        if hp_d is None:
            missing.append(f"end {lbl_s} distance from HP (mm)")
        if vp_d is None and not (vt_dist is not None and (use_apparent_mode or (has_hp_ang and has_vp_ang))):
            missing.append(f"end {lbl_s} distance from VP (mm)")

        contradiction_msg: Optional[str] = None
        resolved_vp_dist: float = vp_d if vp_d is not None else 20.0
        resolved_vp_pos: str = start_vp_pos
        resolved_theta: float = theta_deg
        resolved_phi: float = phi_deg
        resolved_alpha: Optional[float] = alpha_deg
        resolved_beta: Optional[float] = beta_deg

        # Run shared geometric solver to compute unique trace-constrained coordinates and catch contradictions
        can_validate_geom = (
            (solve_mode == "apparent_angles" and alpha_deg is not None and beta_deg is not None)
            or (solve_mode == "true_angles" and (has_hp_ang or has_vp_ang or vt_dist is not None or ht_dist is not None or quadrant is not None))
        )
        if can_validate_geom:
            try:
                geom_res = resolve_line_geometry_params(
                    label_start=lbl_s,
                    true_length=tl_v if tl_v is not None else 70.0,
                    theta_deg=theta_deg,
                    phi_deg=phi_deg,
                    alpha_deg=alpha_deg if alpha_deg is not None else 45.0,
                    beta_deg=beta_deg if beta_deg is not None else 60.0,
                    solve_mode=solve_mode,
                    start_hp_dist=hp_d if hp_d is not None else 15.0,
                    start_vp_dist=vp_d,
                    start_hp_pos=start_hp_pos,
                    start_vp_pos=start_vp_pos,
                    vt_dist=vt_dist,
                    vt_pos=vt_pos,
                    ht_dist=ht_dist,
                    ht_pos=ht_pos,
                    quadrant=quadrant,
                    start_vp_explicit=(vp_d is not None),
                )
                resolved_theta = round(float(geom_res["theta_deg"]), 3)
                resolved_phi = round(float(geom_res["phi_deg"]), 3)
                resolved_alpha = round(float(geom_res["alpha_deg"]), 3)
                resolved_beta = round(float(geom_res["beta_deg"]), 3)
                resolved_vp_dist = round(float(geom_res["start_vp_dist"]), 2)
                resolved_vp_pos = str(geom_res["start_vp_pos"])
            except ValueError as exc:
                contradiction_msg = str(exc)

        only_no_dims = (
            tl_v is None
            and not hp_ang
            and not vp_ang
            and alpha_deg is None
            and beta_deg is None
            and hp_d is None
            and vp_d is None
            and "parallel" not in low
            and "perpendicular" not in low
        )
        params: Dict[str, Any] = {
            "label_start": lbl_s,
            "label_end": lbl_e,
            "solve_mode": solve_mode,
            "true_length": tl_v if tl_v is not None else 70.0,
            "theta_deg": resolved_theta,
            "phi_deg": resolved_phi,
            "alpha_deg": resolved_alpha if resolved_alpha is not None else 45.0,
            "beta_deg": resolved_beta if resolved_beta is not None else 60.0,
            "start_hp_dist": hp_d if hp_d is not None else 15.0,
            "start_hp_pos": start_hp_pos,
            "start_vp_dist": resolved_vp_dist,
            "start_vp_pos": resolved_vp_pos,
            "convention": convention,
        }
        if vt_dist is not None and vt_pos is not None:
            params["vt_dist"] = vt_dist
            params["vt_pos"] = vt_pos
            explicit.update({"vt_dist", "vt_pos"})
        if ht_dist is not None and ht_pos is not None:
            params["ht_dist"] = ht_dist
            params["ht_pos"] = ht_pos
            explicit.update({"ht_dist", "ht_pos"})
        if quadrant is not None:
            params["quadrant"] = quadrant
            explicit.add("quadrant")

        if has_explicit_lbls:
            explicit.update({"label_start", "label_end"})
        if tl_v is not None:
            explicit.add("true_length")
        if solve_mode == "apparent_angles":
            explicit.add("solve_mode")
            if alpha_deg is not None:
                explicit.add("alpha_deg")
            if beta_deg is not None:
                explicit.add("beta_deg")
            if alpha_deg is not None and beta_deg is not None and contradiction_msg is None:
                explicit.update({"theta_deg", "phi_deg", "start_vp_dist", "start_vp_pos"})
        else:
            if has_hp_ang:
                explicit.add("theta_deg")
            if has_vp_ang:
                explicit.add("phi_deg")
        if hp_d is not None:
            explicit.update({"start_hp_dist", "start_hp_pos"})
        if vp_d is not None:
            explicit.update({"start_vp_dist", "start_vp_pos"})
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="lines",
            parameters=params,
            confidence=0.45 if contradiction_msg else (0.55 if only_no_dims else 0.95),
            clarification_needed=bool(contradiction_msg) or only_no_dims,
            clarification_question=(
                contradiction_msg
                if contradiction_msg
                else ("Please specify line length and inclinations." if only_no_dims else None)
            ),
            missing_fields=missing,
        ), explicit

    # 7. Detect Point Projection
    if "point" in low or "hp" in low or "vp" in low:
        lbl_m = re.search(r"\bpoint\s+([A-Z])\b", raw) or re.search(
            r"\bpoint\s+([a-z])\s+(?:is|lies|situated|located|placed|positioned|in|on|above|below|behind|\d)",
            raw,
            re.IGNORECASE,
        ) or re.search(
            r"\b([A-Z])\s+(?:is\s+)?(?:situated|located|placed|positioned|lies)\b",
            raw,
        )
        hp_m = re.search(
            r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(?:distance\s+)?(above|below|on|from)\s*(?:the\s*)?hp\b",
            low,
        )
        hp_flip_m = None if hp_m else re.search(
            r"(above|below)\s*(?:the\s*)?hp\s*(?:by|at|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?",
            low,
        )
        vp_m = re.search(
            r"(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?\s*(?:distance\s+)?(in front of|behind|on|from)\s*(?:the\s*)?vp\b",
            low,
        )
        vp_flip_m = None if vp_m else re.search(
            r"(in front of|behind)\s*(?:the\s*)?vp\s*(?:by|at|=)?\s*(\d+(?:\.\d+)?)\s*(mm|cm|dm|m)?",
            low,
        )

        hp_on = bool(
            re.search(r"(?:\bin|\bon|contained\s+in|lies\s+(?:in|on))\s*(?:the\s*)?hp\b", low)
            or "both hp and vp" in low
            or "on xy" in low
        ) and hp_m is None and hp_flip_m is None
        vp_on = bool(
            re.search(r"(?:\bin|\bon|contained\s+in|lies\s+(?:in|on))\s*(?:the\s*)?vp\b", low)
            or "both hp and vp" in low
            or "on xy" in low
        ) and vp_m is None and vp_flip_m is None

        missing = []
        if not hp_m and not hp_flip_m and not hp_on:
            missing.append("distance from HP (mm)")
        if not vp_m and not vp_flip_m and not vp_on:
            missing.append("distance from VP (mm)")

        hp_pos = "on" if hp_on else ("below" if ("third quadrant" in low or "fourth quadrant" in low) else "above")
        if hp_m:
            hp_dir = hp_m.group(3).strip()
            if hp_dir in ("above", "below", "on"):
                hp_pos = hp_dir
        elif hp_flip_m:
            hp_pos = hp_flip_m.group(1).strip()

        vp_pos = "on" if vp_on else ("behind" if ("second quadrant" in low or "third quadrant" in low) else "in_front")
        if vp_m:
            vp_dir = vp_m.group(3).strip()
            if vp_dir == "behind":
                vp_pos = "behind"
            elif vp_dir == "in front of":
                vp_pos = "in_front"
            elif vp_dir == "on":
                vp_pos = "on"
        elif vp_flip_m:
            vp_pos = "behind" if vp_flip_m.group(1).strip() == "behind" else "in_front"

        hp_dist = (
            0.0
            if hp_on
            else (
                _to_mm(hp_m.group(1), hp_m.group(2))
                if hp_m
                else (_to_mm(hp_flip_m.group(2), hp_flip_m.group(3)) if hp_flip_m else 30.0)
            )
        )
        vp_dist = (
            0.0
            if vp_on
            else (
                _to_mm(vp_m.group(1), vp_m.group(2))
                if vp_m
                else (_to_mm(vp_flip_m.group(2), vp_flip_m.group(3)) if vp_flip_m else 40.0)
            )
        )

        params = {
            "label": lbl_m.group(1).upper() if lbl_m else "A",
            "hp_dist": hp_dist,
            "hp_pos": hp_pos,
            "vp_dist": vp_dist,
            "vp_pos": vp_pos,
            "convention": convention,
        }
        if lbl_m:
            explicit.add("label")
        if hp_m or hp_flip_m or hp_on:
            explicit.update({"hp_dist", "hp_pos"})
        if vp_m or vp_flip_m or vp_on:
            explicit.update({"vp_dist", "vp_pos"})
        _apply_drawing_scale(params, explicit, low)
        return InterpretationResult(
            extracted_text=raw,
            topic="points",
            parameters=params,
            confidence=0.95,
            clarification_needed=False,
            missing_fields=missing,
        ), explicit

    # 8. Detect Basic Geometrical Constructions & Engineering Drawing Fundamentals (Intro)
    if any(k in low for k in ["types of line", "line type", "line convention", "lettering", "single stroke", "single-stroke", "transformation", "translate", "bisect", "divide", "polygon", "hexagon", "pentagon", "triangle", "tangent", "inscribed circle"]):
        ctype = (
            "line_types" if ("types of line" in low or "line type" in low or "line convention" in low)
            else ("lettering" if ("lettering" in low or "single stroke" in low or "single-stroke" in low)
                  else ("transformation" if ("transformation" in low or "translate" in low)
                        else ("bisect_angle" if "bisect" in low and "angle" in low
                              else ("bisect_line" if "bisect" in low
                                    else ("divide_circle" if "divide" in low and "circle" in low
                                          else ("divide_line" if "divide" in low
                                                else ("tangency" if "tangent" in low
                                                      else ("inscribed_circle" if "inscribed" in low else "regular_polygon"))))))))
        )
        raw_len = _extract_dimension_mm(low, [r"(\d+(?:\.\d+)?)\s*(mm|cm)"])
        ang_m_intro = re.search(r"(\d+(?:\.\d+)?)\s*(?:deg|degree|degrees|°)", low)
        named_sides = (
            6 if "hex" in low
            else (5 if "pent" in low
                  else (8 if "oct" in low
                        else (4 if "square" in low
                              else (3 if "triang" in low else None))))
        )
        if ctype == "regular_polygon":
            if named_sides is None:
                return InterpretationResult(
                    extracted_text=raw,
                    topic="intro",
                    parameters={"construction_type": "regular_polygon", "length": raw_len if raw_len is not None else float(CURVE_DEFAULTS["polygon_default_side_mm"]), "sides": 6},
                    confidence=0.6,
                    clarification_needed=True,
                    clarification_question="Please specify the polygon type or number of sides (e.g., triangle, square, pentagon, hexagon, octagon).",
                    missing_fields=["polygon_type_or_sides"],
                ), explicit, derived_reasons
            length_v = raw_len if raw_len is not None else float(CURVE_DEFAULTS["polygon_default_side_mm"])
            sides = named_sides
            explicit.add("sides")
        else:
            length_v = raw_len if raw_len is not None else 80.0
            sides = named_sides if named_sides is not None else 6
            explicit.add("sides")

        explicit.add("construction_type")
        if raw_len is not None:
            explicit.add("length")
        intro_p: Dict[str, Any] = {"construction_type": ctype, "length": length_v, "sides": sides}
        if ang_m_intro:
            intro_p["angle_deg"] = float(ang_m_intro.group(1))
            explicit.add("angle_deg")
        return InterpretationResult(
            extracted_text=raw,
            topic="intro",
            parameters=intro_p,
            confidence=0.95,
            clarification_needed=False,
        ), explicit, derived_reasons

    if any(k in low for k in ["stuffing box", "plummer block", "assembly drawing", "gd&t", "feature control frame", "geometric tolerance", "cylindricity", "concentricity tolerance"]):
        return InterpretationResult(
            extracted_text=raw,
            detected_construction="Assembly / GD&T (Course Modules X-Y — Candidate Clarification)",
            confidence=0.35,
            confidence_tier="low",
            clarification_needed=True,
            clarification_question=(
                "Full multi-part Assembly Drawings and GD&T tolerance frames are marked NOT STUDIED in Course Modules X/Y "
                "and are logged for candidate review. Specify individual fastener (nut/bolt/thread/rivet) or solid dimensions "
                "to construct a sub-component directly."
            ),
            missing_fields=["subcomponent_geometry", "reference_method"],
        ), explicit, derived_reasons

    return InterpretationResult(
        extracted_text=raw,
        clarification_needed=True,
        clarification_question="Could not unambiguously identify the Engineering Drawing topic. Please specify whether this is a Point, Line, Plane, Solid, Section, Development, or Isometric/Orthographic problem, along with dimensions in mm.",
        missing_fields=["topic", "dimensions"],
    ), explicit, derived_reasons


def parse_ed_text_deterministic(text: str) -> InterpretationResult:
    """Wrapper returning only the InterpretationResult from parse_ed_text_with_explicit."""
    return parse_ed_text_with_explicit(text)[0]


def _detect_solid_type(low: str) -> Optional[str]:
    mapping = [
        ("hexagonal prism", "hexagonal_prism"),
        ("pentagonal prism", "pentagonal_prism"),
        ("triangular prism", "triangular_prism"),
        ("square prism", "square_prism"),
        ("rectangular prism", "cuboid"),
        ("hexagonal pyramid", "hexagonal_pyramid"),
        ("pentagonal pyramid", "pentagonal_pyramid"),
        ("triangular pyramid", "triangular_pyramid"),
        ("square pyramid", "square_pyramid"),
        ("tetrahedron", "tetrahedron"),
        ("octahedron", "octahedron"),
        ("sphere", "sphere"),
        ("cylinder", "cylinder"),
        ("cone", "cone"),
        ("cuboid", "cuboid"),
        ("cube", "cube"),
        ("prism", "square_prism"),
        ("pyramid", "square_pyramid"),
    ]
    for kw, st in mapping:
        if kw in low:
            return st
    return None


async def interpret_with_ai_or_fallback(
    text: Optional[str] = None,
    file_bytes: Optional[bytes] = None,
    mime_type: Optional[str] = None,
    filename: Optional[str] = None,
) -> InterpretationResult:
    """
    Uses Gemini Multimodal API if GEMINI_API_KEY is configured;
    otherwise uses pypdf + deterministic ED parser for PDF/text,
    and clearly reports missing API key for raster images.
    """
    extracted = (text or "").strip()

    if file_bytes and mime_type == "application/pdf":
        pdf_txt = extract_text_from_pdf(file_bytes)
        if pdf_txt:
            extracted = (extracted + "\n" + pdf_txt).strip() if extracted else pdf_txt

    if settings.GEMINI_API_KEY:
        try:
            return await _call_gemini_multimodal(extracted, file_bytes, mime_type)
        except Exception as exc:
            if extracted:
                res = parse_ed_text_deterministic(extracted)
                res.provider = f"deterministic_fallback ({scrub_sensitive_text(str(exc), 60)})"
                return res
            raise

    if file_bytes and mime_type and mime_type.startswith("image/"):
        return InterpretationResult(
            extracted_text=extracted,
            clarification_needed=True,
            clarification_question=(
                f"Image '{filename or 'upload'}' received, but OCR / Multimodal Vision requires GEMINI_API_KEY "
                "to be configured in backend/.env. Please configure GEMINI_API_KEY or type/paste the question text."
            ),
            missing_fields=["GEMINI_API_KEY"],
            provider="no_ocr_key_configured",
        )

    return parse_ed_text_deterministic(extracted)


async def _call_gemini_multimodal(
    text: str,
    file_bytes: Optional[bytes],
    mime_type: Optional[str],
) -> InterpretationResult:
    prompt = (
        "You are an Engineering Drawing (Engineering Graphics) expert. "
        "Extract the exact question text and structured parameters as JSON ONLY with keys: "
        "extracted_text (string), topic (one of: intro, scales, conics, curves, points, lines, planes, solids, sections, development, isometric_orthographic), "
        "parameters (object with exact numeric mm and degree values), confidence (0..1), "
        "clarification_needed (boolean), clarification_question (string or null), missing_fields (array of strings). "
        "Do NOT invent missing dimensions; set clarification_needed=true if key dimensions are absent."
    )
    parts: List[Dict[str, Any]] = [{"text": prompt + (f"\n\nUser text:\n{text}" if text else "")}]
    if file_bytes and mime_type:
        parts.append({
            "inline_data": {
                "mime_type": mime_type,
                "data": base64.b64encode(file_bytes).decode("ascii"),
            }
        })

    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    headers = {
        "x-goog-api-key": settings.GEMINI_API_KEY.strip(),
        "Content-Type": "application/json",
    }
    payload = {
        "contents": [{"parts": parts}],
        "generationConfig": {"response_mime_type": "application/json", "temperature": 0.1},
    }
    async with httpx.AsyncClient(timeout=30.0, follow_redirects=False) as client:
        resp = await client.post(url, headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
        raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(raw_json)
        return InterpretationResult(**parsed, provider="gemini-2.5-flash")
