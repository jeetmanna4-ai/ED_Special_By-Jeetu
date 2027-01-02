"""
Tests for Unified Multi-Question Segmentation, Cross-Page PDF Parsing,
Image Batch OCR Handling, Tangent/Normal 3D Points (`T1/T2`, `N1/N2`),
and `/api/interpret-batch` Endpoint.
"""

from fastapi.testclient import TestClient

from app.ai.multi_question import (
    extract_questions_from_pdf_file,
    segment_questions_from_text,
)
from app.geometry import dispatch_geometry_solver
from app.main import app

client = TestClient(app)


def _build_minimal_text_pdf(pages_lines: list[list[str]]) -> bytes:
    """Build a valid multi-page uncompressed PDF containing selectable text lines."""
    objects: list[bytes] = []

    # Object 1: Catalog, Object 2: Pages (placeholder updated after pages generated), Object 3: Font
    objects.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    page_obj_nums = []
    next_obj_num = 4
    page_content_pairs: list[tuple[int, int, bytes]] = []

    for lines in pages_lines:
        p_num = next_obj_num
        c_num = next_obj_num + 1
        next_obj_num += 2
        page_obj_nums.append(p_num)

        stream_cmds = ["BT", "/F1 11 Tf", "50 740 Td", "15 TL"]
        for line in lines:
            esc = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            stream_cmds.append(f"({esc}) Tj T*")
        stream_cmds.append("ET")
        stream_bytes = "\n".join(stream_cmds).encode("latin-1")
        page_content_pairs.append((p_num, c_num, stream_bytes))

    kids_str = " ".join(f"{n} 0 R" for n in page_obj_nums)
    objects.append(
        f"2 0 obj\n<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_nums)} >>\nendobj\n".encode(
            "latin-1"
        )
    )
    objects.append(
        b"3 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n"
    )

    for p_num, c_num, stream_bytes in page_content_pairs:
        p_obj = (
            f"{p_num} 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {c_num} 0 R >>\nendobj\n"
        ).encode("latin-1")
        c_obj = (
            f"{c_num} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        )
        objects.append(p_obj)
        objects.append(c_obj)

    header = b"%PDF-1.4\n"
    offsets: list[int] = []
    pos = len(header)
    body = bytearray(header)
    for obj in objects:
        offsets.append(pos)
        body.extend(obj)
        pos += len(obj)

    xref_pos = pos
    xref_lines = [f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("latin-1")]
    for off in offsets:
        xref_lines.append(f"{off:010d} 00000 n \n".encode("latin-1"))
    trailer = (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "latin-1"
        )
    )
    body.extend(b"".join(xref_lines))
    body.extend(trailer)
    return bytes(body)


def test_segment_multiple_pasted_questions_multiline_and_inline():
    multiline_q = (
        "Question 1: Draw an ellipse with major axis 100 mm and minor axis 60 mm using the concentric circle method.\n"
        "Question 2: Construct a cycloid for a rolling circle of diameter 50 mm for one complete revolution.\n"
        "Question 3: Draw an involute of a circle of 40 mm diameter.\n"
        "Question 4: Construct a parabola of base 80 mm and height 60 mm using the rectangle method."
    )
    segs = segment_questions_from_text(multiline_q)
    assert len(segs) == 4
    assert [n for n, _ in segs] == ["1", "2", "3", "4"]
    assert "ellipse" in segs[0][1].lower()
    assert "cycloid" in segs[1][1].lower()
    assert "involute" in segs[2][1].lower()
    assert "parabola" in segs[3][1].lower()

    inline_q = (
        "Question 1: Draw an ellipse major axis 100 mm minor axis 60 mm by concentric circle method. "
        "Question 2: Draw a cycloid of diameter 50 mm for one revolution. "
        "Question 3: Draw an involute of a circle of 40 mm diameter."
    )
    segs_inline = segment_questions_from_text(inline_q)
    assert len(segs_inline) == 3
    assert [n for n, _ in segs_inline] == ["1", "2", "3"]


def test_single_multi_case_solid_subparts_are_not_split():
    q_subparts = (
        "A pentagonal prism of base side 25 mm and axis 55 mm rests on HP on one of its rectangular faces. "
        "Draw its projections when:\n"
        "(i) its axis is perpendicular to VP\n"
        "(ii) its axis is parallel to VP."
    )
    segs = segment_questions_from_text(q_subparts)
    assert len(segs) == 1


def test_pdf_cross_page_question_continuity_and_multi_per_page():
    # Page 1 has Q1 + beginning of Q2 + "Page 1 of 2"; Page 2 finishes Q2 + Q3 + Q4 + Q5
    pdf_bytes = _build_minimal_text_pdf([
        [
            "Question 1: Draw an ellipse major axis 100 mm and minor axis 60 mm by concentric circle method.",
            "Question 2: A point A is 30 mm above HP and 40 mm",
            "Page 1 of 2",
        ],
        [
            "in front of VP. Draw its projections.",
            "Question 3: Construct a cycloid for a rolling circle of 50 mm diameter.",
            "Question 4: Draw an involute of a circle of 40 mm diameter.",
            "Question 5: Construct a parabola of base 80 mm and height 60 mm using rectangle method.",
            "Page 2 of 2",
        ],
    ])
    import asyncio

    _, segs, _ = asyncio.run(extract_questions_from_pdf_file(pdf_bytes, "exam.pdf"))
    assert len(segs) == 5, f"Expected 5 questions across 2 pages, got {len(segs)}: {segs}"
    assert "30 mm above HP" in segs[1][1] and "in front of VP" in segs[1][1]


def test_interpret_batch_endpoint_text_and_pdf():
    multi_txt = (
        "Question 1: Draw an ellipse major axis 100 mm minor axis 60 mm by concentric circle method.\n"
        "Question 2: Construct a cycloid of 50 mm diameter for one complete revolution.\n"
        "Question 3: Draw an involute of a circle of 40 mm diameter.\n"
        "Question 4: Construct a parabola of base 80 mm and height 60 mm by rectangle method."
    )
    resp = client.post("/api/interpret-batch", data={"text": multi_txt})
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_questions"] == 4
    items = data["items"]
    assert [it["interpretation"]["topic"] for it in items] == [
        "conics",
        "curves",
        "curves",
        "conics",
    ]
    # Question 1 arrives immediately pre-solved with full 2D & 3D data
    assert items[0]["solution"] is not None
    assert items[0]["solution"]["validated"] is True
    assert len(items[0]["solution"]["projections_2d"]) > 10
    assert len(items[0]["solution"]["lines"]) > 5

    # Verify multi-question PDF upload returns all questions in original order
    pdf_bytes = _build_minimal_text_pdf([
        [
            "Question 1: Draw a square lamina of 40 mm side inclined at 45 deg to HP.",
            "Question 2: Draw projections of a hexagonal prism base 25 mm height 60 mm.",
        ]
    ])
    resp_pdf = client.post(
        "/api/interpret-batch",
        files={"file": ("questions.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp_pdf.status_code == 200
    pdf_data = resp_pdf.json()
    assert pdf_data["total_questions"] == 2
    assert pdf_data["items"][0]["interpretation"]["topic"] == "planes"
    assert pdf_data["items"][1]["interpretation"]["topic"] == "solids"


def test_tangent_normal_emits_distinct_3d_points():
    sol_cyc = dispatch_geometry_solver(
        "curves",
        {"curve_type": "cycloid", "radius": 25.0, "show_tangent_normal": True},
    )
    ids_3d = {pt.id for pt in sol_cyc.points}
    assert any("pt_tangent" in i for i in ids_3d)
    assert any("pt_normal" in i for i in ids_3d)
    lbls_3d = {pt.label for pt in sol_cyc.points}
    assert {"T", "T\u2082", "M", "P", "N"}.issubset(lbls_3d)

    sol_el = dispatch_geometry_solver(
        "conics",
        {"conic_type": "ellipse", "major_axis": 100.0, "minor_axis": 60.0, "show_tangent_normal": True},
    )
    assert any("pt_tangent" in pt.id for pt in sol_el.points)
    assert any("pt_normal" in pt.id for pt in sol_el.points)
