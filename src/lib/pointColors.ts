import { GeometrySolution, Projection2DElement } from "@/types/geometry";

export interface NamedPointColor {
  hex: string;
  name: string;
}

export type TangentNormalKind = "tangent" | "normal" | null;

export interface PointLegendEntry {
  canonicalId: string;
  hex: string;
  colorName: string;
  labels: string[];
  pointDisplay: string;
  tnKind: TangentNormalKind;
  description: string;
  firstStep: number;
  firstOrder: number;
}

export interface PointColorAssignment {
  canonicalId: string;
  hex: string;
  colorName: string;
  pointDisplay: string;
  tnKind: TangentNormalKind;
  description: string;
}

export interface PointColorRegistry {
  getFor2DPoint: (
    view: string,
    label: string,
    pos?: [number, number]
  ) => PointColorAssignment;
  getFor3DPoint: (
    label: string,
    pos3d?: [number, number, number],
    pointId?: string
  ) => PointColorAssignment;
  getLegendEntries: (
    activeView: "combined" | "front" | "top" | "side" | "true_shape" | "development",
    maxStep?: number,
    visibleCanonicalIds?: Set<string>
  ) => PointLegendEntry[];
  get3DLegendEntries: (visibleCanonicalIds?: Set<string>) => PointLegendEntry[];
}

export const NAMED_CAD_PALETTE: NamedPointColor[] = [
  { hex: "#DC2626", name: "Red" },
  { hex: "#2563EB", name: "Blue" },
  { hex: "#16A34A", name: "Green" },
  { hex: "#EA580C", name: "Orange" },
  { hex: "#9333EA", name: "Purple" },
  { hex: "#854D0E", name: "Brown" },
  { hex: "#DB2777", name: "Magenta" },
  { hex: "#0891B2", name: "Cyan" },
  { hex: "#166534", name: "Dark Green" },
  { hex: "#1E3A8A", name: "Dark Blue" },
  { hex: "#CA8A04", name: "Gold" },
  { hex: "#4F46E5", name: "Indigo" },
  { hex: "#0D9488", name: "Teal" },
  { hex: "#9F1239", name: "Crimson" },
  { hex: "#65A30D", name: "Olive" },
  { hex: "#C026D3", name: "Orchid" },
  { hex: "#0369A1", name: "Cobalt" },
  { hex: "#9A3412", name: "Rust" },
  { hex: "#334155", name: "Charcoal" },
  { hex: "#D97706", name: "Amber" },
  { hex: "#6D28D9", name: "Violet" },
  { hex: "#059669", name: "Emerald" },
  { hex: "#B91C1C", name: "Scarlet" },
  { hex: "#0F766E", name: "Pine" },
];

const HUE_SECTOR_NAMES: [number, string][] = [
  [18, "Vermilion"],
  [36, "Tangerine"],
  [52, "Saffron"],
  [75, "Chartreuse"],
  [115, "Lime"],
  [152, "Jade"],
  [178, "Lagoon"],
  [200, "Cerulean"],
  [224, "Azure"],
  [248, "Sapphire"],
  [272, "Amethyst"],
  [298, "Plum"],
  [328, "Fuchsia"],
  [348, "Ruby"],
  [361, "Vermilion"],
];

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "");
  return [
    parseInt(clean.slice(0, 2), 16) || 0,
    parseInt(clean.slice(2, 4), 16) || 0,
    parseInt(clean.slice(4, 6), 16) || 0,
  ];
}

function perceptualColorDistance(hexA: string, hexB: string): number {
  const [r1, g1, b1] = hexToRgb(hexA);
  const [r2, g2, b2] = hexToRgb(hexB);
  const rMean = (r1 + r2) * 0.5;
  const dr = r1 - r2;
  const dg = g1 - g2;
  const db = b1 - b2;
  return Math.sqrt(
    (2 + rMean / 256) * dr * dr + 4 * dg * dg + (2 + (255 - rMean) / 256) * db * db
  );
}

function relativeLuminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((v) => {
    const c = v / 255;
    return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function hslToHex(hDeg: number, sPct: number, lPct: number): string {
  const h = (((hDeg % 360) + 360) % 360) / 360;
  const s = Math.max(0, Math.min(100, sPct)) / 100;
  const l = Math.max(0, Math.min(100, lPct)) / 100;

  if (s === 0) {
    const v = Math.round(l * 255)
      .toString(16)
      .padStart(2, "0");
    return `#${v}${v}${v}`.toUpperCase();
  }
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;
  const hue2rgb = (t: number) => {
    let u = t;
    if (u < 0) u += 1;
    if (u > 1) u -= 1;
    if (u < 1 / 6) return p + (q - p) * 6 * u;
    if (u < 1 / 2) return q;
    if (u < 2 / 3) return p + (q - p) * (2 / 3 - u) * 6;
    return p;
  };
  const r = Math.round(hue2rgb(h + 1 / 3) * 255)
    .toString(16)
    .padStart(2, "0");
  const g = Math.round(hue2rgb(h) * 255)
    .toString(16)
    .padStart(2, "0");
  const b = Math.round(hue2rgb(h - 1 / 3) * 255)
    .toString(16)
    .padStart(2, "0");
  return `#${r}${g}${b}`.toUpperCase();
}

function allocateUniqueColor(
  slot: number,
  usedHexes: Set<string>,
  usedNames: Set<string>,
  allocatedList: string[]
): NamedPointColor {
  if (slot < NAMED_CAD_PALETTE.length) {
    const base = NAMED_CAD_PALETTE[slot];
    const hexUpper = base.hex.toUpperCase();
    if (!usedHexes.has(hexUpper) && !usedNames.has(base.name)) {
      usedHexes.add(hexUpper);
      usedNames.add(base.name);
      allocatedList.push(hexUpper);
      return { hex: hexUpper, name: base.name };
    }
  }

  let k = Math.max(0, slot - NAMED_CAD_PALETTE.length);
  const recentWindow = allocatedList.slice(-6);
  for (let attempt = 0; attempt < 400; attempt++) {
    const hue = (k * 137.50776405 + 23) % 360;
    const tier = k % 4;
    const sat = tier === 0 ? 86 : tier === 1 ? 76 : tier === 2 ? 92 : 68;
    const light = tier === 0 ? 37 : tier === 1 ? 45 : tier === 2 ? 29 : 50;
    const hex = hslToHex(hue, sat, light);
    k += 1;

    if (usedHexes.has(hex)) continue;
    // Keep high contrast against white graph paper
    if (relativeLuminance(hex) > 0.52) continue;

    // Enforce clear visual separation from neighboring recent colors and existing colors
    const minDist = attempt < 150 ? 64 : attempt < 280 ? 38 : 18;
    const tooCloseRecent = recentWindow.some((prev) => perceptualColorDistance(hex, prev) < minDist);
    const tooCloseAny = allocatedList.some((prev) => perceptualColorDistance(hex, prev) < Math.min(34, minDist * 0.65));
    if (tooCloseRecent || tooCloseAny) continue;

    let sectorName = "Tint";
    for (const [lim, label] of HUE_SECTOR_NAMES) {
      if (hue < lim) {
        sectorName = label;
        break;
      }
    }
    const tone = tier === 0 ? "Deep" : tier === 1 ? "Bright" : tier === 2 ? "Dark" : "Rich";
    let candidateName = `${tone} ${sectorName}`;
    if (usedNames.has(candidateName)) {
      candidateName = `${tone} ${sectorName} ${slot + 1}`;
    }
    let suffix = 2;
    while (usedNames.has(candidateName)) {
      candidateName = `${tone} ${sectorName} ${slot + suffix}`;
      suffix += 1;
    }
    usedHexes.add(hex);
    usedNames.add(candidateName);
    allocatedList.push(hex);
    return { hex, name: candidateName };
  }

  // Absolute fallback guaranteed unique hex & name
  let fallbackIdx = k;
  while (true) {
    const hue = (fallbackIdx * 79.13) % 360;
    const hex = hslToHex(hue, 84, 38);
    fallbackIdx += 1;
    if (!usedHexes.has(hex)) {
      let name = `Shade ${slot + 1}`;
      let s = 2;
      while (usedNames.has(name)) {
        name = `Shade ${slot + s}`;
        s += 1;
      }
      usedHexes.add(hex);
      usedNames.add(name);
      allocatedList.push(hex);
      return { hex, name };
    }
  }
}

function stripPrimes(label: string): string {
  return label.trim().replace(/['′″]+$/g, "");
}

function normalizeLabelText(label: string): string {
  return label.trim();
}

function hasDoublePrime(label: string): boolean {
  const s = label.trim();
  return s.endsWith("''") || s.endsWith("″") || s.endsWith("′′");
}

function logicalViewForPoint(view: string, label: string): string {
  // Profile/Side View projections in `planes.py` are emitted on the front sheet right of X1-Y1 with `''`
  if (view === "front" && hasDoublePrime(label)) {
    return "side";
  }
  return view;
}

function toSubscriptDigits(numStr: string): string {
  const subs = "₀₁₂₃₄₅₆₇₈₉";
  return numStr.replace(/[0-9]/g, (d) => subs[Number(d)] || d);
}

export function classifyTangentNormalKind(
  label: string,
  tnRole?: string,
  topic?: string
): TangentNormalKind {
  const clean = label.trim();
  const role = (tnRole || "").trim().toLowerCase();
  if (role === "tangent") return "tangent";
  if (role === "normal") return "normal";
  if (/^T([12₁₂])?$/i.test(clean) || /^P[_]?T$/i.test(clean)) return "tangent";
  if (/^T[2-9₀₂-₉]|^T1\d$/i.test(clean) && (topic === "conics" || topic === "curves" || topic === "intro")) {
    return "tangent";
  }
  if (/^N([12₁₂])?$/i.test(clean) || /^P[_]?N$/i.test(clean)) {
    return "normal";
  }
  if ((clean === "M" || clean === "P" || clean === "N") && (role === "contact" || topic === "curves" || topic === "conics")) {
    return "normal";
  }
  return null;
}

export function formatPointDisplay(
  labels: string[],
  tnKind?: TangentNormalKind,
  tnRole?: string
): string {
  const unique = Array.from(new Set(labels.map((l) => l.trim()).filter(Boolean)));
  if (unique.length === 0) return "Point";
  unique.sort((a, b) => {
    const pa = (a.match(/['′″]+$/)?.[0] || "").length;
    const pb = (b.match(/['′″]+$/)?.[0] || "").length;
    if (pa !== pb) return pa - pb;
    return a.localeCompare(b);
  });

  const primary = unique[0];
  const resolvedKind = tnKind ?? classifyTangentNormalKind(primary, tnRole);
  if (resolvedKind === "tangent") {
    if (primary === "T" || primary === "T1" || primary === "T₁") {
      return "T · P_T = TANGENT";
    }
    if (primary === "T2" || primary === "T₂") {
      return "T₂ · P_T₂ = TANGENT";
    }
    if (/^P[_]?T$/i.test(primary)) {
      return "P_T = TANGENT";
    }
    const m = primary.match(/^T([0-9₀-₉]+)(?:\s*\((\d+)\))?$/i);
    if (m) {
      const idx = m[1]
        .replace(/[₀₁₂₃₄₅₆₇₈₉]/g, (c) => String("₀₁₂₃₄₅₆₇₈₉".indexOf(c)));
      const suffix = m[2] ? ` (${m[2]})` : "";
      if (idx === "1") return `T${suffix} · P_T = TANGENT`;
      return `T${toSubscriptDigits(idx)}${suffix} · P_T${toSubscriptDigits(idx)} = TANGENT`;
    }
    return `${primary} · P_T = TANGENT`;
  }
  if (resolvedKind === "normal") {
    if (unique.length > 1 && unique.includes("P")) {
      const basePt = unique.find((u) => u !== "P") || primary;
      return `${basePt} / P · P_N = NORMAL`;
    }
    if (primary === "M" || primary === "P" || primary === "N") {
      return `${primary} · P_N = NORMAL`;
    }
    if (/^P[_]?N$/i.test(primary)) {
      return "P_N = NORMAL";
    }
    const m = primary.match(/^N([0-9₀-₉]+)(?:\s*\((\d+)\))?$/i);
    if (m) {
      const idx = m[1]
        .replace(/[₀₁₂₃₄₅₆₇₈₉]/g, (c) => String("₀₁₂₃₄₅₆₇₈₉".indexOf(c)));
      const suffix = m[2] ? ` (${m[2]})` : "";
      return `P_N${idx === "1" ? "" : toSubscriptDigits(idx)}${suffix} = NORMAL`;
    }
    return `${primary} · P_N = NORMAL`;
  }

  return `Point ${unique.join(" / ")}`;
}

export function describePointPurpose(params: {
  labels: string[];
  tnKind?: TangentNormalKind;
  tnRole?: string;
  pointRole?: string;
  topic?: string;
  method?: string | null;
}): string {
  const { labels, tnKind, tnRole, pointRole, topic, method } = params;
  const primary = (labels[0] || "").trim();
  const base = stripPrimes(primary);
  const methodLow = (method || "").toLowerCase();

  if (tnKind === "tangent") {
    if (topic === "intro") {
      return `Tangent endpoint ${primary === "T2" || primary === "T₂" ? "T₂" : "T"} on the common tangent line touching the circle circumference.`;
    }
    if (primary === "T2" || primary === "T₂") {
      return "Second endpoint (T₂) of the exact TANGENT line (T–T₂) perpendicular (90°) to the normal M–P–N.";
    }
    return "First endpoint (T) of the exact TANGENT line (T–T₂) perpendicular (90°) to the normal M–P–N.";
  }
  if (tnKind === "normal") {
    if (primary === "M") {
      return "First endpoint (M) along the NORMAL line (M–P–N) perpendicular (90°) to the tangent T–T₂.";
    }
    if (primary === "N") {
      return "Second endpoint (N) along the NORMAL line (M–P–N) perpendicular (90°) to the tangent T–T₂.";
    }
    if (primary === "P" || labels.includes("P")) {
      return "Middle point (P) on the curve where TANGENT (T–T₂) and NORMAL (M–P–N) intersect at 90°.";
    }
    return "Normal reference point lying along the NORMAL line (M–P–N) perpendicular (90°) to the tangent T–T₂.";
  }
  if (tnRole === "contact") {
    return "Point of tangency and normality (P) on the generated curve where TANGENT (T–T₂) and NORMAL (M–P–N) intersect at 90°.";
  }
  if (/^C[0-9₀-₉]+$/i.test(base)) {
    return "Rolling circle center position along the center locus path used to strike compass radius arcs.";
  }
  if (/^P[0-9₀-₉]+$/i.test(base)) {
    return "Generated locus / curve point obtained by exact geometric intersection at its construction division.";
  }
  if (/^F[0-9]?$/i.test(base) && topic === "conics") {
    return "Focus of the conic section defining the constant focal distance / eccentricity ratio.";
  }
  if (/^V[0-9]?$/i.test(base) && topic === "conics") {
    return "Vertex of the conic section where the principal axis meets the curve.";
  }
  if (/^D$/i.test(base) && topic === "conics") {
    return "Directrix reference intersection point along the principal axis.";
  }
  if (/^(SP|VP1|VP2|VP)$/i.test(base)) {
    return base === "SP"
      ? "Station Point (viewer eye position) from which visual rays project through the picture plane."
      : "Vanishing Point along the horizon line where parallel receding object edges converge.";
  }
  if (/^O[0-9]?$/i.test(base)) {
    return "Geometric center / origin reference point used to construct circles, axes, or symmetry.";
  }
  if (/^[0-9]{1,2}$/.test(base) && (topic === "curves" || topic === "conics" || topic === "intro")) {
    return "Equal angular or linear division point guiding construction projectors and compass arcs.";
  }
  if (pointRole === "trace") {
    return "Projection trace intersection point where the line or section meets HP or VP.";
  }
  if (pointRole === "projection_fv" || primary.endsWith("'") || primary.endsWith("′")) {
    return "Orthographic projection point representing this geometric vertex on the Vertical / Top / Side reference plane.";
  }
  if (labels.length > 1) {
    return `Same physical geometrical vertex across ${labels.length} orthographic projection views (${labels.join(", ")}).`;
  }
  if (topic === "sections") {
    return "Cut-section intersection point where the cutting plane meets a solid edge or generator.";
  }
  if (topic === "development") {
    return `Surface development corner / stretch-out boundary point (${methodLow || "true-length pattern"}).`;
  }
  return `Key geometrical vertex or construction reference point in this ${topic?.replace("_", " ") || "engineering"} drawing.`;
}

interface RawPointRecord {
  order: number;
  el: Projection2DElement;
  view: string;
  logicalView: string;
  label: string;
  tnRole?: string;
  tnKind: TangentNormalKind;
  pos: [number, number];
  step: number;
}

interface CanonicalGroup {
  canonicalId: string;
  color: NamedPointColor;
  labels: string[];
  tnKind: TangentNormalKind;
  tnRole?: string;
  pointRole?: string;
  viewsByLabel: { view: string; step: number; label: string; pos: [number, number] }[];
  anchorPos2D?: [number, number];
  anchorView2D?: string;
  has3D: boolean;
  firstStep: number;
  firstOrder: number;
}

/**
 * Assign strictly 1-to-1 unique colors across all geometrical points in a GeometrySolution.
 * - Cross-view orthographic projections of the same physical vertex (`a'`, `a`, `a''`) share ONE unique color
 *   when their stripped base names match AND their orthographic coordinates align along projection lines.
 * - Symmetric or distinct points in the same view (e.g. `P1` and `P1'` in parabola/hyperbola, or `b1'` and `b1`
 *   in rotating-line lines) NEVER falsely merge and ALWAYS receive distinct colors.
 * - Spatially distinct points sharing a raw label are disambiguated cleanly so no two different points
 *   ever share a color or repeat a legend identity.
 */
export function assignPointColours(solution: GeometrySolution | null): PointColorRegistry {
  const usedHexes = new Set<string>();
  const usedNames = new Set<string>();
  const allocatedList: string[] = [];

  if (!solution) {
    return {
      getFor2DPoint: (_v, label) => ({
        canonicalId: label || "Point",
        hex: NAMED_CAD_PALETTE[0].hex,
        colorName: NAMED_CAD_PALETTE[0].name,
        pointDisplay: formatPointDisplay([label || "?"]),
        tnKind: classifyTangentNormalKind(label || ""),
        description: "Geometrical construction point.",
      }),
      getFor3DPoint: (label) => ({
        canonicalId: label || "Point",
        hex: NAMED_CAD_PALETTE[0].hex,
        colorName: NAMED_CAD_PALETTE[0].name,
        pointDisplay: formatPointDisplay([label || "?"]),
        tnKind: classifyTangentNormalKind(label || ""),
        description: "Geometrical construction point.",
      }),
      getLegendEntries: () => [],
      get3DLegendEntries: () => [],
    };
  }

  const rawPoints: RawPointRecord[] = [];
  (solution.projections_2d || []).forEach((el, order) => {
    if (el.kind !== "point") return;
    const d = el.data as Record<string, unknown>;
    const label = normalizeLabelText(String(d.label || ""));
    const rawPos = (d.pos as number[]) || [0, 0];
    const view = el.view || "front";
    const finalLabel = label || `Pt${order + 1}`;
    const tnRole = typeof d.tn_role === "string" ? d.tn_role : undefined;
    const tnKind = classifyTangentNormalKind(finalLabel, tnRole, solution.topic);
    rawPoints.push({
      order,
      el,
      view,
      logicalView: logicalViewForPoint(view, finalLabel),
      label: finalLabel,
      tnRole,
      tnKind,
      pos: [Number(rawPos[0] || 0), Number(rawPos[1] || 0)],
      step: el.step ?? 1,
    });
  });

  // Sort chronologically by construction step & original emission order
  const ordered2D = [...rawPoints].sort((a, b) => {
    if (a.step !== b.step) return a.step - b.step;
    return a.order - b.order;
  });

  // Detect whether stripping trailing primes collides two distinct labels within the same logical view
  const logicalViewBaseLabelSet = new Map<string, Map<string, Set<string>>>();
  for (const rec of ordered2D) {
    const baseLower = stripPrimes(rec.label).toLowerCase();
    if (!logicalViewBaseLabelSet.has(rec.logicalView)) {
      logicalViewBaseLabelSet.set(rec.logicalView, new Map());
    }
    const byBase = logicalViewBaseLabelSet.get(rec.logicalView)!;
    if (!byBase.has(baseLower)) byBase.set(baseLower, new Set());
    byBase.get(baseLower)!.add(rec.label);
  }
  const nonMergeableLowerBases = new Set<string>();
  for (const byBase of logicalViewBaseLabelSet.values()) {
    for (const [baseLower, variants] of byBase.entries()) {
      if (variants.size > 1) {
        nonMergeableLowerBases.add(baseLower);
      }
    }
  }

  const groups = new Map<string, CanonicalGroup>();
  const lookupByViewLabelPos = new Map<string, string>();
  const orthoClusters = new Map<string, CanonicalGroup[]>();
  const usedDisplaySignatures = new Set<string>();
  let nextSlot = 0;

  const isOrthoMergeAligned = (grp: CanonicalGroup, rec: RawPointRecord): boolean => {
    // Never put two different logical views of the same point if same logical view is already occupied at distant pos
    for (const item of grp.viewsByLabel) {
      if (item.view === rec.view && logicalViewForPoint(item.view, item.label) === rec.logicalView) {
        if (Math.hypot(item.pos[0] - rec.pos[0], item.pos[1] - rec.pos[1]) > 0.75) {
          return false;
        }
      }
    }
    // Check orthographic projection alignment against existing members of the cluster
    for (const item of grp.viewsByLabel) {
      const itemLView = logicalViewForPoint(item.view, item.label);
      if (
        (itemLView === "front" && rec.logicalView === "top") ||
        (itemLView === "top" && rec.logicalView === "front")
      ) {
        // Front View and Top View of the same physical point share the X-projector
        if (Math.abs(item.pos[0] - rec.pos[0]) <= 0.85) {
          return true;
        }
      } else if (
        (itemLView === "front" && rec.logicalView === "side") ||
        (itemLView === "side" && rec.logicalView === "front")
      ) {
        // Front View and Side View of the same physical point share the Z-height (Y on 2D sheet)
        if (Math.abs(item.pos[1] - rec.pos[1]) <= 0.85) {
          return true;
        }
      } else if (
        (itemLView === "top" && rec.logicalView === "side") ||
        (itemLView === "side" && rec.logicalView === "top")
      ) {
        // Top View depth (+/-y_3d) aligns with Side View X (+/-y_3d) when no Front View anchor existed yet
        if (
          Math.abs(Math.abs(item.pos[1]) - Math.abs(rec.pos[0])) <= 0.85 ||
          Math.abs(Math.abs(item.pos[0]) - Math.abs(rec.pos[1])) <= 0.85
        ) {
          return true;
        }
      } else if (itemLView === rec.logicalView) {
        if (Math.hypot(item.pos[0] - rec.pos[0], item.pos[1] - rec.pos[1]) <= 0.75) {
          return true;
        }
      }
    }
    return false;
  };

  const spatialExactGroups = new Map<string, { pos: [number, number]; cid: string }[]>();

  for (const rec of ordered2D) {
    const baseLower = stripPrimes(rec.label).toLowerCase();
    const isLinesAuxPoint =
      solution.topic === "lines" && /^[a-z]\d+['′]?$/i.test(rec.label);
    const orthoEligible =
      (rec.logicalView === "front" ||
        rec.logicalView === "top" ||
        rec.logicalView === "side") &&
      !nonMergeableLowerBases.has(baseLower) &&
      !isLinesAuxPoint;

    let chosenGroup: CanonicalGroup | undefined;
    let displayLabelToAdd = rec.label;

    if (orthoEligible) {
      const clusters = orthoClusters.get(baseLower) || [];
      chosenGroup = clusters.find((g) => isOrthoMergeAligned(g, rec));
      if (!chosenGroup) {
        const suffix = clusters.length === 0 ? "" : `#${clusters.length + 1}`;
        const cid = `ortho:${baseLower}${suffix}`;
        const color = allocateUniqueColor(nextSlot++, usedHexes, usedNames, allocatedList);
        chosenGroup = {
          canonicalId: cid,
          color,
          labels: [],
          tnKind: rec.tnKind,
          tnRole: rec.tnRole,
          viewsByLabel: [],
          anchorPos2D: rec.pos,
          anchorView2D: rec.logicalView,
          has3D: false,
          firstStep: rec.step,
          firstOrder: rec.order,
        };
        groups.set(cid, chosenGroup);
        clusters.push(chosenGroup);
        orthoClusters.set(baseLower, clusters);
      }
    } else {
      const exactKey = `${rec.logicalView}::exact:${rec.label}`;
      const existingSpatial = spatialExactGroups.get(exactKey) || [];
      const matched = existingSpatial.find(
        (item) => Math.hypot(item.pos[0] - rec.pos[0], item.pos[1] - rec.pos[1]) <= 0.75
      );
      if (matched) {
        chosenGroup = groups.get(matched.cid);
      } else {
        const occ = existingSpatial.length;
        const cid = `exact:${rec.logicalView}:${rec.label}${occ === 0 ? "" : `#${occ + 1}`}`;
        if (usedDisplaySignatures.has(rec.label)) {
          displayLabelToAdd = `${rec.label} (${occ + 1})`;
        }
        const color = allocateUniqueColor(nextSlot++, usedHexes, usedNames, allocatedList);
        chosenGroup = {
          canonicalId: cid,
          color,
          labels: [],
          tnKind: rec.tnKind,
          tnRole: rec.tnRole,
          viewsByLabel: [],
          anchorPos2D: rec.pos,
          anchorView2D: rec.logicalView,
          has3D: false,
          firstStep: rec.step,
          firstOrder: rec.order,
        };
        groups.set(cid, chosenGroup);
        existingSpatial.push({ pos: rec.pos, cid });
        spatialExactGroups.set(exactKey, existingSpatial);
      }
    }

    if (!chosenGroup) continue;
    if (rec.tnKind && !chosenGroup.tnKind) chosenGroup.tnKind = rec.tnKind;
    if (rec.tnRole && !chosenGroup.tnRole) chosenGroup.tnRole = rec.tnRole;

    // Ensure no two distinct groups ever present identical label strings in the legend
    if (
      !chosenGroup.labels.includes(displayLabelToAdd) &&
      usedDisplaySignatures.has(displayLabelToAdd) &&
      !chosenGroup.labels.some((l) => l === displayLabelToAdd)
    ) {
      let tag = 2;
      while (usedDisplaySignatures.has(`${rec.label} (${tag})`)) {
        tag += 1;
      }
      displayLabelToAdd = `${rec.label} (${tag})`;
    }

    if (!chosenGroup.labels.includes(displayLabelToAdd)) {
      chosenGroup.labels.push(displayLabelToAdd);
      usedDisplaySignatures.add(displayLabelToAdd);
    }
    const midAlias =
      typeof (rec.el.data as Record<string, unknown>)?.tn_mid_label === "string"
        ? String((rec.el.data as Record<string, unknown>).tn_mid_label).trim()
        : "";
    if (midAlias && !chosenGroup.labels.includes(midAlias)) {
      chosenGroup.labels.push(midAlias);
    }
    chosenGroup.viewsByLabel.push({
      view: rec.view,
      step: rec.step,
      label: displayLabelToAdd,
      pos: rec.pos,
    });

    const posSig = `${rec.view}|${rec.label}|${rec.pos[0].toFixed(2)}|${rec.pos[1].toFixed(2)}`;
    if (!lookupByViewLabelPos.has(posSig)) {
      lookupByViewLabelPos.set(posSig, chosenGroup.canonicalId);
    }
    const labelSig = `${rec.view}|${rec.label}`;
    if (!lookupByViewLabelPos.has(labelSig)) {
      lookupByViewLabelPos.set(labelSig, chosenGroup.canonicalId);
    }
  }

  // Build 3D point color mapping matching 2D canonical groups wherever applicable
  const map3D = new Map<string, CanonicalGroup>();
  const ordered3D = [...(solution.points || [])].sort((a, b) => (a.step ?? 1) - (b.step ?? 1));
  for (const pt3 of ordered3D) {
    const lbl = normalizeLabelText(pt3.label || "");
    if (!lbl) continue;
    const key3d = `${lbl}|${pt3.position[0].toFixed(2)}|${pt3.position[1].toFixed(2)}|${pt3.position[2].toFixed(2)}`;
    if (map3D.has(key3d)) continue;

    let matched: CanonicalGroup | undefined;
    // 1. Exact label match against existing 2D group
    for (const grp of groups.values()) {
      if (grp.labels.some((l) => l === lbl)) {
        matched = grp;
        break;
      }
    }
    // 2. Match 3D vertex "A" against 2D ortho group "ortho:a" aligned along X
    if (!matched) {
      const baseLower = stripPrimes(lbl).toLowerCase();
      const clusters = orthoClusters.get(baseLower) || [];
      matched =
        clusters.find(
          (g) => !g.anchorPos2D || Math.abs(g.anchorPos2D[0] - pt3.position[0]) <= 1.2
        ) || clusters[0];
    }
    const tnRole3d = pt3.id.includes("pt_tangent")
      ? "tangent"
      : pt3.id.includes("pt_normal")
      ? "normal"
      : undefined;
    const tnKind3d = classifyTangentNormalKind(lbl, tnRole3d, solution.topic);

    // 3. Allocate a brand new unique color if no 2D match exists
    if (!matched) {
      let lbl3D = lbl;
      if (usedDisplaySignatures.has(lbl3D)) {
        let tag = 2;
        while (usedDisplaySignatures.has(`${lbl} (${tag})`)) tag += 1;
        lbl3D = `${lbl} (${tag})`;
      }
      const cid = `pt3d:${lbl}:${map3D.size}`;
      const color = allocateUniqueColor(nextSlot++, usedHexes, usedNames, allocatedList);
      matched = {
        canonicalId: cid,
        color,
        labels: [lbl3D],
        tnKind: tnKind3d,
        tnRole: tnRole3d,
        pointRole: pt3.role,
        viewsByLabel: [],
        has3D: true,
        firstStep: pt3.step ?? 1,
        firstOrder: 100000 + nextSlot,
      };
      usedDisplaySignatures.add(lbl3D);
      groups.set(cid, matched);
    } else {
      matched.has3D = true;
      matched.pointRole = pt3.role;
      if (tnKind3d && !matched.tnKind) matched.tnKind = tnKind3d;
      if (tnRole3d && !matched.tnRole) matched.tnRole = tnRole3d;
    }
    map3D.set(key3d, matched);
    if (!map3D.has(lbl)) {
      map3D.set(lbl, matched);
    }
  }

  const buildAssignment = (grp: CanonicalGroup): PointColorAssignment => ({
    canonicalId: grp.canonicalId,
    hex: grp.color.hex,
    colorName: grp.color.name,
    pointDisplay: formatPointDisplay(grp.labels, grp.tnKind, grp.tnRole),
    tnKind: grp.tnKind,
    description: describePointPurpose({
      labels: grp.labels,
      tnKind: grp.tnKind,
      tnRole: grp.tnRole,
      pointRole: grp.pointRole,
      topic: solution.topic,
      method: solution.method,
    }),
  });

  const getFor2DPoint = (
    view: string,
    label: string,
    pos?: [number, number]
  ): PointColorAssignment => {
    const clean = normalizeLabelText(label);
    let cid: string | undefined;
    if (pos) {
      cid = lookupByViewLabelPos.get(
        `${view}|${clean}|${pos[0].toFixed(2)}|${pos[1].toFixed(2)}`
      );
    }
    if (!cid) {
      cid = lookupByViewLabelPos.get(`${view}|${clean}`);
    }
    const grp = cid ? groups.get(cid) : undefined;
    if (grp) {
      return buildAssignment(grp);
    }

    const syntheticId = `syn:${view}:${clean}`;
    let synGrp = groups.get(syntheticId);
    if (!synGrp) {
      const color = allocateUniqueColor(nextSlot++, usedHexes, usedNames, allocatedList);
      const tnKind = classifyTangentNormalKind(clean, undefined, solution.topic);
      synGrp = {
        canonicalId: syntheticId,
        color,
        labels: [clean || "?"],
        tnKind,
        viewsByLabel: [{ view, step: 1, label: clean || "?", pos: pos || [0, 0] }],
        has3D: false,
        firstStep: 999,
        firstOrder: 999999 + nextSlot,
      };
      groups.set(syntheticId, synGrp);
    }
    return buildAssignment(synGrp);
  };

  const getFor3DPoint = (
    label: string,
    pos3d?: [number, number, number],
    pointId?: string
  ): PointColorAssignment => {
    const clean = normalizeLabelText(label);
    let grp: CanonicalGroup | undefined;
    if (pos3d) {
      grp = map3D.get(
        `${clean}|${pos3d[0].toFixed(2)}|${pos3d[1].toFixed(2)}|${pos3d[2].toFixed(2)}`
      );
    }
    if (!grp) {
      grp = map3D.get(clean);
    }
    if (grp) {
      return buildAssignment(grp);
    }
    if (pointId && (pointId.includes("pt_tangent") || pointId.includes("pt_normal"))) {
      const tnRole3d = pointId.includes("pt_tangent") ? "tangent" : "normal";
      const syntheticId = `syn3d:${pointId}:${clean}`;
      let synGrp = groups.get(syntheticId);
      if (!synGrp) {
        const color = allocateUniqueColor(nextSlot++, usedHexes, usedNames, allocatedList);
        synGrp = {
          canonicalId: syntheticId,
          color,
          labels: [clean || "?"],
          tnKind: tnRole3d === "tangent" ? "tangent" : "normal",
          tnRole: tnRole3d,
          viewsByLabel: [],
          has3D: true,
          firstStep: 999,
          firstOrder: 999999 + nextSlot,
        };
        groups.set(syntheticId, synGrp);
      }
      return buildAssignment(synGrp);
    }
    return getFor2DPoint("front", clean);
  };

  const getLegendEntries = (
    activeView: "combined" | "front" | "top" | "side" | "true_shape" | "development",
    maxStep?: number,
    visibleCanonicalIds?: Set<string>
  ): PointLegendEntry[] => {
    const viewAllowed = (v: string) => {
      if (activeView === "combined") return v === "front" || v === "top" || v === "side";
      return v === activeView;
    };

    const entries: PointLegendEntry[] = [];
    for (const grp of groups.values()) {
      if (grp.viewsByLabel.length === 0) continue;
      if (visibleCanonicalIds && !visibleCanonicalIds.has(grp.canonicalId)) continue;

      const visibleLabels: string[] = [];
      let minVisibleStep = Infinity;
      for (const item of grp.viewsByLabel) {
        if (!viewAllowed(item.view)) continue;
        if (!visibleCanonicalIds && typeof maxStep === "number" && item.step > maxStep) continue;
        if (!visibleLabels.includes(item.label)) {
          visibleLabels.push(item.label);
        }
        if (item.step < minVisibleStep) {
          minVisibleStep = item.step;
        }
      }
      if (visibleLabels.length === 0) continue;
      entries.push({
        canonicalId: grp.canonicalId,
        hex: grp.color.hex,
        colorName: grp.color.name,
        labels: visibleLabels,
        pointDisplay: formatPointDisplay(visibleLabels, grp.tnKind, grp.tnRole),
        tnKind: grp.tnKind,
        description: describePointPurpose({
          labels: visibleLabels,
          tnKind: grp.tnKind,
          tnRole: grp.tnRole,
          pointRole: grp.pointRole,
          topic: solution.topic,
          method: solution.method,
        }),
        firstStep: Number.isFinite(minVisibleStep) ? minVisibleStep : grp.firstStep,
        firstOrder: grp.firstOrder,
      });
    }

    entries.sort((a, b) => {
      if (a.firstStep !== b.firstStep) return a.firstStep - b.firstStep;
      return a.firstOrder - b.firstOrder;
    });
    return entries;
  };

  const get3DLegendEntries = (visibleCanonicalIds?: Set<string>): PointLegendEntry[] => {
    const entries: PointLegendEntry[] = [];
    for (const grp of groups.values()) {
      if (!grp.has3D) continue;
      if (visibleCanonicalIds && !visibleCanonicalIds.has(grp.canonicalId)) continue;
      entries.push({
        canonicalId: grp.canonicalId,
        hex: grp.color.hex,
        colorName: grp.color.name,
        labels: [...grp.labels],
        pointDisplay: formatPointDisplay(grp.labels, grp.tnKind, grp.tnRole),
        tnKind: grp.tnKind,
        description: describePointPurpose({
          labels: grp.labels,
          tnKind: grp.tnKind,
          tnRole: grp.tnRole,
          pointRole: grp.pointRole,
          topic: solution.topic,
          method: solution.method,
        }),
        firstStep: grp.firstStep,
        firstOrder: grp.firstOrder,
      });
    }
    entries.sort((a, b) => {
      if (a.firstStep !== b.firstStep) return a.firstStep - b.firstStep;
      return a.firstOrder - b.firstOrder;
    });
    return entries;
  };

  return {
    getFor2DPoint,
    getFor3DPoint,
    getLegendEntries,
    get3DLegendEntries,
  };
}

/**
 * Returns true if a canvas `kind: "text"` element should be hidden under the
 * label-free point-identification standard (suppressing all written point names,
 * station/division numbers, locus notes, and tangent/normal point labels while
 * preserving dimension/angle metrics and scale graduation labels).
 */
export function isPointTextToSuppress(
  rawText: string,
  data: Record<string, unknown>,
  topic?: string
): boolean {
  const tnRole = String(data.tn_role || "").toLowerCase();
  if (tnRole === "tangent_label" || tnRole === "normal_label" || tnRole === "tangent" || tnRole === "normal") {
    return true;
  }
  const text = rawText.trim();
  if (!text) return true;

  // Tangent / Normal point-pair labels belong outside the drawing geometry
  if (/^(tangent|normal)\b/i.test(text) || /^T\s*\(/i.test(text) || /^N\s*\(/i.test(text)) {
    return true;
  }

  // Always preserve lettering specimens & scale ruler graduations / units / R.F.
  if (topic === "scales") {
    return false;
  }
  if (/^(R\.?F\.?\s*=|LENGTH OF SCALE|SINGLE STROKE|ISOMETRIC SCALE|TRUE SCALE)/i.test(text)) {
    return false;
  }

  // Preserve pure measurement / angle readouts like "TL=70 mm", "EL=70.0", "PL=70.0", "θ=30°"
  if (/^(TL|EL|PL|θ|φ|α|β|∠)\s*=/.test(text)) {
    return false;
  }

  // Suppress XY/X1Y1 reference letters, trace names, projection plane initials, stage headers, locus notes
  if (/^(X|Y|X1|Y1|o|PP|HL|GL|H\.?T\.?|V\.?T\.?|HT|VT|C\.?G\.?|A\.?I\.?P\.?|A\.?V\.?P\.?|SP|VP1|VP2)$/i.test(text)) {
    return true;
  }
  if (
    /^(Locus of|Front View|Top View|Side View|True Shape|Stage\s+\d|Focus\s+[A-Z]|Vertex\s+[A-Z]|Cent(?:re|er)\s+[A-Z]|Directrix|Axis|Apex|Base\b)/i.test(
      text
    )
  ) {
    return true;
  }
  // Suppress multi-case header strings that mention explicit point letters like "(i) Point A..."
  if (/^\([ivx1-9a-e]+\)\s+.*\bPoint\s+[A-Za-z]/i.test(text)) {
    return true;
  }

  // Suppress single/indexed point names: "A", "P0", "C12", "a'", "b1'", "T1", "N2", "1'", "12", "a'(d')", "1(4)", "a₁'e₁'"
  if (/^[A-Za-z][0-9₀-₉]{0,2}['′″]*$/.test(text)) {
    return true;
  }
  if (/^[A-Za-z0-9₀-₉'′″]+\([A-Za-z0-9₀-₉,'′″\s]+\)$/.test(text)) {
    return true;
  }
  if (/^[0-9]{1,3}[₀-₉]?['′″]*$/.test(text)) {
    return true;
  }

  return false;
}

/**
 * Removes point-letter prefixes (e.g. "Base AB = 100 mm" -> "Base = 100 mm",
 * "AB = 70 mm" -> "70 mm", "OV = 60" -> "60", "a'b' = 50 mm" -> "50 mm")
 * while keeping actual engineering measurements intact.
 */
export function sanitizeDimensionLabel(rawLabel: string): string {
  const label = rawLabel.trim();
  if (!label) return "";

  const eqIdx = label.indexOf("=");
  if (eqIdx === -1) {
    // Strip standalone point-pair prefixes like "AB 80 mm" or "Segment AB 80 mm" while keeping "TL 70.0 mm", "Axis 65 mm"
    return label
      .replace(/\b(?:Segment|Line|Side|Edge)\s+[A-Z]{2,3}[0-9]*\b/g, (m) => m.split(/\s+/)[0])
      .replace(/^(?:[A-Z]{2,3}[0-9]*)\s+(?=\d)/, "")
      .trim();
  }

  const lhs = label.slice(0, eqIdx).trim();
  const rhs = label.slice(eqIdx + 1).trim();

  // Preserve engineering quantity symbols (L, TL, EL, PL, d, D, r, R, H, W, e, x, θ, h, 4s, πd, πD)
  if (
    /^(L|TL|EL|PL|D|R|H|W|e|h|x|θ|4s|πD|πd|R\.?F\.?|Side|Base|Height|Width|Pitch|Major|Minor|Dia|Radius|Axis|Perimeter|Overlap|Across\s+Corners)$/i.test(
      lhs
    )
  ) {
    return `${lhs} = ${rhs}`;
  }

  // Strip point pairs / prime point names like "Base AB", "Line PQ", "OV", "VC", "DF", "AB", "VF1", "a'b'", "P1P2"
  const strippedPrefixed = lhs
    .replace(/(?:^|\s)(?:[A-Z]{1,2}[0-9]*){2,}(?=\s|$)/g, "")
    .replace(/(?:^|\s)(?:[a-z][0-9₀-₉]*['′″]*){2,}(?=\s|$)/g, "")
    .replace(/(?:^|\s)(?:[A-Z][0-9]+['′″]*){2,}(?=\s|$)/g, "")
    .trim();

  if (!strippedPrefixed) {
    return rhs;
  }
  return `${strippedPrefixed} = ${rhs}`;
}

/**
 * Strips any point-letter prefixes from angle labels (e.g. "∠AOB = 60°" -> "∠60°")
 * while keeping pure angular values ("∠30°", "∠45.0°").
 */
export function sanitizeAngleLabel(rawLabel: string): string {
  const lbl = rawLabel.trim();
  if (!lbl) return "";
  const cleaned = lbl.replace(/^∠\s*[A-Za-z]{2,4}\s*=\s*/, "∠");
  return cleaned.startsWith("∠") ? cleaned : `∠${cleaned}`;
}
