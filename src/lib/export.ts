import { jsPDF } from "jspdf";
import { GeometrySolution } from "@/types/geometry";
import { assignPointColours } from "@/lib/pointColors";

function sanitizeDownloadName(filename: string, ext: string): string {
  const cleaned = filename
    .replace(/[/\\?%*:|"<>]/g, "_")
    .replace(/\.+/g, ".")
    .replace(/^\.+/, "")
    .trim();
  const base = cleaned || "drawing";
  return base.toLowerCase().endsWith(ext) ? base : `${base}${ext}`;
}

export function exportSvgElement(svgEl: SVGSVGElement | null, filename: string) {
  if (!svgEl) return;
  const serializer = new XMLSerializer();
  const source = serializer.serializeToString(svgEl);
  const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  triggerDownload(url, sanitizeDownloadName(filename, ".svg"));
  URL.revokeObjectURL(url);
}

export function exportPngDataUrl(dataUrl: string | null, filename: string) {
  if (!dataUrl) return;
  triggerDownload(dataUrl, sanitizeDownloadName(filename, ".png"));
}

export async function exportSvgAsPng(svgEl: SVGSVGElement | null, filename: string) {
  if (!svgEl) return;
  const serializer = new XMLSerializer();
  const svgStr = serializer.serializeToString(svgEl);
  const img = new Image();
  const svgBlob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(svgBlob);

  await new Promise<void>((resolve, reject) => {
    img.onload = () => {
      const vb = svgEl.viewBox?.baseVal;
      const ratio = vb && vb.width > 0 && vb.height > 0 ? vb.height / vb.width : 1;
      const canvas = document.createElement("canvas");
      canvas.width = 1800;
      canvas.height = Math.max(900, Math.round(1800 * ratio));
      const ctx = canvas.getContext("2d");
      if (ctx) {
        ctx.fillStyle = "#ffffff";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const pngUrl = canvas.toDataURL("image/png");
        triggerDownload(pngUrl, sanitizeDownloadName(filename, ".png"));
      }
      URL.revokeObjectURL(url);
      resolve();
    };
    img.onerror = reject;
    img.src = url;
  });
}

export async function exportSolutionPdf(
  solution: GeometrySolution,
  png3D: string | null,
  svg2DEl: SVGSVGElement | null
) {
  const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
  const pageW = doc.internal.pageSize.getWidth();
  const pageH = doc.internal.pageSize.getHeight();
  const marginX = 14;
  const contentW = pageW - 2 * marginX;
  const bottomLimitY = pageH - 16;

  // Dynamic Header Banner (auto-wraps long titles strictly inside margin)
  const subRaw = `${solution.title || "Engineering Drawing"}  |  Topic: ${(solution.topic || "").toUpperCase()}  |  Convention: ${(solution.projection_convention || "first_angle").replace("_", " ").toUpperCase()}`;
  doc.setFontSize(8.8);
  doc.setFont("helvetica", "normal");
  const subLines = doc.splitTextToSize(subRaw, contentW);
  const headerH = Math.max(24, 15 + subLines.length * 4.2 + 3);

  doc.setFillColor(15, 23, 42);
  doc.rect(0, 0, pageW, headerH, "F");
  doc.setTextColor(56, 189, 248);
  doc.setFontSize(13.5);
  doc.setFont("helvetica", "bold");
  doc.text("JEETU DRAFTING STUDIO — ENGINEERING SOLUTION", marginX, 10);
  doc.setTextColor(226, 232, 240);
  doc.setFontSize(8.8);
  doc.setFont("helvetica", "normal");
  doc.text(subLines, marginX, 16);

  let y = headerH + 8;

  const ensureSpace = (neededMm: number) => {
    if (y + neededMm > bottomLimitY) {
      doc.addPage();
      y = 16;
    }
  };

  const drawSectionHeading = (title: string) => {
    ensureSpace(12);
    doc.setTextColor(15, 23, 42);
    doc.setFontSize(11);
    doc.setFont("helvetica", "bold");
    doc.text(title, marginX, y);
    y += 5.5;
  };

  // 1. Problem Interpretation & Given Data
  drawSectionHeading("1. Problem Interpretation & Given Data");
  doc.setFontSize(9.2);
  doc.setFont("helvetica", "normal");
  doc.setTextColor(30, 41, 59);
  const givenParagraphs = [
    `Interpretation: ${solution.explanation?.interpretation || ""}`,
    `Given: ${solution.explanation?.given || ""}`,
  ];
  for (const para of givenParagraphs) {
    const wrapped = doc.splitTextToSize(para, contentW);
    for (const ln of wrapped) {
      ensureSpace(4.6);
      doc.text(ln, marginX, y);
      y += 4.3;
    }
  }
  y += 3;

  // Rasterize 2D SVG preserving true aspect ratio (never distorts geometry)
  let img2D: { dataUrl: string; aspect: number } | null = null;
  if (svg2DEl) {
    const serializer = new XMLSerializer();
    const svgStr = serializer.serializeToString(svg2DEl);
    const img = new Image();
    const svgBlob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(svgBlob);
    img2D = await new Promise<{ dataUrl: string; aspect: number } | null>((resolve) => {
      img.onload = () => {
        const vb = svg2DEl.viewBox?.baseVal;
        const aspect =
          vb && vb.width > 0 && vb.height > 0
            ? vb.height / vb.width
            : img.naturalWidth > 0 && img.naturalHeight > 0
            ? img.naturalHeight / img.naturalWidth
            : 0.72;
        const canvas = document.createElement("canvas");
        canvas.width = 2000;
        canvas.height = Math.max(600, Math.round(2000 * aspect));
        const ctx = canvas.getContext("2d");
        if (ctx) {
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, canvas.width, canvas.height);
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
          resolve({ dataUrl: canvas.toDataURL("image/png"), aspect });
        } else {
          resolve(null);
        }
        URL.revokeObjectURL(url);
      };
      img.onerror = () => {
        URL.revokeObjectURL(url);
        resolve(null);
      };
      img.src = url;
    });
  }

  let img3D: { dataUrl: string; aspect: number } | null = null;
  if (png3D) {
    img3D = await new Promise<{ dataUrl: string; aspect: number } | null>((resolve) => {
      const im = new Image();
      im.onload = () => {
        const asp = im.naturalWidth > 0 && im.naturalHeight > 0 ? im.naturalHeight / im.naturalWidth : 0.75;
        resolve({ dataUrl: png3D, aspect: asp });
      };
      im.onerror = () => resolve({ dataUrl: png3D, aspect: 0.75 });
      im.src = png3D;
    });
  }

  // 2. Proportional Engineering Drawings (auto-paginate & keep inside margins)
  if (img2D || img3D) {
    if (img2D && img3D) {
      // Check if 2D + 3D fit side-by-side cleanly vs stacked full-width without distortion
      const halfW = (contentW - 6) / 2;
      const h3D = halfW * img3D.aspect;
      const h2D = halfW * img2D.aspect;
      const rowH = Math.max(h3D, h2D);
      if (rowH <= 88) {
        drawSectionHeading("2. 3D Model & 2D Orthographic Construction");
        ensureSpace(rowH + 6);
        doc.setDrawColor(203, 213, 225);
        doc.rect(marginX, y, halfW, h3D);
        doc.addImage(img3D.dataUrl, "PNG", marginX, y, halfW, h3D);
        doc.rect(marginX + halfW + 6, y, halfW, h2D);
        doc.addImage(img2D.dataUrl, "PNG", marginX + halfW + 6, y, halfW, h2D);
        y += rowH + 6;
      } else {
        drawSectionHeading("2. 2D Construction & 3D Preview");
        const full2DH = Math.min(115, contentW * img2D.aspect);
        const full2DW = full2DH / img2D.aspect;
        ensureSpace(full2DH + 6);
        const x2D = marginX + (contentW - full2DW) / 2;
        doc.setDrawColor(203, 213, 225);
        doc.rect(x2D, y, full2DW, full2DH);
        doc.addImage(img2D.dataUrl, "PNG", x2D, y, full2DW, full2DH);
        y += full2DH + 6;

        const full3DH = Math.min(90, contentW * img3D.aspect);
        const full3DW = full3DH / img3D.aspect;
        ensureSpace(full3DH + 6);
        const x3D = marginX + (contentW - full3DW) / 2;
        doc.rect(x3D, y, full3DW, full3DH);
        doc.addImage(img3D.dataUrl, "PNG", x3D, y, full3DW, full3DH);
        y += full3DH + 6;
      }
    } else if (img2D) {
      drawSectionHeading("2. 2D Orthographic Construction");
      const drawH = Math.min(130, contentW * img2D.aspect);
      const drawW = drawH / img2D.aspect;
      ensureSpace(drawH + 6);
      const x2D = marginX + (contentW - drawW) / 2;
      doc.setDrawColor(203, 213, 225);
      doc.rect(x2D, y, drawW, drawH);
      doc.addImage(img2D.dataUrl, "PNG", x2D, y, drawW, drawH);
      y += drawH + 6;
    } else if (img3D) {
      drawSectionHeading("2. 3D Interactive Model View");
      const drawH = Math.min(100, contentW * img3D.aspect);
      const drawW = drawH / img3D.aspect;
      ensureSpace(drawH + 6);
      const x3D = marginX + (contentW - drawW) / 2;
      doc.setDrawColor(203, 213, 225);
      doc.rect(x3D, y, drawW, drawH);
      doc.addImage(img3D.dataUrl, "PNG", x3D, y, drawW, drawH);
      y += drawH + 6;
    }
  }

  // 3. Colour-Coded Point Identification Legend Key (wrapped inside columns, auto-paginated)
  const registry = assignPointColours(solution);
  const pdfLegendEntries = registry.getLegendEntries("combined");
  const allFallbackLegend =
    pdfLegendEntries.length > 0
      ? pdfLegendEntries
      : [
          ...registry.getLegendEntries("development"),
          ...registry.getLegendEntries("true_shape"),
        ];
  if (allFallbackLegend.length > 0) {
    drawSectionHeading("3. Colour-Coded Point Identification Legend");
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8.5);
    const cols = allFallbackLegend.length > 10 ? 2 : 1;
    const colGap = 6;
    const colW = cols === 2 ? (contentW - colGap) / 2 : contentW;

    for (let i = 0; i < allFallbackLegend.length; i += cols) {
      const rowEntries = allFallbackLegend.slice(i, i + cols);
      const wrappedCols = rowEntries.map((entry) =>
        doc.splitTextToSize(`${entry.colorName} = ${entry.pointDisplay}`, colW - 8)
      );
      const maxLines = Math.max(1, ...wrappedCols.map((arr) => arr.length));
      const rowHeight = maxLines * 4.0 + 1.2;
      ensureSpace(rowHeight);

      rowEntries.forEach((entry, cIdx) => {
        const xBase = marginX + cIdx * (colW + colGap);
        const hex = entry.hex.replace("#", "");
        const r = parseInt(hex.slice(0, 2), 16) || 0;
        const g = parseInt(hex.slice(2, 4), 16) || 0;
        const b = parseInt(hex.slice(4, 6), 16) || 0;
        doc.setFillColor(r, g, b);
        doc.setDrawColor(15, 23, 42);
        doc.circle(xBase + 1.8, y - 1.0, 1.35, "FD");
        doc.setTextColor(15, 23, 42);
        doc.text(wrappedCols[cIdx], xBase + 5.2, y);
      });
      y += rowHeight;
    }
    y += 4;
  }

  // 4. Given & Verified Engineering Data (ALL calculations wrapped strictly inside margins)
  const fvr = solution.explanation?.verification_report?.final_verification_report;
  drawSectionHeading(`4. Engineering Data & Verification (${fvr?.status || (solution.validated ? "VERIFIED" : "ERROR")})`);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(30, 41, 59);
  if (solution.explanation?.given) {
    const gLines = doc.splitTextToSize(`• Given: ${solution.explanation.given}`, contentW - 2);
    ensureSpace(gLines.length * 4.3 + 2);
    doc.text(gLines, marginX + 2, y);
    y += gLines.length * 4.3 + 1.5;
  }
  for (const calc of solution.calculations || []) {
    const rowStr = `• ${calc.label}: ${calc.value} ${calc.unit || ""}`.trim() + (calc.formula ? ` [${calc.formula}]` : "");
    const cLines = doc.splitTextToSize(rowStr, contentW - 2);
    ensureSpace(cLines.length * 4.3 + 1.2);
    doc.text(cLines, marginX + 2, y);
    y += cLines.length * 4.3 + 1.2;
  }
  if (fvr?.tangent_normal_verification && fvr.tangent_normal_verification !== "Not requested in question") {
    const tnLines = doc.splitTextToSize(`• Tangent (T–T₂) & Normal (M–P–N): ${fvr.tangent_normal_verification}`, contentW - 2);
    ensureSpace(tnLines.length * 4.3 + 1.2);
    doc.text(tnLines, marginX + 2, y);
    y += tnLines.length * 4.3 + 1.2;
  }
  y += 4;

  // 5. Step-by-Step Construction Procedure (clean multi-page wrapping)
  drawSectionHeading("5. Step-by-Step Construction Procedure");
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  doc.setTextColor(30, 41, 59);
  for (const st of solution.steps || []) {
    const lines = doc.splitTextToSize(`Step ${st.step}: ${st.title} — ${st.description}`, contentW - 2);
    ensureSpace(lines.length * 4.3 + 2);
    doc.text(lines, marginX + 2, y);
    y += lines.length * 4.3 + 1.6;
  }

  // Page numbers & clean footer inside bottom margin across ALL pages
  const totalPages = doc.getNumberOfPages();
  for (let p = 1; p <= totalPages; p++) {
    doc.setPage(p);
    doc.setDrawColor(203, 213, 225);
    doc.line(marginX, pageH - 12, pageW - marginX, pageH - 12);
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8);
    doc.setTextColor(100, 116, 139);
    doc.text("Jeetu Drafting Studio · BIS Engineering Drawing Standard (mm)", marginX, pageH - 7);
    doc.text(`Page ${p} of ${totalPages}`, pageW - marginX, pageH - 7, { align: "right" });
  }

  doc.save(sanitizeDownloadName((solution.title || "solution").replace(/\s+/g, "_").toLowerCase(), ".pdf"));
}

export function exportSolutionDxf(solution: GeometrySolution) {
  const lines: string[] = [
    "0", "SECTION", "2", "HEADER", "0", "ENDSEC",
    "0", "SECTION", "2", "ENTITIES",
  ];

  const addLine = (x1: number, y1: number, x2: number, y2: number, layer: string) => {
    lines.push(
      "0", "LINE",
      "8", layer,
      "10", x1.toFixed(4), "20", y1.toFixed(4), "30", "0.0",
      "11", x2.toFixed(4), "21", y2.toFixed(4), "31", "0.0"
    );
  };

  addLine(-solution.bounds_mm, 0, solution.bounds_mm, 0, "XY_LINE");

  for (const el of solution.projections_2d) {
    const d = el.data as Record<string, unknown>;
    const layer = `${el.view.toUpperCase()}_${(d.style as string) || "SOLID"}`;
    if (el.kind === "line") {
      const s = d.start as number[];
      const e = d.end as number[];
      addLine(s[0], s[1], e[0], e[1], layer);
    } else if (el.kind === "circle") {
      const c = d.center as number[];
      const rad = Number(d.radius || 0);
      if (c && rad > 0) {
        lines.push(
          "0", "CIRCLE",
          "8", layer,
          "10", Number(c[0]).toFixed(4),
          "20", Number(c[1]).toFixed(4),
          "30", "0.0",
          "40", rad.toFixed(4)
        );
      }
    } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
      const pts = d.points as number[][];
      for (let i = 0; i < pts.length; i++) {
        const a = pts[i];
        const b = pts[(i + 1) % pts.length];
        addLine(a[0], a[1], b[0], b[1], layer);
      }
    }
  }

  lines.push("0", "ENDSEC", "0", "EOF");
  const blob = new Blob([lines.join("\n")], { type: "application/dxf" });
  const url = URL.createObjectURL(blob);
  triggerDownload(url, sanitizeDownloadName(solution.title.replace(/\s+/g, "_").toLowerCase(), ".dxf"));
  URL.revokeObjectURL(url);
}

function triggerDownload(url: string, filename: string) {
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
}
