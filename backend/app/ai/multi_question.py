"""
Multi-Question Detection, PDF Batch Extraction, Vision OCR & Unified Batch Analysis.
Supports:
- Multiple pasted Engineering Drawing questions (`Question 1: ...`, `Q1. ...`, `1) ...`, blank-line problems)
- Multi-page PDFs (both selectable text PDFs and scanned-image PDFs via Vision OCR without assuming 1 page = 1 question)
- Single or multiple uploaded images (detecting multiple questions inside a single image and across images)
- Preserves original question numbering/sequence and keeps every question's data isolated.
"""

from __future__ import annotations

import asyncio
import base64
import io
import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

_MQ_LOGGER = logging.getLogger("ai.multi_question")

import httpx
from fastapi import HTTPException
from PIL import Image
from pydantic import BaseModel, Field
from pypdf import PdfReader

from ..config import settings
from ..geometry import GeometrySolution, dispatch_geometry_solver
from ..geometry.multi_case import compose_multi_case_solutions, extract_sub_parts
from ..nvidia.intelligence import NVIDIA_ENGINEERING_INTELLIGENCE, _extract_json_block
from ..nvidia.nim_client import NvidiaNimError, nim_client
from ..security import SECURITY_MONITOR, sanitize_filename, scrub_sensitive_text
from .parser import InterpretationResult, parse_ed_text_deterministic


class BatchedQuestionItem(BaseModel):
    index: int
    question_number: str
    question_text: str
    source_kind: str = "text"
    source_filename: Optional[str] = None
    interpretation: InterpretationResult
    solution: Optional[GeometrySolution] = None


class BatchInterpretationResponse(BaseModel):
    total_questions: int
    source_kind: str
    extracted_full_text: str
    warnings: List[str] = Field(default_factory=list)
    items: List[BatchedQuestionItem] = Field(default_factory=list)


_EXPLICIT_Q_HEADER_RE = re.compile(
    r"(?:^|\n)\s*(?:(?P<prefix>Question|Ques\.?|Q\.?|Problem|Prob\.?|Exercise)\s*(?P<qnum>\d{1,3})\s*[:.)\-]?|(?P<numonly>\d{1,3})\s*[.)](?=\s+(?:Draw|Construct|Project|Develop|An?\s+|The\s+|Two\s+|Three\s+|Find|Show|Locate|Obtain|A\s+)))",
    re.IGNORECASE,
)

_NUMBERED_LINE_RE = re.compile(
    r"^\s*(?:(?:Question|Ques\.?|Q\.?|Problem|Prob\.?|Exercise)\s*(?P<qnum1>\d{1,3})\s*[:.)\-]?\s*|(?P<qnum2>\d{1,3})\s*[.)]\s+)(?P<body>.+)$",
    re.IGNORECASE,
)

_PAGE_FOOTER_RE = re.compile(
    r"^\s*(?:page\s+\d+(?:\s*(?:of|/)\s*\d+)?|\-\s*\d+\s*\-|\d{1,3})\s*$",
    re.IGNORECASE,
)

_SUBPART_OR_STEP_RE = re.compile(
    r"^\s*(?:\([ivxa-e]+\)|[ivx]+\)|step\s+\d+|stage\s+\d+)\b",
    re.IGNORECASE,
)

_ED_PROBLEM_START_RE = re.compile(
    r"^\s*(?:Draw|Construct|Project|Develop|Locate|Find|Determine|Sketch|Trace|Generate|An?\s+(?:ellipse|parabola|hyperbola|cycloid|epicycloid|hypocycloid|involute|spiral|helix|point|line|straight\s+line|plane|lamina|plate|prism|pyramid|cylinder|cone|cube|tetrahedron|octahedron|sphere|hexagonal|pentagonal|square|triangular|rectangular|regular)|The\s+(?:end|axis|base|focus|major|minor|top|front))\b",
    re.IGNORECASE,
)


def _clean_pdf_page_lines(raw_page_text: str) -> str:
    kept: List[str] = []
    for ln in (raw_page_text or "").splitlines():
        if _PAGE_FOOTER_RE.match(ln.strip()):
            continue
        kept.append(ln.rstrip())
    return "\n".join(kept).strip()


def segment_questions_from_text(raw_text: str) -> List[Tuple[str, str]]:
    """
    Split a text block containing one or many Engineering Drawing questions into
    ordered `(question_number, clean_question_text)` pairs.
    Preserves sub-parts `(i)`, `(ii)`, `(a)`, `(b)` inside single problems.
    """
    cleaned = (raw_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not cleaned:
        return []

    # 1. Try line-by-line explicit numbered question segmentation
    lines = cleaned.splitlines()
    buckets: List[Tuple[str, List[str]]] = []
    cur_num: Optional[str] = None
    cur_lines: List[str] = []

    def _looks_like_question_start(body: str, has_word_prefix: bool) -> bool:
        b = body.strip()
        if not b or _SUBPART_OR_STEP_RE.match(b):
            return False
        if has_word_prefix:
            return len(b) >= 6
        if len(b) < 18:
            return False
        if _ED_PROBLEM_START_RE.match(b):
            return True
        parsed = parse_ed_text_deterministic(b)
        return parsed.topic is not None

    for ln in lines:
        s = ln.strip()
        if not s:
            if cur_lines:
                cur_lines.append("")
            continue
        m = _NUMBERED_LINE_RE.match(ln)
        if m:
            qnum = m.group("qnum1") or m.group("qnum2")
            has_word = bool(m.group("qnum1"))
            body = (m.group("body") or "").strip()
            if qnum and _looks_like_question_start(body, has_word):
                if cur_lines and any(x.strip() for x in cur_lines):
                    buckets.append((cur_num or str(len(buckets) + 1), cur_lines))
                elif cur_lines:
                    pass
                cur_num = str(int(qnum))
                cur_lines = [body]
                continue
        cur_lines.append(s)

    if cur_lines and any(x.strip() for x in cur_lines):
        if buckets or cur_num is not None:
            buckets.append((cur_num or str(len(buckets) + 1), cur_lines))

    # Ignore spurious single split if prefix preamble was tiny (e.g. a title before Q1)
    if len(buckets) >= 2:
        results: List[Tuple[str, str]] = []
        for idx, (qnum, blines) in enumerate(buckets):
            txt = "\n".join(x for x in blines).strip()
            # Filter pure exam-paper header before Question 1 if it is not an ED problem
            if idx == 0 and qnum == "1" and parse_ed_text_deterministic(txt).topic is None and len(txt) < 120:
                if _ED_PROBLEM_START_RE.match(txt) is None and "question" not in txt.lower():
                    continue
            if txt:
                results.append((qnum, txt))
        if len(results) >= 2:
            return results

    # 2. Try inline markers on one paragraph ("Question 1: ... Question 2: ... Question 3: ...")
    inline_matches = list(
        re.finditer(
            r"(?:^|\s+)(?:Question|Ques\.?|Q\.?|Problem|Prob\.?)\s*(\d{1,3})\s*[:.)\-]?\s+",
            cleaned,
            flags=re.IGNORECASE,
        )
    )
    if len(inline_matches) >= 2:
        inline_out: List[Tuple[str, str]] = []
        for i, mat in enumerate(inline_matches):
            start_pos = mat.end()
            end_pos = inline_matches[i + 1].start() if i + 1 < len(inline_matches) else len(cleaned)
            q_body = cleaned[start_pos:end_pos].strip()
            if q_body:
                inline_out.append((str(int(mat.group(1))), q_body))
        if len(inline_out) >= 2:
            return inline_out

    if len(buckets) == 1:
        single_txt = "\n".join(x for x in buckets[0][1]).strip()
        if single_txt and re.match(r"^(?:Question|Ques\.?|Q\.?|Problem|Prob\.?|Exercise)\s*\d+\b", cleaned, re.IGNORECASE):
            return [(buckets[0][0], single_txt)]

    # 3. Try blank-line or multi-line separated independent ED questions (unnumbered list of problems)
    blocks = [b.strip() for b in re.split(r"\n\s*\n+", cleaned) if b.strip()]
    if len(blocks) == 1 and len(lines) >= 2:
        non_empty = [ln.strip() for ln in lines if ln.strip()]
        if len(non_empty) >= 2 and all(
            _ED_PROBLEM_START_RE.match(ln) and parse_ed_text_deterministic(ln).topic is not None
            for ln in non_empty
        ):
            blocks = non_empty

    if len(blocks) >= 2:
        valid_blocks: List[Tuple[str, str]] = []
        ed_like = 0
        for idx, blk in enumerate(blocks, start=1):
            parsed = parse_ed_text_deterministic(blk)
            if parsed.topic is not None or _ED_PROBLEM_START_RE.match(blk):
                ed_like += 1
            valid_blocks.append((str(idx), blk))
        if ed_like >= 2:
            return valid_blocks

    return [("1", cleaned)]


def _parse_questions_json_from_llm(raw: str) -> List[Tuple[str, str]]:
    try:
        parsed = _extract_json_block(raw)
        items = parsed.get("questions") if isinstance(parsed, dict) else None
        if isinstance(items, list):
            out: List[Tuple[str, str]] = []
            for idx, item in enumerate(items, start=1):
                if isinstance(item, dict):
                    qtxt = str(item.get("text") or item.get("question") or "").strip()
                    qnum = str(item.get("number") or idx).strip()
                    if qtxt:
                        out.append((qnum, qtxt))
                elif isinstance(item, str) and item.strip():
                    out.append((str(idx), item.strip()))
            if out:
                return out
    except (json.JSONDecodeError, ValueError, TypeError, KeyError) as exc:
        _MQ_LOGGER.debug("Falling back to text segmentation after structured JSON parse: %s", exc)
    cleaned = re.sub(r"<think>.*?</think>", "", (raw or ""), flags=re.DOTALL).strip()
    return segment_questions_from_text(cleaned)


async def _ocr_image_questions(
    image_bytes: bytes,
    mime_type: str,
    context_hint: str = "",
) -> List[Tuple[str, str]]:
    """
    Extract ONE or MULTIPLE Engineering Drawing questions from an image via configured Vision LLM.
    Returns ordered list of `(question_number, extracted_text)`.
    """
    prompt = (
        "Examine this Engineering Drawing / Engineering Graphics image carefully. "
        "It may contain ONE question or MULTIPLE separate questions stacked vertically or numbered. "
        "Transcribe EVERY visible question verbatim in exact reading order, preserving every dimension, "
        "unit (mm, cm, m), inclination, and geometric condition without inventing missing values. "
        "Return ONLY valid JSON: {\"questions\": [{\"number\": \"1\", \"text\": \"...\"}]}. "
        "Do NOT merge two separate problems into one item, and do NOT split sub-parts like (i)/(ii) or (a)/(b) of the same problem."
    )
    if context_hint.strip():
        prompt += f"\nContext hint: {context_hint.strip()}"

    if nim_client.is_configured:
        b64 = base64.b64encode(image_bytes).decode("ascii")
        try:
            raw = await nim_client.chat_completion(
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                        ],
                    }
                ],
                model=settings.NVIDIA_VISION_MODEL,
                temperature=0.05,
                max_tokens=2200,
            )
            parsed = _parse_questions_json_from_llm(raw)
            if parsed:
                return parsed
        except (NvidiaNimError, Exception) as exc:
            SECURITY_MONITOR.record(
                "vision_batch_ocr_error",
                "low",
                "backend",
                "/api/interpret-batch",
                scrub_sensitive_text(str(exc), max_len=140),
                count_violation=False,
            )

    if settings.GEMINI_API_KEY:
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
            headers = {
                "x-goog-api-key": settings.GEMINI_API_KEY.strip(),
                "Content-Type": "application/json",
            }
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {
                                "inline_data": {
                                    "mime_type": mime_type,
                                    "data": base64.b64encode(image_bytes).decode("ascii"),
                                }
                            },
                        ]
                    }
                ],
                "generationConfig": {"response_mime_type": "application/json", "temperature": 0.05},
            }
            async with httpx.AsyncClient(timeout=35.0, follow_redirects=False) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                raw_txt = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = _parse_questions_json_from_llm(raw_txt)
                if parsed:
                    return parsed
        except Exception as exc:
            SECURITY_MONITOR.record(
                "gemini_batch_ocr_error",
                "low",
                "backend",
                "/api/interpret-batch",
                scrub_sensitive_text(str(exc), max_len=140),
                count_violation=False,
            )

    return []


async def _ocr_pdf_document(file_bytes: bytes, page_count: int) -> List[Tuple[str, str]]:
    """
    Extract all questions across scanned PDF pages using Gemini native PDF multimodal
    or embedded page-raster OCR via Pillow + NVIDIA Vision in manageable batches.
    """
    # 1. Native Gemini PDF batch extraction (reads vector + scanned PDFs up to page batches)
    if settings.GEMINI_API_KEY:
        try:
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
            headers = {
                "x-goog-api-key": settings.GEMINI_API_KEY.strip(),
                "Content-Type": "application/json",
            }
            prompt = (
                f"This {page_count}-page Engineering Drawing PDF may contain 1 to 50+ questions across pages. "
                "A single page may hold multiple questions, and a single question may wrap across page breaks. "
                "Extract EVERY Engineering Drawing question in exact numerical/reading order across ALL pages without skipping any. "
                "Return ONLY valid JSON: {\"questions\": [{\"number\": \"1\", \"text\": \"...\"}]}."
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": prompt},
                            {
                                "inline_data": {
                                    "mime_type": "application/pdf",
                                    "data": base64.b64encode(file_bytes).decode("ascii"),
                                }
                            },
                        ]
                    }
                ],
                "generationConfig": {"response_mime_type": "application/json", "temperature": 0.05},
            }
            async with httpx.AsyncClient(timeout=40.0, follow_redirects=False) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                raw_txt = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = _parse_questions_json_from_llm(raw_txt)
                if parsed:
                    return parsed
        except Exception as exc:
            SECURITY_MONITOR.record(
                "gemini_pdf_ocr_error",
                "low",
                "backend",
                "/api/interpret-batch",
                scrub_sensitive_text(str(exc), max_len=140),
                count_violation=False,
            )

    # 2. Extract embedded raster images per scanned page via pypdf + Pillow and OCR sequentially in batches
    if nim_client.is_configured:
        try:
            reader = PdfReader(io.BytesIO(file_bytes), strict=False)
            extracted_page_chunks: List[str] = []
            for p_idx, page in enumerate(reader.pages[: settings.MAX_PDF_PAGES]):
                page_txt = _clean_pdf_page_lines(page.extract_text() or "")
                if len(page_txt) >= 35:
                    extracted_page_chunks.append(page_txt)
                    continue
                imgs = getattr(page, "images", None) or []
                if imgs:
                    for img_obj in imgs[:3]:
                        raw_img = getattr(img_obj, "data", None)
                        if not raw_img:
                            continue
                        try:
                            with Image.open(io.BytesIO(raw_img)) as im:
                                rgb = im.convert("RGB")
                                buf = io.BytesIO()
                                rgb.save(buf, format="JPEG", quality=88)
                                q_items = await _ocr_image_questions(
                                    buf.getvalue(),
                                    "image/jpeg",
                                    context_hint=f"Scanned PDF page {p_idx + 1} of {len(reader.pages)}",
                                )
                                for _, qt in q_items:
                                    extracted_page_chunks.append(qt)
                        except (OSError, ValueError) as exc:
                            _MQ_LOGGER.debug("Skipped unreadable embedded PDF image on page %s: %s", p_idx + 1, exc)
            if extracted_page_chunks:
                combined = "\n".join(extracted_page_chunks)
                return segment_questions_from_text(combined)
        except Exception as exc:
            _MQ_LOGGER.debug("PDF embedded raster OCR fallback stopped cleanly: %s", exc)

    return []


async def extract_questions_from_pdf_file(
    file_bytes: bytes,
    filename: Optional[str] = None,
) -> Tuple[str, List[Tuple[str, str]], List[str]]:
    """
    Extract text and detect all questions from a PDF (text-based or scanned).
    Never equates 1 page = 1 question: joins full document text flow cleanly before splitting,
    and runs OCR for scanned pages when needed.
    """
    warnings: List[str] = []
    try:
        reader = PdfReader(io.BytesIO(file_bytes), strict=False)
    except Exception:
        raise HTTPException(status_code=400, detail="Could not safely parse PDF file. Ensure it is valid and unlocked.")

    if getattr(reader, "is_encrypted", False):
        raise HTTPException(status_code=400, detail="Encrypted PDFs are not supported. Please unlock or paste the questions.")

    total_pages = len(reader.pages)
    if total_pages > settings.MAX_PDF_PAGES:
        warnings.append(
            f"PDF contains {total_pages} pages; processed the first {settings.MAX_PDF_PAGES} pages."
        )

    page_texts: List[str] = []
    scanned_page_count = 0
    for page in reader.pages[: settings.MAX_PDF_PAGES]:
        cleaned_pg = _clean_pdf_page_lines(page.extract_text() or "")
        if len(cleaned_pg) < 25:
            scanned_page_count += 1
        if cleaned_pg:
            page_texts.append(cleaned_pg)

    joined_text = "\n".join(page_texts).strip()
    is_mostly_scanned = len(joined_text) < 40 or (
        scanned_page_count > 0 and scanned_page_count >= max(1, total_pages // 2)
    )

    if is_mostly_scanned:
        ocr_questions = await _ocr_pdf_document(file_bytes, min(total_pages, settings.MAX_PDF_PAGES))
        if ocr_questions:
            full_ocr = "\n".join(f"Question {n}: {t}" for n, t in ocr_questions)
            return full_ocr, ocr_questions, warnings
        if not joined_text:
            safe_name = sanitize_filename(filename)
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Scanned PDF '{safe_name}' did not yield selectable text and Vision OCR could not transcribe questions. "
                    "Please check AI/OCR service connectivity or paste the question text directly."
                ),
            )

    segmented = segment_questions_from_text(joined_text)
    if not segmented:
        raise HTTPException(status_code=422, detail="No Engineering Drawing questions were detected in the uploaded PDF.")
    return joined_text, segmented, warnings


def _solve_solution_for_interpretation(
    interp: InterpretationResult,
    question_text: str,
) -> Optional[GeometrySolution]:
    if not interp.topic or interp.clarification_needed:
        return None
    p = dict(interp.parameters or {})
    t = str(interp.topic)
    if t.lower() == "solids" and question_text:
        sub_split = extract_sub_parts(question_text)
        if sub_split:
            _, parts = sub_split
            case_sols = []
            for marker, body in parts:
                low_b = body.lower()
                sub_p = dict(p)
                if "perpendicular to vp" in low_b:
                    sub_p["face_vp_orientation"] = "perpendicular_vp"
                elif "parallel to vp" in low_b:
                    sub_p["face_vp_orientation"] = "parallel_vp"
                else:
                    sub_p["face_vp_orientation"] = "auto"
                if "rectangular face" in low_b:
                    sub_p["resting_on"] = "rectangular_face"
                    sub_p["axis_hp_deg"] = 0.0
                c_sol = dispatch_geometry_solver("solids", sub_p)
                case_sols.append((marker, body, c_sol))
            return compose_multi_case_solutions(case_sols[0][2].title, case_sols)
    return dispatch_geometry_solver(t, p)


async def analyze_question_batch(
    text: Optional[str] = None,
    files: Optional[List[Tuple[bytes, str, str]]] = None,
    teacher_method: Optional[str] = None,
) -> BatchInterpretationResponse:
    """
    Unified entry point for ALL input modalities:
    - Single text question
    - Multiple pasted questions
    - Single uploaded image
    - Multiple uploaded images
    - Multi-question PDF (selectable text & scanned OCR)
    - Cropped camera photograph (passed as single PNG/JPEG image)
    """
    raw_entries: List[Dict[str, Any]] = []
    warnings: List[str] = []
    uploaded_list = list(files or [])

    pdf_files = [(b, m, n) for b, m, n in uploaded_list if m == "application/pdf"]
    image_files = [(b, m, n) for b, m, n in uploaded_list if m and m.startswith("image/")]

    source_kind = "text"
    if pdf_files and image_files:
        source_kind = "mixed"
    elif pdf_files:
        source_kind = "pdf"
    elif len(image_files) > 1:
        source_kind = "multi_image"
    elif len(image_files) == 1:
        source_kind = "image"

    # 1. Process PDF uploads (preserving cross-page question boundaries)
    for f_bytes, _mime, fname in pdf_files:
        _full_txt, q_pairs, pdf_warns = await extract_questions_from_pdf_file(f_bytes, fname)
        warnings.extend(pdf_warns)
        for qn, qt in q_pairs:
            raw_entries.append(
                {
                    "qnum": qn,
                    "text": qt,
                    "source_kind": "pdf",
                    "source_filename": fname,
                }
            )

    # 2. Process image uploads (each image may contain 1 or more questions)
    for idx_img, (img_bytes, img_mime, fname) in enumerate(image_files):
        img_questions = await _ocr_image_questions(
            img_bytes,
            img_mime,
            context_hint=f"Image {idx_img + 1} of {len(image_files)} ({fname}); {text or ''}".strip(),
        )
        if img_questions:
            for qn, qt in img_questions:
                raw_entries.append(
                    {
                        "qnum": qn,
                        "text": qt,
                        "source_kind": "image",
                        "source_filename": fname,
                    }
                )
        else:
            # Image received without usable OCR output: surface a clear clarification item instead of dropping silently
            single_img_res = await NVIDIA_ENGINEERING_INTELLIGENCE.analyze_question(
                text=text,
                file_bytes=img_bytes,
                mime_type=img_mime,
                filename=fname,
                teacher_method=teacher_method,
            )
            if single_img_res.extracted_text:
                for qn, qt in segment_questions_from_text(single_img_res.extracted_text):
                    raw_entries.append(
                        {
                            "qnum": qn,
                            "text": qt,
                            "source_kind": "image",
                            "source_filename": fname,
                        }
                    )
            else:
                raw_entries.append(
                    {
                        "qnum": str(len(raw_entries) + 1),
                        "text": f"Uploaded image ({sanitize_filename(fname)})",
                        "source_kind": "image",
                        "source_filename": fname,
                        "precomputed_interpretation": single_img_res,
                    }
                )

    # 3. Process direct/pasted text questions
    trimmed_text = (text or "").strip()
    if trimmed_text:
        text_pairs = segment_questions_from_text(trimmed_text)
        for qn, qt in text_pairs:
            raw_entries.append(
                {
                    "qnum": qn,
                    "text": qt,
                    "source_kind": "text",
                    "source_filename": None,
                }
            )

    if not raw_entries:
        raise HTTPException(
            status_code=422,
            detail="Please enter one or more Engineering Drawing questions, or upload an image/PDF.",
        )

    # Process questions in manageable bounded batches (max 5 concurrent AI calls)
    sem = asyncio.Semaphore(5)

    async def _analyze_entry(idx: int, entry: Dict[str, Any]) -> BatchedQuestionItem:
        pre_interp: Optional[InterpretationResult] = entry.get("precomputed_interpretation")
        q_text = str(entry["text"]).strip()
        if pre_interp is not None:
            interp = pre_interp
        else:
            async with sem:
                interp = await NVIDIA_ENGINEERING_INTELLIGENCE.analyze_question(
                    text=q_text,
                    teacher_method=teacher_method,
                )
        sol: Optional[GeometrySolution] = None
        # Immediately pre-solve Question 1 (plus small local-speed batches up to 5) so 2D & 3D render right away
        if idx == 0:
            try:
                sol = _solve_solution_for_interpretation(interp, q_text)
            except ValueError as exc:
                interp.clarification_needed = True
                interp.clarification_question = scrub_sensitive_text(str(exc), max_len=160)
                sol = None

        return BatchedQuestionItem(
            index=idx + 1,
            question_number=str(entry.get("qnum") or idx + 1),
            question_text=interp.extracted_text.strip() or q_text,
            source_kind=str(entry.get("source_kind") or source_kind),
            source_filename=entry.get("source_filename"),
            interpretation=interp,
            solution=sol,
        )

    items = await asyncio.gather(*[_analyze_entry(i, e) for i, e in enumerate(raw_entries)])
    full_text = "\n\n".join(
        f"Question {it.question_number}: {it.question_text}" for it in items
    )

    return BatchInterpretationResponse(
        total_questions=len(items),
        source_kind=source_kind,
        extracted_full_text=full_text[:45_000],
        warnings=warnings,
        items=items,
    )
