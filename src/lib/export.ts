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

  // Header
  doc.setFillColor(15, 23, 42);
  doc.rect(0, 0, pageW, 24, "F");
  doc.setTextColor(56, 189, 248);
  doc.setFontSize(14);
  doc.setFont("helvetica", "bold");
  doc.text("JEETU DRAFTING STUDIO — ENGINEERING SOLUTION", 14, 11);
  doc.setTextColor(226, 232, 240);
  doc.setFontSize(9);
  doc.setFont("helvetica", "normal");
  doc.text(
    `${solution.title}  |  Topic: ${solution.topic.toUpperCase()}  |  Convention: ${solution.projection_convention.replace("_", " ").toUpperCase()}`,
    14,
    18
  );

  let y = 32;
  doc.setTextColor(17, 17, 17);
  doc.setFontSize(11);
  doc.setFont("helvetica", "bold");
  doc.text("1. Problem Interpretation & Given Data", 14, y);
  y += 6;
  doc.setFontSize(9.5);
  doc.setFont("helvetica", "normal");
  const givenLines = doc.splitTextToSize(
    `Interpretation: ${solution.explanation.interpretation || ""}\nGiven: ${solution.explanation.given || ""}`,
    pageW - 28
  );
  doc.text(givenLines, 14, y);
  y += givenLines.length * 4.5 + 4;

  // 3D & 2D Images side by side
  if (png3D) {
    doc.setFont("helvetica", "bold");
    doc.text("2. 3D Model & 2D Orthographic Projection", 14, y);
    y += 4;
    doc.addImage(png3D, "PNG", 14, y, 88, 66);
  }

  if (svg2DEl) {
    const serializer = new XMLSerializer();
    const svgStr = serializer.serializeToString(svg2DEl);
    const img = new Image();
    const svgBlob = new Blob([svgStr], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(svgBlob);
    await new Promise<void>((resolve) => {
      img.onload = () => {
        const canvas = document.createElement("canvas");
        canvas.width = 900;
        canvas.height = 900;
        const ctx = canvas.getContext("2d");
        if (ctx) {
          ctx.fillStyle = "#ffffff";
          ctx.fillRect(0, 0, 900, 900);
          ctx.drawImage(img, 0, 0, 900, 900);
          doc.addImage(canvas.toDataURL("image/png"), "PNG", 108, y, 88, 66);
        }
        URL.revokeObjectURL(url);
        resolve();
      };
      img.src = url;
    });
  }

  y += 74;

  // Colour-Coded Point Identification Legend Key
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
    if (y > 245) {
      doc.addPage();
      y = 20;
    }
    doc.setFont("helvetica", "bold");
    doc.setFontSize(11);
    doc.setTextColor(17, 17, 17);
    doc.text("3. Colour-Coded Point Identification Legend", 14, y);
    y += 5.5;
    doc.setFont("helvetica", "normal");
    doc.setFontSize(8.5);
    const cols = allFallbackLegend.length > 14 ? 2 : 1;
    const colW = cols === 2 ? 90 : 175;
    allFallbackLegend.forEach((entry, idx) => {
      const cIdx = idx % cols;
      if (cIdx === 0 && idx > 0) {
        y += 4.6;
        if (y > 272) {
          doc.addPage();
          y = 20;
        }
      }
      const xBase = 16 + cIdx * colW;
      const hex = entry.hex.replace("#", "");
      const r = parseInt(hex.slice(0, 2), 16) || 0;
      const g = parseInt(hex.slice(2, 4), 16) || 0;
      const b = parseInt(hex.slice(4, 6), 16) || 0;
      doc.setFillColor(r, g, b);
      doc.setDrawColor(15, 23, 42);
      doc.circle(xBase + 1.4, y - 1.1, 1.35, "FD");
      doc.setTextColor(15, 23, 42);
      const sep = entry.tnKind ? ":" : "=";
      doc.text(`${entry.colorName} ${sep} ${entry.pointDisplay}`, xBase + 4.5, y);
    });
    y += 7;
  }

  // Given & Verified Engineering Data
  const fvr = solution.explanation?.verification_report?.final_verification_report;
  if (y > 255) {
    doc.addPage();
    y = 20;
  }
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text(`4. Engineering Data & Verification (${fvr?.status || (solution.validated ? "VERIFIED" : "ERROR")})`, 14, y);
  y += 6;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  if (solution.explanation?.given) {
    const gLines = doc.splitTextToSize(`• Given: ${solution.explanation.given}`, pageW - 30);
    doc.text(gLines, 16, y);
    y += gLines.length * 4.2 + 1.5;
  }
  for (const calc of solution.calculations.slice(0, 8)) {
    if (y > 270) {
      doc.addPage();
      y = 20;
    }
    doc.text(`• ${calc.label}: ${calc.value} ${calc.unit}`, 16, y);
    y += 4.6;
  }

  y += 4;
  if (y > 260) {
    doc.addPage();
    y = 20;
  }
  doc.setFont("helvetica", "bold");
  doc.setFontSize(11);
  doc.text("5. Step-by-Step Construction Procedure", 14, y);
  y += 6;
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9);
  for (const st of solution.steps) {
    if (y > 270) {
      doc.addPage();
      y = 20;
    }
    const lines = doc.splitTextToSize(`Step ${st.step}: ${st.title} — ${st.description}`, pageW - 30);
    doc.text(lines, 16, y);
    y += lines.length * 4.2 + 1.5;
  }

  doc.save(sanitizeDownloadName(solution.title.replace(/\s+/g, "_").toLowerCase(), ".pdf"));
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
