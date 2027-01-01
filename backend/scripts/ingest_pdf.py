"""
Sequential PDF Knowledge Ingestion CLI for Jeetu Drafting Studio.
Usage:
  python backend/scripts/ingest_pdf.py path/to/book.pdf [--pdf1-bootstrap]
Never resets previously ingested PDFs; appends and integrates sequentially.
"""

import argparse
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import ensure_schema_migrations  # noqa: E402
from app.knowledge.extractor import ingest_pdf_into_repository  # noqa: E402
from app.knowledge.pdf1_curated import get_pdf1_curated_entries  # noqa: E402
from app.knowledge.pdf2_curated import get_pdf2_curated_entries  # noqa: E402


PDF2_VISUAL_INSPECTION_NOTES = {
    202: "Ch. 8 Fig. 8-26 [Answer to Exercise (9), Fig. 8-21]: Six dimensioned/numbered multi-view orthographic solution grids (cases 25-30).",
}


PDF1_VISUAL_INSPECTION_NOTES = {
    1: "Textbook cover plate: Textbook of Engineering Drawing (2nd Ed.), K. Venkata Reddy, BS Publications.",
    11: "Intentionally blank divider page preceding Chapter 1.",
    69: "Ch. 4 tangency construction plates (circles tangent to lines/circles and arcs).",
    174: "Ch. 6 Orthographic projection blocks (Fig. 6.53-6.55) with numbered planar/inclined faces for Front/Top/Side matching.",
    175: "Ch. 6 Orthographic projection blocks (Fig. 6.56-6.58) with numbered stepped & chamfered faces.",
    183: "Ch. 6 Combination/exercise plates of solids and cut prisms/pyramids.",
    237: "Ch. 9 Fig. 9.36 House orthographic & isometric assembly (dimensions 600 x 600 x 400 x 525 mm).",
    314: "Worksheets divider title plate.",
    315: "Worksheet header / grid layout plate.",
    348: "Blank rectangular orthographic worksheet grid paper (practice template).",
    349: "Blank rectangular orthographic worksheet grid paper (practice template).",
    350: "Blank rectangular orthographic worksheet grid paper (practice template).",
    351: "Blank rectangular orthographic worksheet grid paper (practice template).",
    352: "Blank isometric + orthographic practice worksheet grid template.",
    353: "Blank isometric + orthographic practice worksheet grid template.",
    354: "Blank isometric + orthographic practice worksheet grid template.",
    355: "Blank isometric + orthographic practice worksheet grid template.",
}

# Add visual notes for scanned worksheet plates pp. 316-347 (Figs. 1-96)
for _p in range(316, 341):
    PDF1_VISUAL_INSPECTION_NOTES[_p] = (
        f"Worksheet Isometric-to-Orthographic visual plate (PDF p.{_p}): isometric grid solids with arrow indicating Front View direction (Figs. 1-75 series)."
    )
for _p in range(341, 348):
    PDF1_VISUAL_INSPECTION_NOTES[_p] = (
        f"Worksheet Orthographic-to-Isometric conversion plate (PDF p.{_p}): given FV/TV/SV orthographic grids mapped to isometric workspace (Figs. 76-96 series)."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest an Engineering Drawing PDF into unified knowledge storage.")
    parser.add_argument("pdf_path", help="Absolute or relative path to the PDF file.")
    parser.add_argument("--pdf1-bootstrap", action="store_true", help="Attach verified PDF 1 curated structures and full visual page notes.")
    parser.add_argument("--pdf2-bootstrap", action="store_true", help="Attach verified PDF 2 (N. D. Bhatt Part 1) curated structures and visual page notes.")
    args = parser.parse_args()

    ensure_schema_migrations()
    pdf_file = Path(args.pdf_path).resolve()
    pdf_bytes = pdf_file.read_bytes()

    if args.pdf1_bootstrap:
        report = ingest_pdf_into_repository(
            pdf_bytes=pdf_bytes,
            filename=pdf_file.name,
            title_override="Textbook of Engineering Drawing, Second Edition",
            author_override="K. Venkata Reddy",
            curated_entries=get_pdf1_curated_entries(),
            visual_notes=PDF1_VISUAL_INSPECTION_NOTES,
            visual_inspected=True,
            limitations_override=[
                "Pages 1 (cover) and 11 (intentionally blank) carry no body text.",
                "Pages 348-355 are blank practice grid sheets without printed problem statements.",
                "Pages 316-347 (Worksheets Figs. 1-96) and 174-175 (Figs. 6.53-6.58) contain scanned line-art drawings indexed visually with diagram descriptions.",
                "Printed textbook typos spotted during page-by-page verification: p.49 'Obatin', p.102 R=100 vs eq R=75, p.103 '700' for 70 deg, p.149 Fig 6.12 duplicate caption, p.171 ref '5.49' for '6.49'.",
            ],
        )
    elif args.pdf2_bootstrap:
        report = ingest_pdf_into_repository(
            pdf_bytes=pdf_bytes,
            filename=pdf_file.name,
            title_override="Engineering Drawing (Plane and Solid Geometry), 50th Ed. — Part 1",
            author_override="N. D. Bhatt, V. M. Panchal, Pramod R. Ingle",
            curated_entries=get_pdf2_curated_entries(),
            visual_notes=PDF2_VISUAL_INSPECTION_NOTES,
            visual_inspected=True,
            limitations_override=[
                "This PDF covers Part 1 of N. D. Bhatt 50th Ed. (PDF pp. 1-369; textbook pp. 1-355), ending inside Chapter 15 Development of Surfaces (Problem 15-5/15-6).",
                "PDF p. 202 (book p. 188, Fig. 8-26 Answers) is an image-heavy orthographic answer plate (88 OCR chars) inspected visually.",
                "Minor print/OCR typos observed during visual audit: p.1 OCR artifact, p.148 'Archemedian' variant spelling, p.174 'slidng'.",
            ],
        )
    else:
        report = ingest_pdf_into_repository(pdf_bytes=pdf_bytes, filename=pdf_file.name)

    print(report.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
