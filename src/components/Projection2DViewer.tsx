"use client";

import React, { forwardRef, useMemo, useState, useEffect, useRef } from "react";
import { ZoomIn, ZoomOut, Maximize, RotateCcw } from "lucide-react";
import { GeometrySolution, Projection2DElement } from "@/types/geometry";
import { AnimationController, PlaybackController } from "@/lib/constructionTimeline";
import {
  assignPointColours,
  isPointTextToSuppress,
  PointLegendEntry,
  sanitizeAngleLabel,
  sanitizeDimensionLabel,
} from "@/lib/pointColors";

interface Projection2DViewerProps {
  solution: GeometrySolution | null;
  currentStep: number;
  isPlaying?: boolean;
  playbackSpeed?: number;
  activeView?: "combined" | "front" | "top" | "side" | "true_shape" | "development";
  showDimensions?: boolean;
  showLabels?: boolean;
  showAllPointLabels?: boolean;
  showProjectors?: boolean;
  sheetTheme?: "dark" | "white";
  fitTrigger?: string;
}

interface PlacedPointAnnotation {
  idx: number;
  origIdx: number;
  view: string;
  pos: [number, number];
  origPos: [number, number];
  labelPos: [number, number];
  label: string;
  isTangentOrNormal: boolean;
  color: string;
  canonicalId: string;
  colorName: string;
  pointDisplay: string;
  overlapTier: number;
  step: number;
  textAnchor: "start" | "end" | "middle";
  suppressInlineLabel?: boolean;
  suppressLeader?: boolean;
}

interface PointLegendBoxLayout {
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  fontSize: number;
  headerH: number;
  rowStep: number;
  padX: number;
  padY: number;
  cols: number;
  rowsPerCol: number;
  colWidth: number;
  colorNameOffset: number;
  eqOffset: number;
  pointOffset: number;
  dotRadius: number;
  entries: PointLegendEntry[];
}

interface Segment2D {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  style?: string;
}

function segmentIntersectsRect(
  seg: Segment2D,
  rxMin: number,
  ryMin: number,
  rxMax: number,
  ryMax: number
): boolean {
  const { x1, y1, x2, y2 } = seg;
  if (Math.max(x1, x2) < rxMin || Math.min(x1, x2) > rxMax) return false;
  if (Math.max(y1, y2) < ryMin || Math.min(y1, y2) > ryMax) return false;
  // Liang-Barsky segment vs AABB clip test
  const dx = x2 - x1;
  const dy = y2 - y1;
  let t0 = 0;
  let t1 = 1;
  const checks: [number, number][] = [
    [-dx, x1 - rxMin],
    [dx, rxMax - x1],
    [-dy, y1 - ryMin],
    [dy, ryMax - y1],
  ];
  for (const [p, q] of checks) {
    if (Math.abs(p) < 1e-9) {
      if (q < 0) return false;
    } else {
      const r = q / p;
      if (p < 0) {
        if (r > t1) return false;
        if (r > t0) t0 = r;
      } else {
        if (r < t0) return false;
        if (r < t1) t1 = r;
      }
    }
  }
  return t0 <= t1;
}

function normalizePointRoot(lbl: string): string {
  return lbl.replace(/['12\(\)\s]/g, "").toLowerCase();
}

interface ConstructionInfoRow {
  text: string;
  bold?: boolean;
  sectionHeader?: boolean;
}

interface ConstructionInfoBoxLayout {
  x: number;
  y: number;
  w: number;
  h: number;
  title: string;
  fontSize: number;
  headerH: number;
  rowStep: number;
  padX: number;
  padY: number;
  rows: ConstructionInfoRow[];
}

function isTangentNormalCanvasText(d: Record<string, unknown>): boolean {
  const role = String(d.tn_role || "").toLowerCase();
  if (role === "tangent" || role === "normal") return true;
  const txt = String(d.text || "").trim().toUpperCase();
  return (
    txt === "TANGENT" ||
    txt === "NORMAL" ||
    txt.startsWith("T (T") ||
    txt.startsWith("N (N")
  );
}

function fmtInfoNum(raw: unknown): string {
  if (typeof raw === "number") {
    if (!Number.isFinite(raw)) return "";
    return Number(raw.toFixed(2)).toString();
  }
  const s = String(raw ?? "").trim();
  if (!s) return "";
  if (/^-?\d+(?:\.\d+)?$/.test(s)) {
    const n = Number(s);
    if (Number.isFinite(n)) return Number(n.toFixed(2)).toString();
  }
  return s;
}

function buildConstructionInfoRows(
  solution: GeometrySolution
): { title: string; rows: ConstructionInfoRow[] } {
  const calcs = solution.calculations || [];
  const calcByLabel = new Map(calcs.map((c) => [c.label, c]));

  const lineIdRows: ConstructionInfoRow[] = [];
  const normalLine = solution.projections_2d.find(
    (el) => el.kind === "line" && String((el.data as Record<string, unknown>).tn_role || "").toLowerCase() === "normal"
  );
  const tangentLine = solution.projections_2d.find(
    (el) => el.kind === "line" && String((el.data as Record<string, unknown>).tn_role || "").toLowerCase() === "tangent"
  );
  if (normalLine || tangentLine) {
    lineIdRows.push({ text: "LINE IDENTIFICATION", sectionHeader: true, bold: true });
    if (normalLine) {
      lineIdRows.push({ text: "Dash-Dot (M\u2013P\u2013N) \u2013 NORMAL", bold: true });
    }
    if (tangentLine) {
      lineIdRows.push({ text: "Solid (T\u2013T\u2082) \u2013 TANGENT", bold: true });
    }
  }

  if (solution.topic === "scales") {
    const rfCalc = calcByLabel.get("Representative Fraction (RF)");
    const maxCalc = calcByLabel.get("Maximum Capacity");
    const readCalc = calcByLabel.get("Target Reading");
    const divCalc = calcByLabel.get("Main Divisions") || calcByLabel.get("Divisions");
    const chordTypeCalc = calcByLabel.get("Scale Type");
    const rows: ConstructionInfoRow[] = [];
    if (rfCalc || maxCalc) {
      if (solution.method) {
        rows.push({ text: `Scale: ${solution.method}`, bold: true });
      }
      if (rfCalc) {
        const rfRatioClean = rfCalc.value.replace(/\s*\([^)]+\)/, "").replace(/\s*:\s*/, "/");
        rows.push({ text: `R.F. = ${rfRatioClean}`, bold: true });
      }
      if (maxCalc) {
        rows.push({ text: `Max = ${fmtInfoNum(maxCalc.value)} ${maxCalc.unit}`.trim() });
      }
      if (readCalc) {
        rows.push({ text: `Mark = ${fmtInfoNum(readCalc.value)} ${readCalc.unit}`.trim(), bold: true });
      }
      if (divCalc && rows.length < 6) {
        rows.push({ text: `Divisions = ${fmtInfoNum(divCalc.value)}` });
      }
    } else if (chordTypeCalc) {
      rows.push({ text: "Scale: Scale of Chords", bold: true });
      rows.push({ text: "Range: 0° – 90°" });
    }
    return { title: "CONSTRUCTION DATA", rows: [...rows, ...lineIdRows] };
  }

  const segNameSuffix = "";

  const rows: ConstructionInfoRow[] = [];
  const seenKeys = new Set<string>();
  const pushRow = (key: string, label: string, valText: string, bold = false) => {
    const normKey = key.toLowerCase();
    if (!valText || seenKeys.has(normKey) || rows.length >= 7) return;
    seenKeys.add(normKey);
    rows.push({ text: `${label} = ${valText}`, bold });
  };

  const prov = solution.explanation?.parameter_provenance;
  const provKeyOrder: [string, string, string, string, boolean?][] = [
    ["diameter", "diameter", "D", "mm", true],
    ["circle_diameter", "diameter", "D", "mm", true],
    ["base_diameter", "diameter", "D", "mm", true],
    ["radius", "radius", "R", "mm", false],
    ["radius1", "radius", "R", "mm", false],
    ["rolling_radius", "radius", "R", "mm", false],
    ["radius2", "radius2", "R₂ (Directing)", "mm", false],
    ["directing_radius", "radius2", "R₂ (Directing)", "mm", false],
    ["major_axis", "major_axis", "Major Axis", "mm", true],
    ["minor_axis", "minor_axis", "Minor Axis", "mm", false],
    ["focus_directrix_dist", "focus_directrix", "Focus–Directrix", "mm", false],
    ["eccentricity", "eccentricity", "Eccentricity (e)", "", false],
    ["true_length", "length", "Length", "mm", true],
    ["length", "length", `Length${segNameSuffix}`, "mm", true],
    ["base_width", "base_width", "Base Width", "mm", false],
    ["base_size", "base_size", "Base Size", "mm", true],
    ["side", "base_size", "Side", "mm", true],
    ["size", "base_size", "Size", "mm", true],
    ["height", "height", "Height", "mm", false],
    ["axis_height", "height", "Axis Height", "mm", false],
    ["pitch", "pitch", "Pitch", "mm", false],
    ["surface_angle_deg", "incl_hp", "Inclination", "°", false],
    ["sec_angle_deg", "sec_angle", "Cutting Angle", "°", false],
    ["section_angle_deg", "sec_angle", "Cutting Angle", "°", false],
    ["incl_hp", "incl_hp", "HP Inclination", "°", false],
    ["theta_deg", "incl_hp", "HP Inclination", "°", false],
    ["alpha_deg", "incl_hp", "HP Inclination", "°", false],
    ["axis_incl_hp", "incl_hp", "Axis HP Angle", "°", false],
    ["angle_deg", "incl_hp", "Inclination", "°", false],
    ["incl_vp", "incl_vp", "VP Inclination", "°", false],
    ["phi_deg", "incl_vp", "VP Inclination", "°", false],
    ["beta_deg", "incl_vp", "VP Inclination", "°", false],
    ["hp_dist", "hp_dist", "Dist from HP", "mm", false],
    ["vp_dist", "vp_dist", "Dist from VP", "mm", false],
    ["revolutions", "revolutions", "Revolutions", "", false],
    ["turns", "revolutions", "Revolutions", "", false],
    ["divisions", "divisions", "Divisions", "", false],
    ["parts", "divisions", "Divisions", "", false],
    ["sides", "sides", "Sides", "", false],
  ];

  const formatUnitVal = (val: unknown, unit: string) => {
    const clean = fmtInfoNum(val);
    if (!clean) return "";
    if (!unit) return clean;
    return unit === "°" ? `${clean}°` : `${clean} ${unit}`;
  };

  if (prov && typeof prov === "object") {
    for (const [pKey, canonical, displayLabel, fallbackUnit, isBold] of provKeyOrder) {
      const item = prov[pKey];
      if (!item || item.value === undefined || item.value === null || item.value === "") continue;
      if (typeof item.value === "boolean") continue;
      const u = item.unit ? String(item.unit) : fallbackUnit;
      const formatted = formatUnitVal(item.value, u);
      if (formatted) {
        pushRow(canonical, displayLabel, formatted, Boolean(isBold));
      }
    }
  }

  // Supplement with core solved dimensions (never invented — sourced straight from solution.calculations)
  const calcMatches: [RegExp, string, string, boolean?][] = [
    [/diameter|base size \/ diameter/i, "diameter", "d", true],
    [/rolling circle radius|generating circle radius|base circle radius|^radius$/i, "radius", "r", false],
    [/directing circle radius/i, "radius2", "R₂ (Directing)", false],
    [/true length/i, "length", "Length", true],
    [/axis height|^height$/i, "height", "Height", false],
    [/surface inclination angle|axis inclination to hp|inclination to hp|cutting plane angle/i, "incl_hp", "Inclination", false],
    [/inclination to vp/i, "incl_vp", "VP Inclination", false],
    [/base tangent length|total centre displacement|unwound string length/i, "distance_travelled", "Distance Travelled", false],
    [/pitch/i, "pitch", "Pitch", false],
    [/eccentricity/i, "eccentricity", "Eccentricity", false],
    [/divisions/i, "divisions", "Divisions", false],
  ];

  for (const [rx, canonical, displayLabel, isBold] of calcMatches) {
    if (seenKeys.has(canonical) || rows.length >= 7) continue;
    const found = calcs.find((c) => rx.test(c.label));
    if (!found) continue;
    const clean = fmtInfoNum(found.value);
    if (!clean) continue;
    const u = found.unit && found.unit !== "parts" && found.unit !== "per arch" ? found.unit.trim() : "";
    const formatted = u === "°" ? `${clean}°` : u ? `${clean} ${u}` : clean;
    pushRow(canonical, displayLabel, formatted, Boolean(isBold));
  }

  // Fallback for calculations-rich topics (e.g. direct API calls without parameter_provenance)
  if (rows.length < 3) {
    for (const c of calcs) {
      if (rows.length >= 6) break;
      const clean = fmtInfoNum(c.value);
      if (!clean || clean.length > 26 || c.label.toLowerCase().includes("law")) continue;
      const shortLbl = c.label.replace(/\s*\([^)]*\)/g, "").trim();
      const u = c.unit && c.unit !== "parts" ? c.unit.trim() : "";
      const formatted = u === "°" ? `${clean}°` : u ? `${clean} ${u}` : clean;
      pushRow(`calc_${shortLbl}`, shortLbl, formatted, rows.length === 0);
    }
  }

  if (rows.length === 0 && solution.method) {
    rows.push({ text: `Method = ${solution.method}`, bold: true });
  }

  return { title: "CONSTRUCTION DATA", rows: [...rows, ...lineIdRows] };
}

/**
 * Resolve crisp engineering drawing colors on a pure white (#FFFFFF) sheet.
 * Defaults to strict black-and-white technical CAD ink ("bw"), with an optional
 * "color" view mode for multi-plane color distinction.
 */
function resolveWhite2DColor(
  rawColor?: string,
  style?: string,
  view?: string,
  inkMode: "bw" | "color" = "color"
): string {
  if (inkMode === "bw") {
    if (style === "projector") return "#64748B";
    if (style === "construction") return "#475569";
    if (style === "dash_dot") return "#334155";
    if (style === "dashed") return "#1E293B";
    if (style === "section_plane") return "#0F172A";
    if (style === "solid") return "#0F172A";
    if (rawColor) {
      const low = rawColor.toLowerCase();
      if (low === "#94a3b8" || low === "#64748b") return "#475569";
      if (low === "#475569" || low === "#334155") return "#334155";
    }
    return "#0F172A";
  }

  // Learning Color Mode (Part 5 exact semantic standard)
  if (style === "construction") return "#DC2626"; // Red -> main construction lines
  if (style === "projector") return "#2563EB"; // Blue -> projection lines
  if (style === "locus") return "#059669"; // Green -> auxiliary / locus lines
  if (style === "dashed" || style === "dash_dot") return "#64748B"; // Grey -> hidden & reference lines
  if (style === "section_plane") return "#DC2626"; // Red -> cutting / construction plane

  if (rawColor) {
    const low = rawColor.toLowerCase();
    const paletteMap: Record<string, string> = {
      "#f8fafc": "#0F172A", // Black -> final visible outlines
      "#e2e8f0": "#0F172A",
      "#cbd5e1": "#0F172A",
      "#0f172a": "#0F172A",
      "#38bdf8": "#0F172A", // Final object outlines render crisp Black on white sheet
      "#0ea5e9": "#0F172A",
      "#94a3b8": "#64748B", // Grey -> reference
      "#64748b": "#64748B",
      "#475569": "#64748B",
      "#334155": "#64748B",
      "#fbbf24": "#EA580C", // Orange -> dimensions / center callouts
      "#fcd34d": "#EA580C",
      "#fb923c": "#EA580C",
      "#d97706": "#EA580C",
      "#b45309": "#EA580C",
      "#ea580c": "#EA580C",
      "#34d399": "#059669", // Green -> auxiliary lines & points
      "#10b981": "#059669",
      "#059669": "#059669",
      "#047857": "#059669",
      "#a78bfa": "#7C3AED", // Purple -> angular measurements & arcs
      "#7c3aed": "#7C3AED",
      "#6d28d9": "#7C3AED",
      "#f43f5e": "#DC2626", // Red -> main construction lines
      "#dc2626": "#DC2626",
      "#2563eb": "#2563EB", // Blue -> projection lines
      "#1d4ed8": "#2563EB",
      "#0891b2": "#0891B2", // Cyan -> active construction step
    };
    if (paletteMap[low]) return paletteMap[low];
    return rawColor;
  }

  if (style === "solid") return "#0F172A";
  if (view === "front" || view === "top" || view === "side") return "#2563EB";
  return "#0F172A";
}

export const Projection2DViewer = React.memo(
  forwardRef<SVGSVGElement, Projection2DViewerProps>(function Projection2DViewer(
    {
      solution,
      currentStep,
      isPlaying = false,
      playbackSpeed = 1,
      activeView = "combined",
      showDimensions = true,
      showLabels = true,
      showAllPointLabels = false,
      showProjectors = true,
      fitTrigger,
    },
    ref
  ) {
    const [zoom, setZoom] = useState(1);
    const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
    const [inkMode, setInkMode] = useState<"bw" | "color">("color");
    const [examSheet, setExamSheet] = useState<boolean>(false);
    const [showGrid, setShowGrid] = useState<boolean>(true);
    const [showConstruction, setShowConstruction] = useState<boolean>(true);
    const [showAuxiliary, setShowAuxiliary] = useState<boolean>(true);
    const [selectedPoint, setSelectedPoint] = useState<{
      label: string;
      root: string;
      view: string;
      coords: [number, number];
      color?: string;
      colorName?: string;
      pointDisplay?: string;
      canonicalId?: string;
    } | null>(null);

    const containerRef = useRef<HTMLDivElement | null>(null);
    const activePointersRef = useRef<Map<number, { x: number; y: number }>>(new Map());
    const pinchStartDistRef = useRef<number | null>(null);
    const pinchStartZoomRef = useRef<number>(1);
    const draggingRef = useRef<{
      active: boolean;
      startX: number;
      startY: number;
      origPanX: number;
      origPanY: number;
    }>({
      active: false,
      startX: 0,
      startY: 0,
      origPanX: 0,
      origPanY: 0,
    });

    const [animEpoch, setAnimEpoch] = useState(0);
    const prevStepRef = useRef<number>(currentStep);

    useEffect(() => {
      if (currentStep < prevStepRef.current) {
        setAnimEpoch((e) => e + 1);
      }
      prevStepRef.current = currentStep;
    }, [currentStep]);

    // Auto fit-to-view whenever solution, activeView, or mode trigger changes
    useEffect(() => {
      setZoom(1);
      setPan({ x: 0, y: 0 });
      setSelectedPoint(null);
    }, [solution, activeView, fitTrigger]);

    // Native non-passive wheel listener: zoom ONLY inside 2D workspace, never scroll webpage
    useEffect(() => {
      const el = containerRef.current;
      if (!el) return;
    const onNativeWheel = (e: WheelEvent) => {
        e.preventDefault();
        e.stopPropagation();
        const factor = e.deltaY < 0 ? 1.14 : 0.88;
        setZoom((z) => Math.min(8, Math.max(0.25, Number((z * factor).toFixed(3)))));
      };
      el.addEventListener("wheel", onNativeWheel, { passive: false });
      return () => {
        el.removeEventListener("wheel", onNativeWheel);
      };
    }, []);

    const isOrthographicTopic = useMemo(() => {
      if (!solution) return false;
      return (
        !["scales", "conics", "curves", "intro"].includes(solution.topic) ||
        (solution.topic === "curves" && solution.title.toLowerCase().includes("helix"))
      );
    }, [solution]);

    const showXY =
      isOrthographicTopic &&
      (activeView === "combined" || activeView === "front" || activeView === "top");

    const {
      sheetFrame,
      baseBox,
      hasSide,
      sideOffsetX,
      nonPointElements,
      placedAnnotations,
      placedTexts,
      stepAnimMap,
      stepAnimTotal,
      elOrigIdx,
      animFrameState,
      symScale,
      infoBoxData,
      legendBoxData,
    } = useMemo(() => {
      const computedAnimState = AnimationController.computeFrameState(solution, currentStep);
      if (!solution) {
        const defaultFrame = { x: -115, y: -115, w: 230, h: 230 };
        return {
          sheetFrame: defaultFrame,
          baseBox: { x: -120, y: -120, w: 240, h: 240 },
          hasSide: false,
          sideOffsetX: 110,
          nonPointElements: [] as Projection2DElement[],
          placedAnnotations: [] as PlacedPointAnnotation[],
          placedTexts: new Map<Projection2DElement, [number, number]>(),
          stepAnimMap: new Map<number, number>(),
          stepAnimTotal: 0,
          elOrigIdx: new Map<Projection2DElement, number>(),
          animFrameState: computedAnimState,
          symScale: 1,
          infoBoxData: null as ConstructionInfoBoxLayout | null,
          legendBoxData: null as PointLegendBoxLayout | null,
        };
      }

        const pointColorRegistry = assignPointColours(solution);
        const origIdxMap = new Map<Projection2DElement, number>();
        solution.projections_2d.forEach((el, idx) => origIdxMap.set(el, idx));

        const allInView = solution.projections_2d.filter((el) => {
          if (activeView === "combined") {
            return el.view === "front" || el.view === "top" || el.view === "side";
          }
          return el.view === activeView;
        });

        let fvMaxX = 40;
        let svMinX = 0;
        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.view === "front" || el.view === "top") {
            if (el.kind === "line") {
              fvMaxX = Math.max(fvMaxX, (d.start as number[])[0], (d.end as number[])[0]);
            } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
              for (const p of d.points as number[][]) fvMaxX = Math.max(fvMaxX, p[0]);
            } else if (el.kind === "point") {
              fvMaxX = Math.max(fvMaxX, (d.pos as number[])[0]);
            }
          } else if (el.view === "side") {
            if (el.kind === "line") {
              svMinX = Math.min(svMinX, (d.start as number[])[0], (d.end as number[])[0]);
            } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
              for (const p of d.points as number[][]) svMinX = Math.min(svMinX, p[0]);
            }
          }
        }

        const computedSideOffsetX = fvMaxX + Math.abs(svMinX) + 52;
        const sideExists = allInView.some((e) => e.view === "side");

        const mapPt = (pt: number[], view: string): [number, number] => {
          const xShift = activeView === "combined" && view === "side" ? computedSideOffsetX : 0;
          return [pt[0] + xShift, -pt[1]];
        };

        const viewStats: Record<
          string,
          { minX: number; maxX: number; minY: number; maxY: number; cx: number; cy: number }
        > = {};
        const obstacleSegments: Segment2D[] = [];
        let overallGeomMinX = Infinity;
        let overallGeomMaxX = -Infinity;
        let overallGeomMinY = Infinity;
        let overallGeomMaxY = -Infinity;

        const expandGeom = (x: number, y: number) => {
          if (x < overallGeomMinX) overallGeomMinX = x;
          if (x > overallGeomMaxX) overallGeomMaxX = x;
          if (y < overallGeomMinY) overallGeomMinY = y;
          if (y > overallGeomMaxY) overallGeomMaxY = y;
        };

        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.kind === "line") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            obstacleSegments.push({ x1: s[0], y1: s[1], x2: e[0], y2: e[1], style: d.style as string });
            expandGeom(s[0], s[1]);
            expandGeom(e[0], e[1]);
          } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
            const pts = (d.points as number[][]).map((p) => mapPt(p, el.view));
            for (let i = 0; i < pts.length; i++) {
              const p1 = pts[i];
              const p2 = pts[(i + 1) % pts.length];
              obstacleSegments.push({ x1: p1[0], y1: p1[1], x2: p2[0], y2: p2[1], style: "solid" });
              expandGeom(p1[0], p1[1]);
            }
          } else if (el.kind === "point") {
            const mp = mapPt(d.pos as number[], el.view);
            expandGeom(mp[0], mp[1]);
          } else if (el.kind === "dimension") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            const offset = (d.offset as number) || 14;
            const dx = e[0] - s[0];
            const dy = e[1] - s[1];
            const len = Math.hypot(dx, dy) || 1;
            const nx = (-dy / len) * (offset >= 0 ? 1 : -1);
            const ny = (dx / len) * (offset >= 0 ? 1 : -1);
            const absOff = Math.abs(offset);
            const s2: [number, number] = [s[0] + nx * absOff, s[1] + ny * absOff];
            const e2: [number, number] = [e[0] + nx * absOff, e[1] + ny * absOff];
            obstacleSegments.push({ x1: s[0], y1: s[1], x2: s2[0], y2: s2[1], style: "dimension" });
            obstacleSegments.push({ x1: e[0], y1: e[1], x2: e2[0], y2: e2[1], style: "dimension" });
            obstacleSegments.push({ x1: s2[0], y1: s2[1], x2: e2[0], y2: e2[1], style: "dimension" });
            expandGeom(s2[0] - 8, s2[1] - 8);
            expandGeom(s2[0] + 8, s2[1] + 8);
            expandGeom(e2[0] - 8, e2[1] - 8);
            expandGeom(e2[0] + 8, e2[1] + 8);
          } else if (el.kind === "angle") {
            const v = mapPt((d.vertex as number[]) || [0, 0], el.view);
            const r = Number(d.radius || 14);
            const sDeg = Number(d.startDeg ?? 0);
            const eDeg = Number(d.endDeg ?? 0);
            const segs = 6;
            for (let k = 0; k < segs; k++) {
              const a1 = ((sDeg + ((eDeg - sDeg) * k) / segs) * Math.PI) / 180;
              const a2 = ((sDeg + ((eDeg - sDeg) * (k + 1)) / segs) * Math.PI) / 180;
              const x1 = v[0] + r * Math.cos(a1);
              const y1 = v[1] - r * Math.sin(a1);
              const x2 = v[0] + r * Math.cos(a2);
              const y2 = v[1] - r * Math.sin(a2);
              obstacleSegments.push({ x1, y1, x2, y2, style: "construction" });
              expandGeom(x1, y1);
              expandGeom(x2, y2);
            }
          }
        }

        if (!Number.isFinite(overallGeomMinX)) {
          overallGeomMinX = -40;
          overallGeomMaxX = 40;
          overallGeomMinY = -40;
          overallGeomMaxY = 40;
        }
        if (showXY) {
          obstacleSegments.push({
            x1: overallGeomMinX - 40,
            y1: 0,
            x2: overallGeomMaxX + 40,
            y2: 0,
            style: "xy",
          });
        }

        const estSpanX = Math.max(40, overallGeomMaxX - overallGeomMinX);
        const estSheetW = Math.max(
          320,
          Math.max(estSpanX * 1.45, (solution.bounds_mm || 110) * 1.8)
        );
        const symS = Number(Math.max(1, Math.min(20, estSheetW / 340)).toFixed(3));

        for (const v of ["front", "top", "side", "true_shape", "development"]) {
          const pts: [number, number][] = [];
          for (const el of allInView) {
            if (el.view !== v) continue;
            const d = el.data as Record<string, unknown>;
            if (el.kind === "line") {
              pts.push(mapPt(d.start as number[], v), mapPt(d.end as number[], v));
            } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
              for (const p of d.points as number[][]) pts.push(mapPt(p, v));
            } else if (el.kind === "point") {
              pts.push(mapPt(d.pos as number[], v));
            }
          }
          if (pts.length > 0) {
            const xs = pts.map((p) => p[0]);
            const ys = pts.map((p) => p[1]);
            const vMinX = Math.min(...xs);
            const vMaxX = Math.max(...xs);
            const vMinY = Math.min(...ys);
            const vMaxY = Math.max(...ys);
            viewStats[v] = {
              minX: vMinX,
              maxX: vMaxX,
              minY: vMinY,
              maxY: vMaxY,
              cx: (vMinX + vMaxX) / 2,
              cy: (vMinY + vMaxY) / 2,
            };
          }
        }

        const placedBoxes: { x: number; y: number; w: number; h: number }[] = [];
        const annotations: PlacedPointAnnotation[] = [];
        const placedTexts = new Map<Projection2DElement, [number, number]>();
        const deferTextEls: {
          el: Projection2DElement;
          tp: [number, number];
          txt: string;
          bw: number;
          bh: number;
          anchor: string;
          localShiftMax?: number;
        }[] = [];

        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.kind === "text") {
            const txt = (d.text as string) || "";
            if (isTangentNormalCanvasText(d) || isPointTextToSuppress(txt, d, solution.topic)) continue;
            const tp = mapPt(d.pos as number[], el.view);
            const fullW = Math.max(8 * symS, txt.length * 2.55 * symS);
            const anchor = (d.textAnchor as string) || "middle";
            const localShiftMax =
              typeof d.localShiftMax === "number" ? d.localShiftMax : undefined;
            const boxX =
              anchor === "start" ? tp[0] + fullW / 2 : anchor === "end" ? tp[0] - fullW / 2 : tp[0];
            const isFixedAnchor =
              Boolean(d.fixedPosition) ||
              (el.view as string) === "reference" ||
              solution.topic === "scales";
            if (isFixedAnchor) {
              placedTexts.set(el, tp);
              placedBoxes.push({ x: boxX, y: tp[1], w: fullW, h: 5.5 * symS });
            } else {
              deferTextEls.push({ el, tp, txt, bw: fullW, bh: 5.8 * symS, anchor, localShiftMax });
            }
          } else if (el.kind === "dimension") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            const offset = (d.offset as number) || 14;
            const dx = e[0] - s[0];
            const dy = e[1] - s[1];
            const len = Math.hypot(dx, dy) || 1;
            const nx = (-dy / len) * (offset >= 0 ? 1 : -1);
            const ny = (dx / len) * (offset >= 0 ? 1 : -1);
            const absOff = Math.abs(offset);
            const s2x = s[0] + nx * absOff;
            const e2x = e[0] + nx * absOff;
            const mx = (s2x + e2x) / 2;
            const my = (s[1] + e[1]) / 2 + ny * absOff;
            const dimLbl = sanitizeDimensionLabel((d.label as string) || "");
            const dimW = Math.max(15 * symS, dimLbl.length * 2.65 * symS);
            const isVerticalDim = Math.abs(s2x - e2x) < Math.abs(e[1] - s[1]) * 0.45;
            if (isVerticalDim) {
              const dimSide = s2x <= s[0] ? -1 : 1;
              placedBoxes.push({
                x: mx + dimSide * (2.0 * symS + dimW * 0.5),
                y: my,
                w: dimW,
                h: 6.5 * symS,
              });
            } else {
              placedBoxes.push({ x: mx, y: my - 2.3 * symS, w: dimW, h: 6.8 * symS });
            }
          } else if (el.kind === "angle") {
            const v = mapPt((d.vertex as number[]) || [0, 0], el.view);
            const r = Number(d.radius || 14);
            const sDeg = Number(d.startDeg ?? 0);
            const eDeg = Number(d.endDeg ?? 0);
            const rawLbl = String(d.label || "").trim();
            const angLbl = rawLbl ? sanitizeAngleLabel(rawLbl) : "";
            const midRad = ((sDeg + (eDeg - sDeg) * 0.5) * Math.PI) / 180;
            const rLbl = r + 3.8 * symS;
            const lx = v[0] + rLbl * Math.cos(midRad);
            const ly = v[1] - rLbl * Math.sin(midRad);
            const angW = Math.max(9 * symS, angLbl.length * 2.4 * symS);
            const cCos = Math.cos(midRad);
            const boxX = cCos > 0.35 ? lx + angW * 0.5 : cCos < -0.35 ? lx - angW * 0.5 : lx;
            if (angLbl) {
              placedBoxes.push({ x: boxX, y: ly, w: angW, h: 5.0 * symS });
            }
          }
        }

        const collides = (
          bx: number,
          by: number,
          bw: number,
          bh: number,
          view: string,
          requireOutside = false,
          checkSegments = false,
          targetPt?: [number, number]
        ) => {
          if (showXY && (view === "front" || view === "top") && by - bh / 2 < 4.5 * symS && by + bh / 2 > -4.5 * symS) {
            return true;
          }
          if (requireOutside && solution.topic !== "scales") {
            const vs = viewStats[view];
            if (vs && bx > vs.minX + 1.5 * symS && bx < vs.maxX - 1.5 * symS && by > vs.minY + 1.5 * symS && by < vs.maxY - 1.5 * symS) {
              return true;
            }
          }
          for (const ob of placedBoxes) {
            if (
              Math.abs(bx - ob.x) * 2 < bw + ob.w + 3.0 * symS &&
              Math.abs(by - ob.y) * 2 < bh + ob.h + 2.6 * symS
            ) {
              return true;
            }
          }
          if (checkSegments) {
            const pad = 1.6 * symS;
            const rxMin = bx - bw / 2 - pad;
            const rxMax = bx + bw / 2 + pad;
            const ryMin = by - bh / 2 - pad;
            const ryMax = by + bh / 2 + pad;
            for (const seg of obstacleSegments) {
              if (segmentIntersectsRect(seg, rxMin, ryMin, rxMax, ryMax)) {
                return true;
              }
            }
            if (targetPt) {
              const leaderSeg: Segment2D = { x1: bx, y1: by, x2: targetPt[0], y2: targetPt[1] };
              for (const ob of placedBoxes) {
                if (
                  segmentIntersectsRect(
                    leaderSeg,
                    ob.x - ob.w / 2,
                    ob.y - ob.h / 2,
                    ob.x + ob.w / 2,
                    ob.y + ob.h / 2
                  )
                ) {
                  return true;
                }
              }
            }
          }
          return false;
        };

        const pointEls = allInView.filter((el) => el.kind === "point");
        // Reserve vertex dot footprints first so neighboring labels never cover points
        for (const ptEl of pointEls) {
          const pd = ptEl.data as Record<string, unknown>;
          const pMapped = mapPt(pd.pos as number[], ptEl.view);
          placedBoxes.push({ x: pMapped[0], y: pMapped[1], w: 3.4 * symS, h: 3.4 * symS });
        }

        const tnLineDirs: { kind: "tangent" | "normal"; start: [number, number]; end: [number, number]; ux: number; uy: number }[] = [];
        for (const el of allInView) {
          if (el.kind !== "line") continue;
          const ld = el.data as Record<string, unknown>;
          const role = String(ld.tn_role || "").toLowerCase();
          if (role !== "tangent" && role !== "normal") continue;
          const s = mapPt(ld.start as number[], el.view);
          const e = mapPt(ld.end as number[], el.view);
          const len = Math.hypot(e[0] - s[0], e[1] - s[1]) || 1;
          tnLineDirs.push({ kind: role, start: s, end: e, ux: (e[0] - s[0]) / len, uy: (e[1] - s[1]) / len });
        }

        interface PointLabelTask {
          annIdx: number;
          origIdx: number;
          view: string;
          pos: [number, number];
          lbl: string;
          isTN: boolean;
          priority: number;
          offsets: [number, number][];
        }
        const pointLabelTasks: PointLabelTask[] = [];
        const baseRadialShifts: [number, number][] = [
          [0, -4.8],
          [0, 5.0],
          [5.0, -3.8],
          [-5.0, -3.8],
          [5.0, 4.0],
          [-5.0, 4.0],
          [7.2, 0],
          [-7.2, 0],
          [8.6, -6.4],
          [-8.6, -6.4],
          [8.6, 6.4],
          [-8.6, 6.4],
          [0, -9.2],
          [0, 9.2],
          [12.0, -4.8],
          [-12.0, -4.8],
          [12.0, 4.8],
          [-12.0, 4.8],
          [15.0, -9.8],
          [-15.0, -9.8],
          [15.0, 9.8],
          [-15.0, 9.8],
        ];

        const frameStateForCallouts = AnimationController.computeFrameState(solution, currentStep);

        pointEls.forEach((el, idx) => {
          const d = el.data as Record<string, unknown>;
          const orig = d.pos as number[];
          const pos = mapPt(orig, el.view);
          const rawLabel = String(d.label || "").trim();
          const label = rawLabel === "T1" ? "T" : rawLabel === "T2" ? "T\u2082" : rawLabel;
          const tnRole = typeof d.tn_role === "string" ? d.tn_role.toLowerCase() : "";
          const tnMidLabel = typeof d.tn_mid_label === "string" ? d.tn_mid_label.trim() : "";
          const isTangentEnd = tnRole === "tangent" && (label === "T" || label === "T\u2082");
          const isNormalTriad = (tnRole === "normal" && (label === "M" || label === "P" || label === "N")) || tnMidLabel === "P";
          const isTN = isTangentEnd || isNormalTriad;
          const displayLabel = isNormalTriad
            ? (!showAllPointLabels ? (tnMidLabel === "P" ? "P" : label) : (tnMidLabel === "P" && label !== "P" ? `${label} (P)` : label))
            : label;
          const shouldShowLabel = Boolean(displayLabel && (isTN || showAllPointLabels));
          const assigned = pointColorRegistry.getFor2DPoint(el.view, rawLabel, [orig[0], orig[1]]);

          const annIdx = annotations.length;
          annotations.push({
            idx,
            origIdx: origIdxMap.get(el) ?? -1,
            view: el.view,
            pos,
            origPos: [orig[0], orig[1]],
            labelPos: pos,
            label: displayLabel || label,
            isTangentOrNormal: isTN,
            color: assigned.hex,
            canonicalId: assigned.canonicalId,
            colorName: assigned.colorName,
            pointDisplay: assigned.pointDisplay,
            overlapTier: 0,
            step: el.step,
            textAnchor: "middle",
            suppressInlineLabel: !shouldShowLabel,
            suppressLeader: true,
          });

          if (shouldShowLabel && frameStateForCallouts.visibleElementIndices.has(origIdxMap.get(el) ?? -1)) {
            let customOffsets = baseRadialShifts;
            if (isTN) {
              const ln = tnLineDirs.find((item) => item.kind === (isTangentEnd ? "tangent" : "normal"));
              if (ln) {
                const { ux, uy } = ln;
                const nx = -uy;
                const ny = ux;
                const isStartPt = Math.hypot(pos[0] - ln.start[0], pos[1] - ln.start[1]) < 1.2;
                const isEndPt = Math.hypot(pos[0] - ln.end[0], pos[1] - ln.end[1]) < 1.2;
                if (isStartPt || isEndPt) {
                  const sgn = isEndPt ? 1 : -1;
                  customOffsets = [
                    [sgn * ux * 4.8 + nx * 3.2, sgn * uy * 4.8 + ny * 3.2],
                    [sgn * ux * 4.8 - nx * 3.2, sgn * uy * 4.8 - ny * 3.2],
                    [nx * 5.2, ny * 5.2],
                    [-nx * 5.2, -ny * 5.2],
                    [sgn * ux * 6.4, sgn * uy * 6.4],
                    ...baseRadialShifts,
                  ];
                } else {
                  customOffsets = [
                    [(ux + nx) * 4.2, (uy + ny) * 4.2],
                    [(ux - nx) * 4.2, (uy - ny) * 4.2],
                    [(-ux + nx) * 4.2, (-uy + ny) * 4.2],
                    [(-ux - nx) * 4.2, (-uy - ny) * 4.2],
                    ...baseRadialShifts,
                  ];
                }
              }
            }
            pointLabelTasks.push({
              annIdx,
              origIdx: origIdxMap.get(el) ?? -1,
              view: el.view,
              pos,
              lbl: displayLabel,
              isTN,
              priority: isTN ? 0 : 1,
              offsets: customOffsets,
            });
          }
        });

        pointLabelTasks.sort((a, b) => a.priority - b.priority);
        for (const task of pointLabelTasks) {
          const fontSz = (task.isTN ? 2.85 : 2.35) * symS;
          const lblW = Math.max(4.4 * symS, task.lbl.length * fontSz * 0.68);
          const lblH = Math.max(4.0 * symS, fontSz * 1.45);
          let chosen: [number, number] | null = null;
          for (const checkSeg of [true, false]) {
            for (const [dxBase, dyBase] of task.offsets) {
              const candX = task.pos[0] + dxBase * symS;
              const candY = task.pos[1] + dyBase * symS;
              if (!collides(candX, candY, lblW, lblH, task.view, false, checkSeg, checkSeg ? task.pos : undefined)) {
                chosen = [candX, candY];
                break;
              }
            }
            if (chosen) break;
          }
          if (!chosen) {
            chosen = [task.pos[0] + 5.2 * symS, task.pos[1] - 4.8 * symS];
          }
          annotations[task.annIdx].labelPos = chosen;
          annotations[task.annIdx].suppressLeader = Math.hypot(chosen[0] - task.pos[0], chosen[1] - task.pos[1]) < 3.0 * symS;
          placedBoxes.push({ x: chosen[0], y: chosen[1], w: lblW, h: lblH });
        }

        // Resolve collisions among deferred canvas text labels (e.g., TL vs alpha/beta/theta/phi)
        // so neighboring angle/length/view annotations never overlap one another or dimension lines.
        const localTextShifts: [number, number][] = [
          [0, 0],
          [0, -3.2],
          [0, 3.2],
          [3.2, 0],
          [-3.2, 0],
          [3.2, -3.2],
          [-3.2, -3.2],
          [3.2, 3.2],
          [-3.2, 3.2],
          [0, -4.8],
          [0, 4.8],
        ];
        const textShiftOffsets: [number, number][] = [
          [0, 0],
          [0, 6.2],
          [0, -6.2],
          [0, 10.5],
          [0, -10.5],
          [12, 0],
          [-12, 0],
          [10, 6.5],
          [-10, 6.5],
          [10, -6.5],
          [-10, -6.5],
          [0, 15.5],
          [0, -15.5],
          [18, 6.5],
          [-18, 6.5],
          [18, -6.5],
          [-18, -6.5],
          [0, 21.0],
          [0, -21.0],
          [24, 9.5],
          [-24, 9.5],
          [24, -9.5],
          [-24, -9.5],
          [0, 26.0],
          [0, -26.0],
        ];
        for (const item of deferTextEls) {
          const { el, tp, bw, bh, anchor, localShiftMax } = item;
          const anchorOffsetX = anchor === "start" ? bw / 2 : anchor === "end" ? -bw / 2 : 0;
          const activeShifts = localShiftMax !== undefined
            ? localTextShifts.filter(([dx, dy]) => Math.hypot(dx, dy) <= localShiftMax + 0.05)
            : textShiftOffsets;
          const activeBw = localShiftMax !== undefined ? Math.max(4.4 * symS, item.txt.length * 2.1 * symS) : bw;
          const activeBh = localShiftMax !== undefined ? 4.2 * symS : bh;
          let chosenPos: [number, number] = [tp[0], tp[1]];
          let resolved = false;
          for (const checkSeg of [true, false]) {
            for (const [dxBase, dyBase] of activeShifts) {
              const candPos: [number, number] = [tp[0] + dxBase * symS, tp[1] + dyBase * symS];
              const boxX = candPos[0] + anchorOffsetX;
              const boxY = candPos[1];
              const checkView = !showXY || Math.abs(tp[1]) < 5.5 * symS ? "reference" : el.view;
              if (!collides(boxX, boxY, activeBw, activeBh, checkView, false, checkSeg)) {
                chosenPos = candPos;
                resolved = true;
                break;
              }
            }
            if (resolved) break;
          }
          if (!resolved) {
            let fy = tp[1] + (deferTextEls.indexOf(item) % 2 === 0 ? 7.5 * symS : -7.5 * symS);
            if (localShiftMax !== undefined) {
              fy = tp[1];
            } else if (showXY && (el.view === "front" || el.view === "top") && Math.abs(fy) < 6.0 * symS) {
              fy = tp[1] < 0 ? Math.min(tp[1] - 6.5 * symS, -6.8 * symS) : Math.max(tp[1] + 6.5 * symS, 6.8 * symS);
            }
            chosenPos = [tp[0], fy];
          }
          placedTexts.set(el, chosenPos);
          placedBoxes.push({ x: chosenPos[0] + anchorOffsetX, y: chosenPos[1], w: activeBw, h: activeBh });
        }

        // Compute exact bounding box + element AABBs over ALL rendered geometry + labels + dimension offsets
        let minX = Infinity;
        let maxX = -Infinity;
        let minY = Infinity;
        let maxY = -Infinity;

        const geomBoxes: { x1: number; y1: number; x2: number; y2: number }[] = [];
        const addGeomBox = (x1: number, y1: number, x2: number, y2: number) => {
          const ax1 = Math.min(x1, x2);
          const ay1 = Math.min(y1, y2);
          const ax2 = Math.max(x1, x2);
          const ay2 = Math.max(y1, y2);
          geomBoxes.push({ x1: ax1, y1: ay1, x2: ax2, y2: ay2 });
        };

        const expand = (x: number, y: number) => {
          if (x < minX) minX = x;
          if (x > maxX) maxX = x;
          if (y < minY) minY = y;
          if (y > maxY) maxY = y;
        };

        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.kind === "line") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            expand(s[0], s[1]);
            expand(e[0], e[1]);
            addGeomBox(s[0], s[1], e[0], e[1]);
          } else if (el.kind === "dimension") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            const offset = (d.offset as number) || 14;
            const dx = e[0] - s[0];
            const dy = e[1] - s[1];
            const len = Math.hypot(dx, dy) || 1;
            const nx = (-dy / len) * (offset >= 0 ? 1 : -1);
            const ny = (dx / len) * (offset >= 0 ? 1 : -1);
            const absOff = Math.abs(offset);
            const s2x = s[0] + nx * absOff;
            const s2y = s[1] + ny * absOff;
            const e2x = e[0] + nx * absOff;
            const e2y = e[1] + ny * absOff;
            expand(s[0], s[1]);
            expand(e[0], e[1]);
            expand(s2x, s2y);
            expand(e2x, e2y);
            addGeomBox(s[0], s[1], s2x, s2y);
            addGeomBox(e[0], e[1], e2x, e2y);
            addGeomBox(s2x, s2y, e2x, e2y);
            const midX = (s[0] + e[0]) / 2 + nx * absOff;
            const midY = (s[1] + e[1]) / 2 + ny * absOff;
            const dimLbl = sanitizeDimensionLabel((d.label as string) || "");
            const dimHalfW = Math.max(14, dimLbl.length * 2.2);
            expand(midX - dimHalfW, midY - 7);
            expand(midX + dimHalfW, midY + 6);
            addGeomBox(midX - dimHalfW, midY - 7, midX + dimHalfW, midY + 6);
          } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
            let pxMin = Infinity;
            let pyMin = Infinity;
            let pxMax = -Infinity;
            let pyMax = -Infinity;
            for (const p of d.points as number[][]) {
              const mp = mapPt(p, el.view);
              expand(mp[0], mp[1]);
              if (mp[0] < pxMin) pxMin = mp[0];
              if (mp[1] < pyMin) pyMin = mp[1];
              if (mp[0] > pxMax) pxMax = mp[0];
              if (mp[1] > pyMax) pyMax = mp[1];
            }
            if (Number.isFinite(pxMin)) addGeomBox(pxMin, pyMin, pxMax, pyMax);
          } else if (el.kind === "circle") {
            const c = mapPt((d.center as number[]) || [0, 0], el.view);
            const r = (d.radius as number) || 0;
            expand(c[0] - r, c[1] - r);
            expand(c[0] + r, c[1] + r);
            addGeomBox(c[0] - r, c[1] - r, c[0] + r, c[1] + r);
          } else if (el.kind === "angle") {
            const v = mapPt((d.vertex as number[]) || [0, 0], el.view);
            const r = Number(d.radius || 14);
            const sDeg = Number(d.startDeg ?? 0);
            const eDeg = Number(d.endDeg ?? 0);
            const segs = 6;
            for (let k = 0; k <= segs; k++) {
              const a = ((sDeg + ((eDeg - sDeg) * k) / segs) * Math.PI) / 180;
              const px = v[0] + r * Math.cos(a);
              const py = v[1] - r * Math.sin(a);
              expand(px, py);
              addGeomBox(px - 1.5, py - 1.5, px + 1.5, py + 1.5);
            }
            const midRad = ((sDeg + (eDeg - sDeg) * 0.5) * Math.PI) / 180;
            const rawLbl = String(d.label || "").trim();
            const angLbl = rawLbl ? sanitizeAngleLabel(rawLbl) : "";
            const rLbl = r + 3.8 * symS;
            const lx = v[0] + rLbl * Math.cos(midRad);
            const ly = v[1] - rLbl * Math.sin(midRad);
            const angW = Math.max(9 * symS, angLbl.length * 2.4 * symS);
            const cCos = Math.cos(midRad);
            const boxX = cCos > 0.35 ? lx + angW * 0.5 : cCos < -0.35 ? lx - angW * 0.5 : lx;
            expand(boxX - angW * 0.5, ly - 3 * symS);
            expand(boxX + angW * 0.5, ly + 3 * symS);
            addGeomBox(boxX - angW * 0.5, ly - 3 * symS, boxX + angW * 0.5, ly + 3 * symS);
          } else if (el.kind === "text") {
            const txt = (d.text as string) || "";
            if (isTangentNormalCanvasText(d) || isPointTextToSuppress(txt, d, solution.topic)) continue;
            const tp = placedTexts.get(el) ?? mapPt(d.pos as number[], el.view);
            const fullW = Math.max(10, txt.length * 3.4);
            const halfW = fullW / 2;
            const anchor = (d.textAnchor as string) || "middle";
            if (anchor === "end") {
              expand(tp[0] - fullW, tp[1] - 5);
              expand(tp[0] + 2, tp[1] + 5);
              addGeomBox(tp[0] - fullW, tp[1] - 5, tp[0] + 2, tp[1] + 5);
            } else if (anchor === "start") {
              expand(tp[0] - 2, tp[1] - 5);
              expand(tp[0] + fullW, tp[1] + 5);
              addGeomBox(tp[0] - 2, tp[1] - 5, tp[0] + fullW, tp[1] + 5);
            } else {
              expand(tp[0] - halfW, tp[1] - 5);
              expand(tp[0] + halfW, tp[1] + 5);
              addGeomBox(tp[0] - halfW, tp[1] - 5, tp[0] + halfW, tp[1] + 5);
            }
          }
        }
        for (const ann of annotations) {
          expand(ann.pos[0], ann.pos[1]);
          addGeomBox(ann.pos[0] - 2 * symS, ann.pos[1] - 2 * symS, ann.pos[0] + 2 * symS, ann.pos[1] + 2 * symS);
          if (!ann.suppressInlineLabel && frameStateForCallouts.visibleElementIndices.has(ann.origIdx)) {
            const halfW = Math.max(2.8 * symS, ann.label.length * 1.45 * symS);
            const halfH = 2.6 * symS;
            expand(ann.labelPos[0] - halfW, ann.labelPos[1] - halfH);
            expand(ann.labelPos[0] + halfW, ann.labelPos[1] + halfH);
            addGeomBox(ann.labelPos[0] - halfW, ann.labelPos[1] - halfH, ann.labelPos[0] + halfW, ann.labelPos[1] + halfH);
          }
        }

        if (!Number.isFinite(minX)) {
          minX = -50;
          maxX = 50;
          minY = -50;
          maxY = 50;
        }

        if (showXY) {
          minY = Math.min(minY, -16);
          maxY = Math.max(maxY, 16);
          minX = Math.min(minX, -45);
          maxX = Math.max(maxX, 45);
        }

        const geomW = Math.max(40, maxX - minX);
        const geomH = Math.max(40, maxY - minY);

        const isScalesTopic = solution.topic === "scales";
        const methodLow = (solution.method || "").toLowerCase();
        const titleLow = (solution.title || "").toLowerCase();
        const isExpandedGraphTopic =
          solution.topic === "conics" ||
          solution.topic === "curves" ||
          methodLow.includes("arc") ||
          titleLow.includes("ellipse") ||
          titleLow.includes("parabola") ||
          titleLow.includes("hyperbola");
        const boundsMm = solution.bounds_mm || 110;

        // Generous margins and expansive professional drawing sheet proportions
        const examMarginEst = examSheet ? Math.max(2.8, Math.min(4.8, estSheetW * 0.015)) : 0;
        const padX = isExpandedGraphTopic
          ? Math.max(46, geomW * 0.28)
          : Math.max(32, geomW * 0.22);
        let padTop = isScalesTopic
          ? Math.max(42, geomH * 0.32 + 16)
          : isExpandedGraphTopic
          ? Math.max(36, geomH * 0.26)
          : showXY
          ? Math.max(34, geomH * 0.26)
          : Math.max(26, geomH * 0.2);
        let padBottom = isExpandedGraphTopic
          ? Math.max(32, geomH * 0.24)
          : showXY
          ? Math.max(30, geomH * 0.24)
          : Math.max(24, geomH * 0.18);
        if (examSheet) {
          padTop = Math.max(padTop, examMarginEst + (isOrthographicTopic && showXY ? 16 * symS : 8 * symS));
          padBottom = Math.max(padBottom, examMarginEst + Math.max(20, 22 * symS));
        }

        const minSheetW = isExpandedGraphTopic
          ? Math.max(320, boundsMm * 1.9)
          : isScalesTopic
          ? Math.max(290, boundsMm * 1.65)
          : solution.topic === "points"
          ? 210
          : Math.max(275, boundsMm * 1.65);
        const minSheetH = isExpandedGraphTopic
          ? Math.max(225, boundsMm * 1.35)
          : isScalesTopic
          ? 180
          : solution.topic === "points"
          ? 160
          : Math.max(205, boundsMm * 1.25);

        const naturalW = geomW + 2 * padX;
        let naturalH = geomH + padTop + padBottom;
        const extraX = Math.max(0, minSheetW - naturalW) / 2;
        let extraRight = 0;
        let extraY = Math.max(0, minSheetH - naturalH) / 2;

        const buildFrame = () => ({
          x: minX - padX - extraX,
          y: minY - padTop - extraY,
          w: naturalW + 2 * extraX + extraRight,
          h: naturalH + 2 * extraY,
        });

        let frame = buildFrame();

        // Reserve Exam Sheet Inner Margin & Bottom-Right Title Block so geometry and boxes NEVER overflow or clip
        let examMIn = examSheet ? Math.max(2.8, Math.min(4.8, frame.w * 0.015)) : 0;
        const getExamTitleBlock = (f: { x: number; y: number; w: number; h: number }) => {
          const mInCur = Math.max(2.8, Math.min(4.8, f.w * 0.015));
          const tbW = Math.min(f.w * 0.44, Math.max(64, 78 * symS));
          const tbH = Math.min(f.h * 0.14, Math.max(13, 15.5 * symS));
          return {
            mIn: mInCur,
            w: tbW,
            h: tbH,
            x: f.x + f.w - mInCur - tbW,
            y: f.y + f.h - mInCur - tbH,
          };
        };
        if (examSheet) {
          let tb = getExamTitleBlock(frame);
          if (maxY + 4.5 * symS > tb.y && maxX + 4.5 * symS > tb.x) {
            padBottom = Math.max(padBottom, maxY - (minY + geomH) + tb.h + tb.mIn + 7.5 * symS);
            naturalH = geomH + padTop + padBottom;
            extraY = Math.max(0, minSheetH - naturalH) / 2;
            frame = buildFrame();
            tb = getExamTitleBlock(frame);
          }
          examMIn = tb.mIn;
          addGeomBox(tb.x - 1.5 * symS, tb.y - 1.5 * symS, frame.x + frame.w, frame.y + frame.h);
          placedBoxes.push({
            x: tb.x + tb.w * 0.5,
            y: tb.y + tb.h * 0.5,
            w: tb.w + 3 * symS,
            h: tb.h + 3 * symS,
          });
        }

        // Filter visible circular point markers for the active view & timeline frame,
        // and assign concentric target rings to any distinct points projecting onto the same coordinate.
        const visibleAnnotationsRaw = annotations.filter((a) => {
          if (!frameStateForCallouts.visibleElementIndices.has(a.origIdx)) return false;
          if (!showAuxiliary && (a.color === "#059669" || a.color === "#34d399")) return false;
          return true;
        });

        const coordBuckets: { pos: [number, number]; canonicalIds: string[] }[] = [];
        const visibleAnnotations = visibleAnnotationsRaw.map((ann) => {
          let bucket = coordBuckets.find(
            (b) => Math.hypot(b.pos[0] - ann.pos[0], b.pos[1] - ann.pos[1]) <= 0.45
          );
          if (!bucket) {
            bucket = { pos: ann.pos, canonicalIds: [] };
            coordBuckets.push(bucket);
          }
          let tier = bucket.canonicalIds.indexOf(ann.canonicalId);
          if (tier === -1) {
            tier = bucket.canonicalIds.length;
            bucket.canonicalIds.push(ann.canonicalId);
          }
          return { ...ann, overlapTier: tier };
        });

        const visibleCanonicalIds = new Set(visibleAnnotations.map((a) => a.canonicalId));
        const legendEntries = pointColorRegistry.getLegendEntries(
          activeView,
          undefined,
          visibleCanonicalIds
        );

        const marginX = examSheet ? examMIn + 3.2 * symS : 3.5 * symS;
        const topHeaderBandY = (examSheet ? examMIn : 0) + (isOrthographicTopic && showXY ? 13.5 * symS : 3.2 * symS);
        const botHeaderBandY = (examSheet ? examMIn : 0) + (isOrthographicTopic && showXY ? 11.5 * symS : 3.2 * symS);

        const rectClearOnSheet = (
          cx: number,
          cy: number,
          bw: number,
          bh: number,
          checkSideDivider = true
        ): boolean => {
          if (
            cx < frame.x + marginX - 0.5 ||
            cx + bw > frame.x + frame.w - marginX + 0.5 ||
            cy < frame.y + topHeaderBandY - 0.5 ||
            cy + bh > frame.y + frame.h - botHeaderBandY + 0.5
          ) {
            return false;
          }
          const cPad = 2.8 * symS;
          const rx1 = cx - cPad;
          const ry1 = cy - cPad;
          const rx2 = cx + bw + cPad;
          const ry2 = cy + bh + cPad;

          if (showXY && ry1 <= 5.5 * symS && ry2 >= -5.5 * symS) {
            return false;
          }
          if (checkSideDivider && activeView === "combined" && sideExists) {
            const sideDividerX = computedSideOffsetX - 24;
            if (rx1 <= sideDividerX + 6 * symS && rx2 >= sideDividerX - 6 * symS) {
              return false;
            }
          }
          for (const gb of geomBoxes) {
            if (gb.x1 <= rx2 && gb.x2 >= rx1 && gb.y1 <= ry2 && gb.y2 >= ry1) {
              return false;
            }
          }
          for (const seg of obstacleSegments) {
            if (segmentIntersectsRect(seg, rx1, ry1, rx2, ry2)) {
              return false;
            }
          }
          for (const pb of placedBoxes) {
            if (
              pb.x - pb.w * 0.5 <= rx2 &&
              pb.x + pb.w * 0.5 >= rx1 &&
              pb.y - pb.h * 0.5 <= ry2 &&
              pb.y + pb.h * 0.5 >= ry1
            ) {
              return false;
            }
          }
          return true;
        };

        // 1. Place Master COLOUR-CODED POINT IDENTIFICATION Legend (Top-Right priority, never overlapping geometry)
        let computedLegendBox: PointLegendBoxLayout | null = null;
        if (legendEntries.length > 0) {
          const legTitle = "COLOUR-CODED POINT IDENTIFICATION";
          const legFont = Number(Math.max(2.55, Math.min(3.05, 2.72 * symS)).toFixed(2));
          const legPadX = Number((2.6 * symS).toFixed(2));
          const legPadY = Number((2.0 * symS).toFixed(2));
          const legHeaderH = Number((legFont + 2.2 * symS).toFixed(2));
          const legRowStep = Number((legFont * 1.42).toFixed(2));
          const dotRadius = Number((0.92 * symS).toFixed(2));
          const charW = legFont * 0.6;

          const cols =
            legendEntries.length <= 12
              ? 1
              : legendEntries.length <= 28
              ? 2
              : legendEntries.length <= 45
              ? 3
              : Math.min(5, Math.ceil(legendEntries.length / 15));
          const rowsPerCol = Math.ceil(legendEntries.length / cols);

          const maxColorLen = Math.max(8, ...legendEntries.map((e) => e.colorName.length));
          const maxPointLen = Math.max(7, ...legendEntries.map((e) => e.pointDisplay.length));
          const colorNameOffset = Number((dotRadius * 2 + 1.8 * symS).toFixed(2));
          const eqOffset = Number((colorNameOffset + maxColorLen * charW + 1.4 * symS).toFixed(2));
          const pointOffset = Number((eqOffset + 2.4 * symS).toFixed(2));
          const colWidth = Number((pointOffset + maxPointLen * charW + 2.0 * symS).toFixed(2));
          const colGap = Number((2.6 * symS).toFixed(2));
          const titleMinW = legTitle.length * (legFont * 0.94 * 0.6) + 2 * legPadX;
          const legBoxW = Number(
            Math.max(titleMinW, cols * colWidth + (cols - 1) * colGap + 2 * legPadX).toFixed(2)
          );
          const legBoxH = Number((legPadY * 2 + legHeaderH + rowsPerCol * legRowStep).toFixed(2));

          // Ensure sheet width can hold the legend without touching borders
          const neededMinFrameW = legBoxW + 2 * marginX + 12 * symS;
          if (frame.w < neededMinFrameW) {
            extraRight = Math.max(extraRight, neededMinFrameW - frame.w);
            frame = buildFrame();
          }

          const legendCandidates: { x: number; y: number }[] = [
            { x: frame.x + frame.w - legBoxW - marginX, y: frame.y + topHeaderBandY },
          ];
          if (!examSheet) {
            legendCandidates.push({
              x: frame.x + frame.w - legBoxW - marginX,
              y: frame.y + frame.h - legBoxH - 3.2 * symS,
            });
          }
          legendCandidates.push({
            x: frame.x + marginX,
            y: frame.y + topHeaderBandY,
          });
          legendCandidates.push({
            x: frame.x + marginX,
            y: frame.y + frame.h - legBoxH - botHeaderBandY,
          });

          let chosenLegCorner = legendCandidates.find((c) =>
            rectClearOnSheet(c.x, c.y, legBoxW, legBoxH, true)
          );

          if (!chosenLegCorner) {
            // Expand graph paper cleanly so Top-Right corner sits outside ALL geometry & reference lines
            const safeTopCeiling = showXY ? Math.min(minY, -6.0 * symS) : minY;
            const requiredTopPad =
              minY - (safeTopCeiling - legBoxH - topHeaderBandY - 5.2 * symS);
            const sideDividerRightLimit =
              activeView === "combined" && sideExists
                ? computedSideOffsetX - 24 + 6 * symS
                : -Infinity;
            const safeRightFloor = Math.max(maxX + 6.5 * symS, sideDividerRightLimit);
            const requiredFrameRight = safeRightFloor + legBoxW + marginX;
            const expandRightDelta = Math.max(0, requiredFrameRight - (frame.x + frame.w));

            if (expandRightDelta > 0 && !showXY) {
              extraRight += expandRightDelta;
              frame = buildFrame();
            } else {
              if (padTop < requiredTopPad) {
                padTop = requiredTopPad;
                naturalH = geomH + padTop + padBottom;
                extraY = Math.max(0, minSheetH - naturalH) / 2;
                frame = buildFrame();
              }
              if (expandRightDelta > 0 && activeView === "combined" && sideExists) {
                extraRight += expandRightDelta;
                frame = buildFrame();
              }
            }
            chosenLegCorner = {
              x: frame.x + frame.w - legBoxW - marginX,
              y: frame.y + topHeaderBandY,
            };
          }

          const lx = Number(chosenLegCorner.x.toFixed(2));
          const ly = Number(chosenLegCorner.y.toFixed(2));
          computedLegendBox = {
            x: lx,
            y: ly,
            w: legBoxW,
            h: legBoxH,
            title: legTitle,
            fontSize: legFont,
            headerH: legHeaderH,
            rowStep: legRowStep,
            padX: legPadX,
            padY: legPadY,
            cols,
            rowsPerCol,
            colWidth: Number((colWidth + colGap).toFixed(2)),
            colorNameOffset,
            eqOffset,
            pointOffset,
            dotRadius,
            entries: legendEntries,
          };

          // Reserve legend footprint so CONSTRUCTION DATA box never overlaps it
          geomBoxes.push({ x1: lx, y1: ly, x2: lx + legBoxW, y2: ly + legBoxH });
          placedBoxes.push({ x: lx + legBoxW * 0.5, y: ly + legBoxH * 0.5, w: legBoxW, h: legBoxH });
        }

        // 2. Compute universal empty-corner CONSTRUCTION DATA box (never overlapping Legend or geometry)
        let computedInfoBox: ConstructionInfoBoxLayout | null = null;
        const infoCard = buildConstructionInfoRows(solution);
        if (infoCard.rows.length > 0) {
          const effFont = Number(Math.max(2.35, Math.min(2.85, frame.w * 0.0118)).toFixed(2));
          const maxBoxW = Math.min(frame.w * 0.36, Math.max(50, 74 * symS));
          const infoPadX = Number((2.5 * symS).toFixed(2));
          const infoPadY = Number((1.9 * symS).toFixed(2));
          const charW = effFont * 0.59;
          const maxCharsPerLine = Math.max(20, Math.floor((maxBoxW - 2 * infoPadX) / charW));

          const wrappedRows: ConstructionInfoRow[] = [];
          for (const row of infoCard.rows) {
            if (row.text.length <= maxCharsPerLine) {
              wrappedRows.push(row);
            } else {
              const words = row.text.split(" ");
              let curLine = "";
              let isFirstFrag = true;
              for (const w of words) {
                const cand = curLine ? `${curLine} ${w}` : w;
                if (cand.length > maxCharsPerLine && curLine) {
                  wrappedRows.push({ text: curLine, bold: row.bold, sectionHeader: isFirstFrag ? row.sectionHeader : undefined });
                  isFirstFrag = false;
                  curLine = `  ${w}`;
                } else {
                  curLine = cand;
                }
              }
              if (curLine) {
                wrappedRows.push({ text: curLine, bold: row.bold, sectionHeader: isFirstFrag ? row.sectionHeader : undefined });
              }
            }
          }

          const infoHeaderH = Number((effFont + 2.0 * symS).toFixed(2));
          const infoRowStep = Number((effFont * 1.32).toFixed(2));
          const boxH = Number((infoPadY * 2 + infoHeaderH + wrappedRows.length * infoRowStep).toFixed(2));
          const longestLine = Math.max(
            infoCard.title.length,
            ...wrappedRows.map((r) => r.text.length),
            18
          );
          const boxW = Number(
            Math.min(maxBoxW, Math.max(44 * symS, longestLine * charW + infoPadX * 2)).toFixed(2)
          );

          const candidates: { x: number; y: number }[] = [];
          if (!examSheet) {
            candidates.push({
              x: frame.x + frame.w - boxW - marginX,
              y: frame.y + frame.h - boxH - botHeaderBandY,
            });
          }
          candidates.push({
            x: frame.x + marginX,
            y: frame.y + topHeaderBandY,
          });
          candidates.push({
            x: frame.x + marginX,
            y: frame.y + frame.h - boxH - botHeaderBandY,
          });
          candidates.push({
            x: frame.x + frame.w - boxW - marginX,
            y: frame.y + topHeaderBandY,
          });

          let chosenCorner = candidates.find((c) => rectClearOnSheet(c.x, c.y, boxW, boxH, true));
          if (!chosenCorner) {
            // Place below or beside legend cleanly by expanding top-left margin above all geometry
            const safeTopCeiling = showXY ? Math.min(minY, -6.0 * symS) : minY;
            const requiredPadTop = minY - (safeTopCeiling - boxH - topHeaderBandY - 5.0 * symS);
            if (padTop < requiredPadTop) {
              const oldFrameY = frame.y;
              padTop = requiredPadTop;
              naturalH = geomH + padTop + padBottom;
              extraY = Math.max(0, minSheetH - naturalH) / 2;
              frame = buildFrame();
              const deltaY = frame.y - oldFrameY;
              if (computedLegendBox && Math.abs(computedLegendBox.y - (oldFrameY + topHeaderBandY)) < 1.0) {
                computedLegendBox = {
                  ...computedLegendBox,
                  y: Number((computedLegendBox.y + deltaY).toFixed(2)),
                };
              }
            }
            chosenCorner = {
              x: frame.x + marginX,
              y: frame.y + topHeaderBandY,
            };
            if (computedLegendBox && chosenCorner.y < computedLegendBox.y + computedLegendBox.h + 2 && chosenCorner.y + boxH + 2 > computedLegendBox.y) {
              if (chosenCorner.x + boxW + 4 * symS > computedLegendBox.x) {
                const needExtraW = chosenCorner.x + boxW + 4 * symS - computedLegendBox.x;
                extraRight += needExtraW;
                frame = buildFrame();
                computedLegendBox = {
                  ...computedLegendBox,
                  x: Number((computedLegendBox.x + needExtraW).toFixed(2)),
                };
              }
            }
          }

          computedInfoBox = {
            x: Number(chosenCorner.x.toFixed(2)),
            y: Number(chosenCorner.y.toFixed(2)),
            w: boxW,
            h: boxH,
            title: infoCard.title,
            fontSize: effFont,
            headerH: infoHeaderH,
            rowStep: infoRowStep,
            padX: infoPadX,
            padY: infoPadY,
            rows: wrappedRows,
          };
        }

        // Viewport viewBox sits slightly outside the black border so the border strokes are 100% visible
        const outerPad = Math.max(4, Math.min(frame.w, frame.h) * 0.025);

        const visibleNonPoints = allInView.filter((el) => {
          if (el.kind === "point" || el.kind === "callout") return false;
          if (el.kind === "text") {
            const dTxt = el.data as Record<string, unknown>;
            const txt = String(dTxt.text || "");
            if (isTangentNormalCanvasText(dTxt) || isPointTextToSuppress(txt, dTxt, solution.topic)) {
              return false;
            }
          }
          const oIdx = origIdxMap.get(el) ?? -1;
          if (!frameStateForCallouts.visibleElementIndices.has(oIdx)) return false;
          if (el.kind === "line") {
            const dEl = el.data as Record<string, unknown>;
            const st = (dEl.style as string) || "solid";
            const rawC = String(dEl.color || "").toLowerCase();
            if (st === "projector" && !showProjectors) return false;
            if (st === "construction" && !showConstruction) return false;
            if ((st === "locus" || rawC === "#34d399" || rawC === "#10b981" || rawC === "#059669") && !showAuxiliary) {
              return false;
            }
          }
          return true;
        });

        const animOrder = new Map<number, number>();
        let animCount = 0;
        visibleNonPoints.forEach((el, i) => {
          const oIdx = origIdxMap.get(el) ?? -1;
          if (
            frameStateForCallouts.activeElementIndices.has(oIdx) &&
            (el.kind === "line" || el.kind === "polygon" || el.kind === "hatch_polygon")
          ) {
            animOrder.set(i, animCount++);
          }
        });

        return {
          sheetFrame: frame,
          baseBox: {
            x: frame.x - outerPad,
            y: frame.y - outerPad,
            w: frame.w + 2 * outerPad,
            h: frame.h + 2 * outerPad,
          },
          hasSide: sideExists,
          sideOffsetX: computedSideOffsetX,
          nonPointElements: visibleNonPoints,
          placedAnnotations: visibleAnnotations,
          placedTexts,
          stepAnimMap: animOrder,
          stepAnimTotal: animCount,
          elOrigIdx: origIdxMap,
          animFrameState: computedAnimState,
          symScale: symS,
          infoBoxData: computedInfoBox,
          legendBoxData: computedLegendBox,
        };
      }, [solution, activeView, currentStep, showXY, showProjectors, showConstruction, showAuxiliary, isOrthographicTopic, examSheet, showAllPointLabels]);

    if (!solution) {
      return (
        <div className="flex items-center justify-center h-full bg-white text-[#64748B] text-xs font-mono">
          No Geometry Loaded
        </div>
      );
    }

    const toSvg = (pt: number[], view?: string): [number, number] => {
      const xShift = activeView === "combined" && view === "side" ? sideOffsetX : 0;
      return [pt[0] + xShift, -pt[1]];
    };

    const vbW = baseBox.w / zoom;
    const vbH = baseBox.h / zoom;
    const vbX = baseBox.x + (baseBox.w - vbW) / 2 - pan.x;
    const vbY = baseBox.y + (baseBox.h - vbH) / 2 - pan.y;

    const handlePointerDown = (e: React.PointerEvent) => {
      activePointersRef.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (activePointersRef.current.size === 2) {
        const pts = Array.from(activePointersRef.current.values());
        pinchStartDistRef.current = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
        pinchStartZoomRef.current = zoom;
        draggingRef.current.active = false;
        return;
      }
      draggingRef.current = {
        active: true,
        startX: e.clientX,
        startY: e.clientY,
        origPanX: pan.x,
        origPanY: pan.y,
      };
    };

    const handlePointerMove = (e: React.PointerEvent) => {
      if (activePointersRef.current.has(e.pointerId)) {
        activePointersRef.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
      }
      if (activePointersRef.current.size === 2 && pinchStartDistRef.current) {
        const pts = Array.from(activePointersRef.current.values());
        const dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
        const ratio = dist / pinchStartDistRef.current;
        setZoom(Math.min(8, Math.max(0.25, Number((pinchStartZoomRef.current * ratio).toFixed(2)))));
        return;
      }
      if (!draggingRef.current.active) return;
      const dxPx = e.clientX - draggingRef.current.startX;
      const dyPx = e.clientY - draggingRef.current.startY;
      const rect = containerRef.current?.getBoundingClientRect();
      const pxPerUnitInv = rect && rect.width > 0 && rect.height > 0
        ? Math.max(vbW / rect.width, vbH / rect.height)
        : vbW / 650;
      setPan({
        x: draggingRef.current.origPanX + dxPx * pxPerUnitInv,
        y: draggingRef.current.origPanY + dyPx * pxPerUnitInv,
      });
    };

    const handlePointerUp = (e: React.PointerEvent) => {
      activePointersRef.current.delete(e.pointerId);
      if (activePointersRef.current.size < 2) {
        pinchStartDistRef.current = null;
      }
      draggingRef.current.active = false;
    };

    const totalSteps = animFrameState.totalFrames;
    const stepAnimating = isPlaying || currentStep < totalSteps;
    const stepWindowMs = PlaybackController.getIntervalMs(playbackSpeed, animFrameState.hasAtomicTimeline);

    const renderNonPointElement = (el: Projection2DElement, idx: number) => {
      const d = el.data as Record<string, unknown>;
      const oIdx = elOrigIdx.get(el) ?? -1;
      const isCurrent = stepAnimating && animFrameState.activeElementIndices.has(oIdx);
      const slotIdx = stepAnimMap.get(idx) ?? 0;
      const slotCount = Math.max(1, stepAnimTotal);
      const delayMs =
        slotCount <= 1 ? 0 : Math.round((slotIdx / (slotCount - 1)) * stepWindowMs * 0.5);
      const durMs = Math.round(
        slotCount <= 1 ? stepWindowMs * 0.78 : Math.max(220, Math.min(540, stepWindowMs * 0.44))
      );

      if (el.kind === "line") {
        const start = toSvg(d.start as number[], el.view);
        const end = toSvg(d.end as number[], el.view);
        const style = (d.style as string) || "solid";

        const strokeColor = resolveWhite2DColor(d.color as string | undefined, style, el.view, inkMode);
        const sMul = (n: number) => Number((n * symScale).toFixed(2));
        const strokeDasharray =
          style === "dashed"
            ? `${sMul(2.3)} ${sMul(1.5)}`
            : style === "projector"
            ? `${sMul(1.1)} ${sMul(1.1)}`
            : style === "dash_dot" || style === "section_plane"
            ? `${sMul(5.4)} ${sMul(1.4)} ${sMul(1.0)} ${sMul(1.4)}`
            : undefined;

        const baseWidth =
          style === "construction"
            ? 0.14
            : style === "projector"
            ? 0.16
            : style === "dashed"
            ? 0.32
            : style === "dash_dot"
            ? 0.22
            : style === "locus"
            ? 0.38
            : style === "section_plane"
            ? 0.78
            : 0.66;
        const strokeWidth = Number((baseWidth * symScale).toFixed(3));

        const isDashed = Boolean(strokeDasharray);
        const animStyle = isCurrent
          ? ({
              "--normal-stroke": strokeColor,
              "--active-stroke": inkMode === "bw" ? "#0F172A" : "#0891B2",
              "--draw-delay": `${delayMs}ms`,
              "--draw-dur": `${durMs}ms`,
            } as React.CSSProperties)
          : undefined;

        const arrowMarkerForColor = (hex: string): string => {
          const low = hex.toLowerCase();
          if (low === "#0f172a") return "arrowBlack";
          if (low === "#dc2626" || low === "#e11d48") return "arrowRed";
          if (low === "#1d4ed8" || low === "#2563eb" || low === "#0369a1") return "arrowBlue";
          if (low === "#047857" || low === "#059669") return "arrowGreen";
          if (low === "#334155") return "arrowSlate";
          return "arrow";
        };
        const markerName = arrowMarkerForColor(strokeColor);

        return (
          <line
            key={`l_${idx}_${animEpoch}`}
            x1={start[0]}
            y1={start[1]}
            x2={end[0]}
            y2={end[1]}
            stroke={strokeColor}
            strokeWidth={strokeWidth}
            strokeDasharray={strokeDasharray}
            markerStart={d.arrowStart ? `url(#${markerName})` : undefined}
            markerEnd={d.arrowEnd ? `url(#${markerName})` : undefined}
            pathLength={isCurrent && !isDashed ? 100 : undefined}
            style={animStyle}
            className={
              isCurrent
                ? isDashed
                  ? "animate-fade-single-red"
                  : "animate-draw-single-red"
                : undefined
            }
          />
        );
      }

      if (el.kind === "polygon" || el.kind === "hatch_polygon") {
        const pts = (d.points as number[][]).map((p) => toSvg(p, el.view));
        const ptsStr = pts.map((p) => `${p[0]},${p[1]}`).join(" ");
        const strokeColor = resolveWhite2DColor(d.color as string | undefined, "solid", el.view, inkMode);
        const fill =
          el.kind === "hatch_polygon"
            ? inkMode === "bw"
              ? "url(#hatch45Bw)"
              : "url(#hatch45)"
            : d.fill === "none" || inkMode === "bw"
            ? "none"
            : `${strokeColor}14`;
        const polyAnimStyle = isCurrent
          ? ({
              "--normal-stroke": strokeColor,
              "--active-stroke": inkMode === "bw" ? "#0F172A" : "#0891B2",
              "--draw-delay": `${delayMs}ms`,
              "--draw-dur": `${durMs}ms`,
            } as React.CSSProperties)
          : undefined;
        return (
          <polygon
            key={`p_${idx}_${animEpoch}`}
            points={ptsStr}
            stroke={strokeColor}
            strokeWidth={Number((0.64 * symScale).toFixed(3))}
            strokeLinejoin="round"
            fill={fill}
            pathLength={isCurrent && el.kind === "polygon" ? 100 : undefined}
            style={polyAnimStyle}
            className={
              isCurrent
                ? el.kind === "polygon"
                  ? "animate-draw-single-red"
                  : "animate-fade-single-red"
                : undefined
            }
          />
        );
      }

      if (el.kind === "text") {
        const text = (d.text as string) || "";
        if (isTangentNormalCanvasText(d) || isPointTextToSuppress(text, d, solution.topic)) return null;
        const pos = placedTexts.get(el) ?? toSvg(d.pos as number[], el.view);
        const fillColor = "#0F172A";
        const baseFont =
          typeof d.fontSize === "number"
            ? Math.max(2.75, Math.min(3.75, d.fontSize * 0.41))
            : 3.25;
        const fontSize = Number((baseFont * symScale).toFixed(2));
        const anchor = (d.textAnchor as "start" | "middle" | "end") || "middle";
        return (
          <text
            key={`txt_${idx}`}
            x={pos[0]}
            y={pos[1]}
            fill={fillColor}
            stroke={fillColor}
            strokeWidth={Number((0.13 * symScale).toFixed(3))}
            strokeLinejoin="round"
            paintOrder="stroke"
            fontSize={fontSize}
            fontFamily="monospace"
            fontWeight="400"
            textAnchor={anchor}
            dominantBaseline="central"
          >
            {text}
          </text>
        );
      }

      if (el.kind === "dimension" && showDimensions) {
        const start = toSvg(d.start as number[], el.view);
        const end = toSvg(d.end as number[], el.view);
        const offset = (d.offset as number) || 14;
        const label = sanitizeDimensionLabel((d.label as string) || "");
        const dx = end[0] - start[0];
        const dy = end[1] - start[1];
        const len = Math.hypot(dx, dy) || 1;
        const nx = (-dy / len) * (offset >= 0 ? 1 : -1);
        const ny = (dx / len) * (offset >= 0 ? 1 : -1);
        const absOff = Math.abs(offset);
        const s2: [number, number] = [start[0] + nx * absOff, start[1] + ny * absOff];
        const e2: [number, number] = [end[0] + nx * absOff, end[1] + ny * absOff];
        const mid: [number, number] = [(s2[0] + e2[0]) / 2, (s2[1] + e2[1]) / 2];

        const customColor = d.color as string | undefined;
        const dimColor =
          inkMode === "bw"
            ? "#0F172A"
            : customColor
            ? resolveWhite2DColor(customColor, "solid", el.view, inkMode)
            : "#EA580C";
        const extColor =
          inkMode === "bw" ? "#475569" : customColor ? dimColor : "#EA580C";
        const isSolidExt = d.extStyle === "solid" || (customColor && customColor.toLowerCase() === "#dc2626");
        const hideExt = d.extStyle === "none";
        const dimMarkerId =
          dimColor.toLowerCase() === "#0f172a"
            ? "arrowBlack"
            : dimColor.toLowerCase() === "#dc2626"
            ? "arrowRed"
            : dimColor.toLowerCase() === "#1d4ed8"
            ? "arrowBlue"
            : dimColor.toLowerCase() === "#047857"
            ? "arrowGreen"
            : "arrow";

        const isVerticalDim = Math.abs(s2[0] - e2[0]) < Math.abs(s2[1] - e2[1]) * 0.45;
        const dimSide = s2[0] <= start[0] ? -1 : 1;
        const dimTextX = isVerticalDim ? mid[0] + dimSide * 2.0 * symScale : mid[0];
        const dimTextY = isVerticalDim ? mid[1] : mid[1] - 2.3 * symScale;
        const dimAnchor: "start" | "middle" | "end" = isVerticalDim
          ? dimSide < 0
            ? "end"
            : "start"
          : "middle";

        return (
          <g key={`dim_${idx}`}>
            {!hideExt && (
              <>
                <line
                  x1={start[0]}
                  y1={start[1]}
                  x2={s2[0]}
                  y2={s2[1]}
                  stroke={extColor}
                  strokeWidth={Number(((isSolidExt ? 0.22 : 0.14) * symScale).toFixed(3))}
                  strokeDasharray={isSolidExt ? undefined : `${(1.4 * symScale).toFixed(2)} ${(1.4 * symScale).toFixed(2)}`}
                />
                <line
                  x1={end[0]}
                  y1={end[1]}
                  x2={e2[0]}
                  y2={e2[1]}
                  stroke={extColor}
                  strokeWidth={Number(((isSolidExt ? 0.22 : 0.14) * symScale).toFixed(3))}
                  strokeDasharray={isSolidExt ? undefined : `${(1.4 * symScale).toFixed(2)} ${(1.4 * symScale).toFixed(2)}`}
                />
              </>
            )}
            <line
              x1={s2[0]}
              y1={s2[1]}
              x2={e2[0]}
              y2={e2[1]}
              stroke={dimColor}
              strokeWidth={Number(((customColor ? 0.28 : 0.20) * symScale).toFixed(3))}
              markerStart={`url(#${dimMarkerId})`}
              markerEnd={`url(#${dimMarkerId})`}
            />
            <text
              x={dimTextX}
              y={dimTextY}
              fill="#0F172A"
              stroke="#0F172A"
              strokeWidth={Number((0.14 * symScale).toFixed(3))}
              strokeLinejoin="round"
              paintOrder="stroke"
              fontSize={Number(((customColor ? 3.45 : 3.3) * symScale).toFixed(2))}
              fontFamily="monospace"
              fontWeight="400"
              textAnchor={dimAnchor}
              dominantBaseline={isVerticalDim ? "central" : "auto"}
            >
              {label}
            </text>
          </g>
        );
      }

      if (el.kind === "angle" && showDimensions) {
        const vertex = toSvg((d.vertex as number[]) || [0, 0], el.view);
        const r = Number(d.radius || 14);
        const startDeg = Number(d.startDeg ?? 0);
        const endDeg = Number(d.endDeg ?? 0);
        const deltaDeg = endDeg - startDeg;
        if (Math.abs(deltaDeg) < 0.25 || r <= 0) return null;
        const sRad = (startDeg * Math.PI) / 180;
        const eRad = (endDeg * Math.PI) / 180;
        const sx = vertex[0] + r * Math.cos(sRad);
        const sy = vertex[1] - r * Math.sin(sRad);
        const ex = vertex[0] + r * Math.cos(eRad);
        const ey = vertex[1] - r * Math.sin(eRad);
        const largeArc = Math.abs(deltaDeg) > 180 ? 1 : 0;
        const sweepFlag = deltaDeg >= 0 ? 0 : 1;
        const arcColor = resolveWhite2DColor(
          (d.color as string | undefined) || "#7C3AED",
          "construction",
          el.view,
          inkMode
        );
        const rawLbl = String(d.label || `${Math.abs(deltaDeg).toFixed(1)}°`).trim();
        const angleLabel = sanitizeAngleLabel(rawLbl);
        const midRad = ((startDeg + deltaDeg * 0.5) * Math.PI) / 180;
        const rLbl = r + 3.8 * symScale;
        const lx = vertex[0] + rLbl * Math.cos(midRad);
        const ly = vertex[1] - rLbl * Math.sin(midRad);
        const cCos = Math.cos(midRad);
        const angAnchor: "start" | "end" | "middle" =
          cCos > 0.35 ? "start" : cCos < -0.35 ? "end" : "middle";

        return (
          <g key={`ang_${idx}`}>
            <path
              d={`M ${sx.toFixed(3)} ${sy.toFixed(3)} A ${r} ${r} 0 ${largeArc} ${sweepFlag} ${ex.toFixed(3)} ${ey.toFixed(3)}`}
              fill="none"
              stroke={arcColor}
              strokeWidth={Number((0.26 * symScale).toFixed(3))}
            />
            {showLabels && (
              <text
                x={lx}
                y={ly}
                fill="#0F172A"
                stroke="#0F172A"
                strokeWidth={Number((0.12 * symScale).toFixed(3))}
                strokeLinejoin="round"
                paintOrder="stroke"
                fontSize={Number((3.1 * symScale).toFixed(2))}
                fontFamily="monospace"
                fontWeight="400"
                textAnchor={angAnchor}
                dominantBaseline="central"
              >
                {angleLabel}
              </text>
            )}
          </g>
        );
      }

      return null;
    };

    const isFirstAngle = solution.projection_convention === "first_angle";
    const mInView = examSheet ? Math.max(2.8, Math.min(4.8, sheetFrame.w * 0.015)) : 0;
    const tbWView = Math.min(sheetFrame.w * 0.44, Math.max(64, 78 * symScale));
    const tbHView = Math.min(sheetFrame.h * 0.14, Math.max(13, 15.5 * symScale));
    const tbYView = sheetFrame.y + sheetFrame.h - mInView - tbHView;
    const xyLeft = sheetFrame.x + (examSheet ? mInView + 6.5 * symScale : 11 * symScale);
    const xyRight = sheetFrame.x + sheetFrame.w - (examSheet ? mInView + 6.5 * symScale : 11 * symScale);

    // Top-right ISO Projection Symbol center coordinates inside top header band (always inside exam margin)
    const symY = sheetFrame.y + (examSheet ? mInView + 5.2 * symScale : 7.5 * symScale);
    const symCircleX = sheetFrame.x + sheetFrame.w - (examSheet ? mInView + 6.5 * symScale : 10 * symScale);
    const symTrapX = sheetFrame.x + sheetFrame.w - (examSheet ? mInView + 16.5 * symScale : 20 * symScale);

    const maxSheetDim = Math.max(sheetFrame.w, sheetFrame.h);
    const minorGridMm = maxSheetDim > 2000 ? 50 : maxSheetDim > 480 ? 10 : maxSheetDim > 260 ? 5 : 2;
    const majorGridMm = maxSheetDim > 2000 ? 250 : maxSheetDim > 480 ? 50 : maxSheetDim > 260 ? 20 : 10;

    return (
      <div className="flex flex-col w-full h-full bg-white min-w-0">
        <div
          ref={containerRef}
          className="relative flex-1 min-h-0 w-full overflow-hidden touch-none bg-white"
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerCancel={handlePointerUp}
          onPointerLeave={handlePointerUp}
          onDoubleClick={() => {
            setZoom(1);
            setPan({ x: 0, y: 0 });
          }}
        >
        <svg
          ref={ref}
          viewBox={`${vbX} ${vbY} ${vbW} ${vbH}`}
          preserveAspectRatio="xMidYMid meet"
          className="w-full h-full select-none cursor-grab active:cursor-grabbing bg-white"
        >
          <defs>
            <pattern
              id="cadGridMinor2D"
              width={minorGridMm}
              height={minorGridMm}
              patternUnits="userSpaceOnUse"
            >
              <path
                d={`M ${minorGridMm} 0 L 0 0 0 ${minorGridMm}`}
                fill="none"
                stroke="#E2E8F0"
                strokeOpacity="0.45"
                strokeWidth={0.22 * symScale}
              />
            </pattern>
            <pattern
              id="cadGrid2D"
              width={majorGridMm}
              height={majorGridMm}
              patternUnits="userSpaceOnUse"
            >
              <rect width={majorGridMm} height={majorGridMm} fill="url(#cadGridMinor2D)" />
              <path
                d={`M ${majorGridMm} 0 L 0 0 0 ${majorGridMm}`}
                fill="none"
                stroke="#CBD5E1"
                strokeOpacity="0.82"
                strokeWidth={0.42 * symScale}
              />
            </pattern>
            <pattern
              id="hatch45"
              width="6"
              height="6"
              patternTransform="rotate(45 0 0)"
              patternUnits="userSpaceOnUse"
            >
              <line x1="0" y1="0" x2="0" y2="6" stroke="#D97706" strokeWidth="0.38" />
            </pattern>
            <pattern
              id="hatch45Bw"
              width="6"
              height="6"
              patternTransform="rotate(45 0 0)"
              patternUnits="userSpaceOnUse"
            >
              <line x1="0" y1="0" x2="0" y2="6" stroke="#334155" strokeWidth="0.32" />
            </pattern>
            <marker
              id="arrowBlack"
              viewBox="0 0 10 10"
              refX="9.5"
              refY="5"
              markerWidth="3.2"
              markerHeight="3.2"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.8 L 10 5 L 0 8.2 z" fill="#0F172A" />
            </marker>
            <marker
              id="arrow"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="3.2"
              markerHeight="3.2"
              orient="auto-start-reverse"
            >
              <path d="M 0 2 L 10 5 L 0 8 z" fill="#B45309" />
            </marker>
            <marker
              id="arrowRed"
              viewBox="0 0 10 10"
              refX="9.5"
              refY="5"
              markerWidth="3.4"
              markerHeight="3.4"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.8 L 10 5 L 0 8.2 z" fill="#DC2626" />
            </marker>
            <marker
              id="arrowBlue"
              viewBox="0 0 10 10"
              refX="9.5"
              refY="5"
              markerWidth="3.4"
              markerHeight="3.4"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.8 L 10 5 L 0 8.2 z" fill="#1D4ED8" />
            </marker>
            <marker
              id="arrowGreen"
              viewBox="0 0 10 10"
              refX="9.5"
              refY="5"
              markerWidth="3.4"
              markerHeight="3.4"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.8 L 10 5 L 0 8.2 z" fill="#047857" />
            </marker>
            <marker
              id="arrowSlate"
              viewBox="0 0 10 10"
              refX="9.5"
              refY="5"
              markerWidth="3.4"
              markerHeight="3.4"
              orient="auto-start-reverse"
            >
              <path d="M 0 1.8 L 10 5 L 0 8.2 z" fill="#334155" />
            </marker>
            <marker
              id="leaderArrow"
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="3.2"
              markerHeight="3.2"
              orient="auto"
            >
              <path d="M 0 1.5 L 10 5 L 0 8.5 z" fill="#2563EB" />
            </marker>
            <marker
              id="leaderArrowBlack"
              viewBox="0 0 10 10"
              refX="9.2"
              refY="5"
              markerWidth="3.0"
              markerHeight="3.0"
              orient="auto"
            >
              <path d="M 0 1.6 L 10 5 L 0 8.4 z" fill="#0F172A" />
            </marker>
          </defs>

          {/* Pure white drafting sheet & toggleable graph paper grid */}
          <rect x={vbX - 800} y={vbY - 800} width={vbW + 1600} height={vbH + 1600} fill="#ffffff" />
          {showGrid && !examSheet && (
            <rect
              x={Math.min(sheetFrame.x, vbX - 300)}
              y={Math.min(sheetFrame.y, vbY - 300)}
              width={Math.max(sheetFrame.w, vbW + 600)}
              height={Math.max(sheetFrame.h, vbH + 600)}
              fill="url(#cadGrid2D)"
            />
          )}

          {/* XY Reference Line + Well-Separated Corner HP, VP & Projection Symbol (Zero X/Y/X1/Y1 Point Labels) */}
          {showXY && currentStep >= 1 && (
            <g>
              <line x1={xyLeft} y1={0} x2={xyRight} y2={0} stroke="#0F172A" strokeWidth={Number((0.48 * symScale).toFixed(3))} />
              {showLabels && (
                <>
                  {/* Top-Left Corner: VP Label clearly separated above reference line */}
                  <text
                    x={sheetFrame.x + (examSheet ? mInView + 4.0 * symScale : 5.5 * symScale)}
                    y={symY}
                    fill="#0F172A"
                    stroke="#0F172A"
                    strokeWidth={Number((0.12 * symScale).toFixed(3))}
                    paintOrder="stroke"
                    fontSize={Number((3.45 * symScale).toFixed(2))}
                    fontFamily="monospace"
                    fontWeight="400"
                    textAnchor="start"
                    dominantBaseline="central"
                  >
                    {isFirstAngle ? "VP – Front View" : "HP – Top View"}
                  </text>

                  {/* Bottom-Left Corner: HP Label clearly separated below reference line */}
                  <text
                    x={sheetFrame.x + (examSheet ? mInView + 4.0 * symScale : 5.5 * symScale)}
                    y={sheetFrame.y + sheetFrame.h - (examSheet ? mInView + 5.2 * symScale : 6.5 * symScale)}
                    fill="#0F172A"
                    stroke="#0F172A"
                    strokeWidth={Number((0.12 * symScale).toFixed(3))}
                    paintOrder="stroke"
                    fontSize={Number((3.45 * symScale).toFixed(2))}
                    fontFamily="monospace"
                    fontWeight="400"
                    textAnchor="start"
                    dominantBaseline="central"
                  >
                    {isFirstAngle ? "HP – Top View" : "VP – Front View"}
                  </text>

                  {/* Top-Right Corner: First/Third-Angle Reference Label + ISO Symbol */}
                  <g>
                    <text
                      x={symTrapX - 8 * symScale}
                      y={symY}
                      fill="#0F172A"
                      stroke="#0F172A"
                      strokeWidth={Number((0.12 * symScale).toFixed(3))}
                      paintOrder="stroke"
                      fontSize={Number((3.4 * symScale).toFixed(2))}
                      fontFamily="monospace"
                      fontWeight="400"
                      textAnchor="end"
                      dominantBaseline="central"
                    >
                      {isFirstAngle ? "First-Angle Projection" : "Third-Angle Projection"}
                    </text>

                    {/* ISO Projection Symbol: Frustum + Concentric Circles */}
                    {isFirstAngle ? (
                      <>
                        {/* First-Angle: Frustum on left, concentric circles on right */}
                        <polygon
                          points={`${symTrapX - 4},${symY - 3.0} ${symTrapX + 3},${symY - 1.7} ${symTrapX + 3},${symY + 1.7} ${symTrapX - 4},${symY + 3.0}`}
                          fill="none"
                          stroke="#334155"
                          strokeWidth={0.4}
                        />
                        <circle cx={symCircleX} cy={symY} r={3.0} fill="none" stroke="#334155" strokeWidth={0.4} />
                        <circle cx={symCircleX} cy={symY} r={1.7} fill="none" stroke="#334155" strokeWidth={0.4} />
                      </>
                    ) : (
                      <>
                        {/* Third-Angle: Concentric circles on left, frustum on right */}
                        <circle cx={symTrapX} cy={symY} r={3.0} fill="none" stroke="#334155" strokeWidth={0.4} />
                        <circle cx={symTrapX} cy={symY} r={1.7} fill="none" stroke="#334155" strokeWidth={0.4} />
                        <polygon
                          points={`${symCircleX - 3},${symY - 1.7} ${symCircleX + 4},${symY - 3.0} ${symCircleX + 4},${symY + 3.0} ${symCircleX - 3},${symY + 1.7}`}
                          fill="none"
                          stroke="#334155"
                          strokeWidth={0.4}
                        />
                      </>
                    )}
                    <line
                      x1={symTrapX - 5.5}
                      y1={symY}
                      x2={symCircleX + 5.5}
                      y2={symY}
                      stroke="#64748B"
                      strokeWidth={0.25}
                      strokeDasharray="2.2 1.0 0.6 1.0"
                    />
                  </g>

                  {activeView === "combined" && hasSide && (
                    <g>
                      <line
                        x1={sideOffsetX - 24}
                        y1={legendBoxData && legendBoxData.x < sideOffsetX - 18 ? legendBoxData.y + legendBoxData.h + 4 : sheetFrame.y + mInView + 13}
                        x2={sideOffsetX - 24}
                        y2={examSheet ? Math.min(sheetFrame.y + sheetFrame.h - mInView - 11, tbYView - 3) : sheetFrame.y + sheetFrame.h - 11}
                        stroke="#64748B"
                        strokeWidth={0.32}
                        strokeDasharray="3.5 2.5"
                      />
                      <text
                        x={sideOffsetX - 18}
                        y={examSheet ? Math.min(sheetFrame.y + sheetFrame.h - mInView - 5.2 * symScale, tbYView - 4.5 * symScale) : sheetFrame.y + sheetFrame.h - 6.5 * symScale}
                        fill="#0F172A"
                        stroke="#0F172A"
                        strokeWidth={0.12}
                        paintOrder="stroke"
                        fontSize={3.45}
                        fontFamily="monospace"
                        fontWeight="400"
                      >
                        Side View (Profile)
                      </text>
                    </g>
                  )}
                </>
              )}
            </g>
          )}

          {nonPointElements.map((el, i) => renderNonPointElement(el, i))}

          {/* Label-Free Colour-Coded Point Markers (Exact Coordinates; Concentric Rings if Coincident) */}
          {placedAnnotations.map((ann) => {
            const root = normalizePointRoot(ann.label);
            const isHighlighted =
              selectedPoint !== null &&
              (selectedPoint.canonicalId === ann.canonicalId ||
                selectedPoint.label === ann.label ||
                (root.length > 0 && selectedPoint.root === root));

            const selectThis = (e: React.MouseEvent) => {
              e.stopPropagation();
              setSelectedPoint((prev) =>
                prev?.canonicalId === ann.canonicalId && prev?.view === ann.view
                  ? null
                  : {
                      label: ann.label,
                      root,
                      view: ann.view,
                      coords: ann.origPos,
                      color: ann.color,
                      colorName: ann.colorName,
                      pointDisplay: ann.pointDisplay,
                      canonicalId: ann.canonicalId,
                    }
              );
            };

            const baseR = (isHighlighted ? 1.45 : 1.05) * symScale;
            const ringR = (1.05 + ann.overlapTier * 0.72) * symScale;

            return (
              <g
                key={`ann_${ann.idx}_${ann.canonicalId}_${ann.label}`}
                onClick={selectThis}
                className="cursor-pointer"
              >
                {ann.overlapTier === 0 ? (
                  <circle
                    cx={ann.pos[0]}
                    cy={ann.pos[1]}
                    r={Number(baseR.toFixed(2))}
                    fill={ann.color}
                    stroke="#FFFFFF"
                    strokeWidth={Number((0.28 * symScale).toFixed(3))}
                  />
                ) : (
                  <>
                    <circle
                      cx={ann.pos[0]}
                      cy={ann.pos[1]}
                      r={Number((ringR + 0.14 * symScale).toFixed(2))}
                      fill="none"
                      stroke="#FFFFFF"
                      strokeWidth={Number((0.72 * symScale).toFixed(3))}
                    />
                    <circle
                      cx={ann.pos[0]}
                      cy={ann.pos[1]}
                      r={Number(ringR.toFixed(2))}
                      fill="none"
                      stroke={ann.color}
                      strokeWidth={Number((0.5 * symScale).toFixed(3))}
                    />
                  </>
                )}
                {isHighlighted && (
                  <circle
                    cx={ann.pos[0]}
                    cy={ann.pos[1]}
                    r={Number(((ann.overlapTier > 0 ? ringR : baseR) + 1.45 * symScale).toFixed(2))}
                    fill="none"
                    stroke="#0F172A"
                    strokeWidth={Number((0.42 * symScale).toFixed(3))}
                  />
                )}
                {!ann.suppressInlineLabel && ann.label && (
                  <g pointerEvents="none">
                    {!ann.suppressLeader && (() => {
                      const dxL = ann.labelPos[0] - ann.pos[0];
                      const dyL = ann.labelPos[1] - ann.pos[1];
                      const distL = Math.hypot(dxL, dyL) || 1;
                      const uxL = dxL / distL;
                      const uyL = dyL / distL;
                      const startOffset = (ann.overlapTier > 0 ? ringR : baseR) + 0.35 * symScale;
                      const endOffset = 1.65 * symScale;
                      if (distL <= startOffset + endOffset) return null;
                      return (
                        <line
                          x1={Number((ann.pos[0] + uxL * startOffset).toFixed(2))}
                          y1={Number((ann.pos[1] + uyL * startOffset).toFixed(2))}
                          x2={Number((ann.labelPos[0] - uxL * endOffset).toFixed(2))}
                          y2={Number((ann.labelPos[1] - uyL * endOffset).toFixed(2))}
                          stroke="#475569"
                          strokeWidth={Number((0.26 * symScale).toFixed(3))}
                        />
                      );
                    })()}
                    <text
                      x={Number(ann.labelPos[0].toFixed(2))}
                      y={Number(ann.labelPos[1].toFixed(2))}
                      fill="#0F172A"
                      stroke="#FFFFFF"
                      strokeWidth={Number((0.68 * symScale).toFixed(3))}
                      strokeLinejoin="round"
                      paintOrder="stroke"
                      fontSize={Number(((ann.isTangentOrNormal ? 2.9 : 2.35) * symScale).toFixed(2))}
                      fontFamily="monospace"
                      fontWeight={ann.isTangentOrNormal ? "700" : "600"}
                      textAnchor="middle"
                      dominantBaseline="central"
                    >
                      {ann.label}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Master Corner Legend: COLOUR-CODED POINT IDENTIFICATION */}
          {legendBoxData && legendBoxData.entries.length > 0 && currentStep >= 1 && (
            <g>
              <defs>
                <clipPath id="pointColorLegendClip">
                  <rect
                    x={legendBoxData.x + 0.5}
                    y={legendBoxData.y + 0.5}
                    width={Math.max(8, legendBoxData.w - 1.0)}
                    height={Math.max(8, legendBoxData.h - 1.0)}
                    rx={1.0}
                  />
                </clipPath>
              </defs>
              <rect
                x={legendBoxData.x}
                y={legendBoxData.y}
                width={legendBoxData.w}
                height={legendBoxData.h}
                rx={1.2}
                fill="#FFFFFF"
                fillOpacity={0.98}
                stroke="#0F172A"
                strokeWidth={Number((0.45 * symScale).toFixed(3))}
              />
              <g clipPath="url(#pointColorLegendClip)">
                <text
                  x={legendBoxData.x + legendBoxData.padX}
                  y={legendBoxData.y + legendBoxData.padY}
                  fill="#0F172A"
                  stroke="#0F172A"
                  strokeWidth={Number((0.1 * symScale).toFixed(3))}
                  paintOrder="stroke"
                  fontSize={Number((legendBoxData.fontSize * 0.94).toFixed(2))}
                  fontFamily="monospace"
                  fontWeight="600"
                  textAnchor="start"
                  dominantBaseline="hanging"
                >
                  {legendBoxData.title}
                </text>
                <line
                  x1={legendBoxData.x + legendBoxData.padX}
                  y1={legendBoxData.y + legendBoxData.padY + legendBoxData.headerH - 0.9 * symScale}
                  x2={legendBoxData.x + legendBoxData.w - legendBoxData.padX}
                  y2={legendBoxData.y + legendBoxData.padY + legendBoxData.headerH - 0.9 * symScale}
                  stroke="#CBD5E1"
                  strokeWidth={Number((0.28 * symScale).toFixed(3))}
                />
                {legendBoxData.entries.map((entry, idx) => {
                  const colIdx = Math.floor(idx / legendBoxData.rowsPerCol);
                  const rowIdx = idx % legendBoxData.rowsPerCol;
                  const colX = legendBoxData.x + legendBoxData.padX + colIdx * legendBoxData.colWidth;
                  const rowCy =
                    legendBoxData.y +
                    legendBoxData.padY +
                    legendBoxData.headerH +
                    (rowIdx + 0.5) * legendBoxData.rowStep;
                  const isEntrySelected = selectedPoint?.canonicalId === entry.canonicalId;
                  const matchingAnn = placedAnnotations.find(
                    (a) => a.canonicalId === entry.canonicalId
                  );

                  return (
                    <g
                      key={`leg_${entry.canonicalId}`}
                      className="cursor-pointer"
                      onClick={(e) => {
                        e.stopPropagation();
                        if (!matchingAnn) return;
                        setSelectedPoint((prev) =>
                          prev?.canonicalId === entry.canonicalId
                            ? null
                            : {
                                label: matchingAnn.label,
                                root: normalizePointRoot(matchingAnn.label),
                                view: matchingAnn.view,
                                coords: matchingAnn.origPos,
                                color: entry.hex,
                                colorName: entry.colorName,
                                pointDisplay: entry.pointDisplay,
                                canonicalId: entry.canonicalId,
                              }
                        );
                      }}
                    >
                      {isEntrySelected && (
                        <rect
                          x={colX - 0.8 * symScale}
                          y={rowCy - legendBoxData.rowStep * 0.45}
                          width={legendBoxData.colWidth - 1.2 * symScale}
                          height={legendBoxData.rowStep * 0.9}
                          rx={0.6 * symScale}
                          fill="#EFF6FF"
                        />
                      )}
                      <circle
                        cx={colX + legendBoxData.dotRadius}
                        cy={rowCy}
                        r={legendBoxData.dotRadius}
                        fill={entry.hex}
                        stroke="#0F172A"
                        strokeWidth={Number((0.18 * symScale).toFixed(3))}
                      />
                      <text
                        x={colX + legendBoxData.colorNameOffset}
                        y={rowCy}
                        fill="#0F172A"
                        fontSize={legendBoxData.fontSize}
                        fontFamily="monospace"
                        fontWeight={isEntrySelected ? "700" : "500"}
                        textAnchor="start"
                        dominantBaseline="central"
                      >
                        {entry.colorName}
                      </text>
                      <text
                        x={colX + legendBoxData.eqOffset}
                        y={rowCy}
                        fill="#0F172A"
                        fontSize={legendBoxData.fontSize}
                        fontFamily="monospace"
                        fontWeight="500"
                        textAnchor="middle"
                        dominantBaseline="central"
                      >
                        =
                      </text>
                      <text
                        x={colX + legendBoxData.pointOffset}
                        y={rowCy}
                        fill="#0F172A"
                        fontSize={legendBoxData.fontSize}
                        fontFamily="monospace"
                        fontWeight={isEntrySelected ? "700" : "500"}
                        textAnchor="start"
                        dominantBaseline="central"
                      >
                        {entry.pointDisplay}
                      </text>
                    </g>
                  );
                })}
              </g>
            </g>
          )}

          {/* Universal Empty-Corner CONSTRUCTION DATA Information Box */}
          {infoBoxData && currentStep >= 1 && showLabels && (
            <g pointerEvents="none">
              <defs>
                <clipPath id="constructionDataBoxClip">
                  <rect
                    x={infoBoxData.x + 0.8}
                    y={infoBoxData.y + 0.8}
                    width={Math.max(8, infoBoxData.w - 1.6)}
                    height={Math.max(8, infoBoxData.h - 1.6)}
                    rx={1.2}
                  />
                </clipPath>
              </defs>
              <rect
                x={infoBoxData.x}
                y={infoBoxData.y}
                width={infoBoxData.w}
                height={infoBoxData.h}
                rx={1.4}
                fill="#FFFFFF"
                fillOpacity={0.97}
                stroke="#334155"
                strokeWidth={Number((0.42 * symScale).toFixed(3))}
              />
              <g clipPath="url(#constructionDataBoxClip)">
                <text
                  x={infoBoxData.x + infoBoxData.padX}
                  y={infoBoxData.y + infoBoxData.padY}
                  fill="#0F172A"
                  stroke="#0F172A"
                  strokeWidth={Number((0.1 * symScale).toFixed(3))}
                  paintOrder="stroke"
                  fontSize={Number((infoBoxData.fontSize * 0.94).toFixed(2))}
                  fontFamily="monospace"
                  fontWeight="400"
                  textAnchor="start"
                  dominantBaseline="hanging"
                >
                  {infoBoxData.title}
                </text>
                <line
                  x1={infoBoxData.x + infoBoxData.padX}
                  y1={infoBoxData.y + infoBoxData.padY + infoBoxData.headerH - 1.0 * symScale}
                  x2={infoBoxData.x + infoBoxData.w - infoBoxData.padX}
                  y2={infoBoxData.y + infoBoxData.padY + infoBoxData.headerH - 1.0 * symScale}
                  stroke="#CBD5E1"
                  strokeWidth={Number((0.26 * symScale).toFixed(3))}
                />
                {infoBoxData.rows.map((row, rIdx) => (
                  <React.Fragment key={`const_info_${rIdx}`}>
                    {row.sectionHeader && rIdx > 0 && (
                      <line
                        x1={infoBoxData.x + infoBoxData.padX}
                        y1={infoBoxData.y + infoBoxData.padY + infoBoxData.headerH + rIdx * infoBoxData.rowStep - Math.max(0.45, (infoBoxData.rowStep - infoBoxData.fontSize) * 0.5)}
                        x2={infoBoxData.x + infoBoxData.w - infoBoxData.padX}
                        y2={infoBoxData.y + infoBoxData.padY + infoBoxData.headerH + rIdx * infoBoxData.rowStep - Math.max(0.45, (infoBoxData.rowStep - infoBoxData.fontSize) * 0.5)}
                        stroke="#CBD5E1"
                        strokeWidth={Number((0.24 * symScale).toFixed(3))}
                      />
                    )}
                    <text
                      x={infoBoxData.x + infoBoxData.padX}
                      y={infoBoxData.y + infoBoxData.padY + infoBoxData.headerH + rIdx * infoBoxData.rowStep}
                      fill="#0F172A"
                      stroke="#0F172A"
                      strokeWidth={Number(((row.bold ? 0.1 : 0.05) * symScale).toFixed(3))}
                      paintOrder="stroke"
                      fontSize={row.sectionHeader ? Number((infoBoxData.fontSize * 0.94).toFixed(2)) : infoBoxData.fontSize}
                      fontFamily="monospace"
                      fontWeight="400"
                      textAnchor="start"
                      dominantBaseline="hanging"
                    >
                      {row.text}
                    </text>
                  </React.Fragment>
                ))}
              </g>
            </g>
          )}

          {/* Thin, Professional Black Rectangular Workspace Border Around 2D Sheet */}
          {selectedPoint && (() => {
            const targetAnn =
              placedAnnotations.find(
                (a) => a.canonicalId === selectedPoint.canonicalId && a.view === selectedPoint.view
              ) || placedAnnotations.find((a) => a.canonicalId === selectedPoint.canonicalId);
            if (!targetAnn) return null;
            const badgeText = selectedPoint.pointDisplay || `Point ${selectedPoint.label}`;
            const bFont = Number((2.8 * symScale).toFixed(2));
            const bW = Math.max(24 * symScale, badgeText.length * bFont * 0.64 + 8 * symScale);
            const bH = Number((7.2 * symScale).toFixed(2));
            const bxRaw = targetAnn.pos[0] + 4.5 * symScale;
            const bx =
              bxRaw + bW > sheetFrame.x + sheetFrame.w - 3
                ? Math.max(sheetFrame.x + 3, targetAnn.pos[0] - bW - 4.5 * symScale)
                : bxRaw;
            const byRaw = targetAnn.pos[1] - bH - 3.5 * symScale;
            const by =
              byRaw < sheetFrame.y + 3
                ? targetAnn.pos[1] + 4.2 * symScale
                : byRaw;
            return (
              <g pointerEvents="none">
                <rect
                  x={bx}
                  y={by}
                  width={bW}
                  height={bH}
                  rx={1.4 * symScale}
                  fill="#FFFFFF"
                  fillOpacity={0.96}
                  stroke="#0F172A"
                  strokeWidth={Number((0.42 * symScale).toFixed(3))}
                />
                <circle
                  cx={bx + 3.2 * symScale}
                  cy={by + bH * 0.5}
                  r={Number((1.4 * symScale).toFixed(2))}
                  fill={selectedPoint.color || "#2563EB"}
                  stroke="#0F172A"
                  strokeWidth={Number((0.25 * symScale).toFixed(3))}
                />
                <text
                  x={bx + 6.0 * symScale}
                  y={by + bH * 0.5}
                  fill="#0F172A"
                  fontSize={bFont}
                  fontFamily="monospace"
                  fontWeight="700"
                  textAnchor="start"
                  dominantBaseline="central"
                >
                  {badgeText}
                </text>
              </g>
            );
          })()}

          <rect
            x={sheetFrame.x}
            y={sheetFrame.y}
            width={sheetFrame.w}
            height={sheetFrame.h}
            fill="none"
            stroke="#0F172A"
            strokeWidth={1.25}
            vectorEffect="non-scaling-stroke"
          />

          {/* Section 10 Examination Sheet Inner Margin & Clipped Bottom-Right Title Block */}
          {examSheet && (() => {
            const mIn = mInView;
            const tbW = tbWView;
            const tbH = tbHView;
            const tbX = sheetFrame.x + sheetFrame.w - mIn - tbW;
            const tbY = sheetFrame.y + sheetFrame.h - mIn - tbH;
            const fSz = Number(Math.max(1.95, Math.min(2.65, 2.25 * symScale)).toFixed(2));
            const maxTitleChars = Math.max(10, Math.floor((tbW - 3.6 * symScale) / (fSz * 0.62) - 24));
            const rawTitle = (solution.title || "").trim();
            const shortTitle =
              rawTitle.length > maxTitleChars
                ? `${rawTitle.slice(0, Math.max(6, maxTitleChars - 1))}…`
                : rawTitle;
            const rfCalc = solution.calculations.find((c) => c.label.toLowerCase().includes("scale"));
            const scaleTxt = (rfCalc ? rfCalc.value : "1:1").slice(0, 10);
            const stBadge = solution.explanation?.verification_report?.final_verification_report?.status || (solution.validated ? "VERIFIED" : "ERROR");
            return (
              <g pointerEvents="none">
                <defs>
                  <clipPath id="examTitleBlockClip">
                    <rect x={tbX + 0.5} y={tbY + 0.5} width={Math.max(4, tbW - 1.0)} height={Math.max(4, tbH - 1.0)} />
                  </clipPath>
                </defs>
                <rect
                  x={sheetFrame.x + mIn}
                  y={sheetFrame.y + mIn}
                  width={Math.max(10, sheetFrame.w - 2 * mIn)}
                  height={Math.max(10, sheetFrame.h - 2 * mIn)}
                  fill="none"
                  stroke="#0F172A"
                  strokeWidth={0.65}
                  vectorEffect="non-scaling-stroke"
                />
                <rect
                  x={tbX}
                  y={tbY}
                  width={tbW}
                  height={tbH}
                  fill="#FFFFFF"
                  fillOpacity={0.97}
                  stroke="#0F172A"
                  strokeWidth={0.8}
                  vectorEffect="non-scaling-stroke"
                />
                <line x1={tbX} y1={tbY + tbH * 0.5} x2={tbX + tbW} y2={tbY + tbH * 0.5} stroke="#0F172A" strokeWidth={0.45} vectorEffect="non-scaling-stroke" />
                <line x1={tbX + tbW * 0.58} y1={tbY + tbH * 0.5} x2={tbX + tbW * 0.58} y2={tbY + tbH} stroke="#0F172A" strokeWidth={0.45} vectorEffect="non-scaling-stroke" />
                <g clipPath="url(#examTitleBlockClip)">
                  <text
                    x={tbX + 1.8 * symScale}
                    y={tbY + tbH * 0.27}
                    fill="#0F172A"
                    fontSize={fSz}
                    fontFamily="monospace"
                    dominantBaseline="central"
                  >
                    {`JEETU DRAFTING STUDIO | ${shortTitle}`}
                  </text>
                  <text
                    x={tbX + 1.8 * symScale}
                    y={tbY + tbH * 0.75}
                    fill="#0F172A"
                    fontSize={fSz}
                    fontFamily="monospace"
                    dominantBaseline="central"
                  >
                    {`SCALE ${scaleTxt} | MM | ${isFirstAngle ? "1ST ANG" : "3RD ANG"}`}
                  </text>
                  <text
                    x={tbX + tbW * 0.61}
                    y={tbY + tbH * 0.75}
                    fill="#0F172A"
                    fontSize={fSz}
                    fontFamily="monospace"
                    dominantBaseline="central"
                  >
                    {`STATUS: ${stBadge}`}
                  </text>
                </g>
              </g>
            );
          })()}
        </svg>
        </div>

        {/* Dedicated Non-Overlapping Point Inspector Bar (Zero Canvas Overlay) */}
        {selectedPoint && (
          <div
            className="shrink-0 border-t border-[#93C5FD] bg-[#EFF6FF] px-2.5 py-1 text-[10.5px] sm:text-[11px] font-mono text-[#0F172A] flex items-center justify-between gap-2"
            onPointerDown={(e) => e.stopPropagation()}
          >
            <span className="truncate flex items-center gap-1.5">
              {selectedPoint.color && (
                <span
                  className="inline-block w-2.5 h-2.5 rounded-full border border-[#0F172A] shrink-0"
                  style={{ backgroundColor: selectedPoint.color }}
                />
              )}
              <span>
                <strong>{selectedPoint.colorName || "Point"}</strong>{" "}
                {selectedPoint.pointDisplay?.includes("=") ? ":" : "="}{" "}
                <strong>{selectedPoint.pointDisplay || `Point ${selectedPoint.label}`}</strong> (
                {selectedPoint.view.toUpperCase()}): ({selectedPoint.coords[0].toFixed(1)},{" "}
                {selectedPoint.coords[1].toFixed(1)}) mm
              </span>
            </span>
            <button
              type="button"
              onClick={() => setSelectedPoint(null)}
              className="text-[#475569] hover:text-[#0F172A] shrink-0 px-1.5 py-0.5 rounded hover:bg-[#DBEAFE]"
              aria-label="Close Point Inspector"
            >
              ×
            </button>
          </div>
        )}

        {/* Dedicated Non-Overlapping CAD Footer: Part 5 Color Legend + Toggles + Zoom/Pan/Fit */}
        <div
          className="shrink-0 border-t border-[#E2E8F0] bg-[#F8FAFC] px-2 py-1 flex flex-wrap items-center justify-between gap-1.5 text-[10px] font-mono text-[#334155]"
          onPointerDown={(e) => e.stopPropagation()}
        >
          <div className="flex flex-wrap items-center gap-x-2 gap-y-0.5 pointer-events-none">
            {inkMode === "color" ? (
              <>
                <span className="flex items-center gap-1" title="Final Visible Outlines (Black)">
                  <span className="w-2.5 h-[2.5px] inline-block bg-[#0F172A]" /> Final
                </span>
                <span className="flex items-center gap-1" title="Main Construction Lines (Red)">
                  <span className="w-2.5 h-[2px] inline-block bg-[#DC2626]" /> Constr
                </span>
                <span className="hidden sm:flex items-center gap-1" title="Projection Lines (Blue)">
                  <span className="w-2.5 h-0 border-t-[1.5px] border-dotted border-[#2563EB] inline-block" /> Proj
                </span>
                <span className="hidden sm:flex items-center gap-1" title="Auxiliary Lines & Points (Green)">
                  <span className="w-2 h-2 rounded-full inline-block bg-[#059669]" /> Aux
                </span>
                <span className="hidden md:flex items-center gap-1" title="Dimensions (Orange)">
                  <span className="w-2.5 h-[1.5px] inline-block bg-[#EA580C]" /> Dim
                </span>
                <span className="hidden lg:flex items-center gap-1" title="Angular Measurements (Purple)">
                  <span className="w-2.5 h-[1.5px] inline-block bg-[#7C3AED]" /> Angle
                </span>
                <span className="hidden xl:flex items-center gap-1" title="Hidden & Reference Lines (Grey)">
                  <span className="w-2.5 h-0 border-t border-dashed border-[#64748B] inline-block" /> Hid
                </span>
                <span className="hidden xl:flex items-center gap-1" title="Active Animated Step (Cyan)">
                  <span className="w-2.5 h-[2px] inline-block bg-[#0891B2]" /> Active
                </span>
              </>
            ) : (
              <>
                <span className="flex items-center gap-1">
                  <span className="w-3 h-[2px] inline-block bg-[#0F172A]" /> Obj (HB)
                </span>
                <span className="flex items-center gap-1">
                  <span className="w-3 h-0 border-t-[1.5px] border-dashed border-[#475569] inline-block" /> Hid
                </span>
                <span className="hidden sm:flex items-center gap-1">
                  <span className="w-3 h-0 border-t border-dotted border-[#64748B] inline-block" /> Proj (2H)
                </span>
                <span className="hidden sm:flex items-center gap-1">
                  <span className="w-3 h-0 border-t border-dashed border-[#334155] inline-block" /> Dim
                </span>
              </>
            )}
            {solution.topic !== "scales" && (
              <span className="pl-1.5 border-l border-[#E2E8F0] text-[#0F172A]">
                MM
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-0.5 bg-white border border-[#E2E8F0] rounded-md p-0.5 text-[10px] sm:text-[11px] font-mono text-[#0F172A] ml-auto">
            <button
              type="button"
              onClick={() => setShowConstruction((c) => !c)}
              className={`min-h-[28px] px-1.5 py-1 rounded border-r border-[#E2E8F0] text-[10px] font-mono transition-colors ${
                showConstruction
                  ? "bg-[#FEF2F2] text-[#DC2626]"
                  : "bg-white text-[#64748B]"
              }`}
              title="Show or Hide Construction Lines"
            >
              Constr
            </button>
            <button
              type="button"
              onClick={() => setShowAuxiliary((a) => !a)}
              className={`min-h-[28px] px-1.5 py-1 rounded border-r border-[#E2E8F0] text-[10px] font-mono transition-colors ${
                showAuxiliary
                  ? "bg-[#ECFDF5] text-[#059669]"
                  : "bg-white text-[#64748B]"
              }`}
              title="Show or Hide Auxiliary Lines & Points"
            >
              Aux
            </button>
            <button
              type="button"
              onClick={() => setShowGrid((g) => !g)}
              className={`min-h-[28px] px-1.5 py-1 rounded border-r border-[#E2E8F0] text-[10px] font-mono transition-colors ${
                showGrid
                  ? "bg-[#EFF6FF] text-[#1D4ED8]"
                  : "bg-white text-[#64748B]"
              }`}
              title="Toggle Engineering Graph Grid"
            >
              Grid
            </button>
            <button
              type="button"
              onClick={() => setInkMode((m) => (m === "bw" ? "color" : "bw"))}
              className={`min-h-[28px] px-2 py-1 rounded border-r border-[#E2E8F0] text-[10px] font-mono transition-colors ${
                inkMode === "bw"
                  ? "bg-[#0F172A] text-white"
                  : "bg-[#EFF6FF] text-[#1D4ED8] font-semibold"
              }`}
              title="Switch between Learning Color Mode and Monochrome Examination Mode"
            >
              {inkMode === "bw" ? "Exam B&W" : "Learning Color"}
            </button>
            <button
              type="button"
              onClick={() => {
                setExamSheet((prev) => {
                  const next = !prev;
                  if (next) setInkMode("bw");
                  return next;
                });
              }}
              className={`min-h-[28px] px-2 py-1 rounded border-r border-[#E2E8F0] text-[10px] font-mono transition-colors ${
                examSheet
                  ? "bg-[#0F172A] text-white"
                  : "bg-white text-[#475569] hover:text-[#0F172A]"
              }`}
              title="Toggle Examination Sheet Margins & Title Block"
            >
              Exam Sheet
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.min(8, Number((z * 1.25).toFixed(2))))}
              className="min-h-[28px] min-w-[28px] inline-flex items-center justify-center p-1 rounded hover:bg-[#EFF6FF] hover:text-[#2563EB] transition-colors"
              title="Zoom In"
              aria-label="Zoom In"
            >
              <ZoomIn className="w-3.5 h-3.5" />
            </button>
            <button
              type="button"
              onClick={() => setZoom((z) => Math.max(0.25, Number((z * 0.8).toFixed(2))))}
              className="min-h-[28px] min-w-[28px] inline-flex items-center justify-center p-1 rounded hover:bg-[#EFF6FF] hover:text-[#2563EB] transition-colors"
              title="Zoom Out"
              aria-label="Zoom Out"
            >
              <ZoomOut className="w-3.5 h-3.5" />
            </button>
            <span className="hidden xl:inline px-1.5 text-[10px] font-mono text-[#64748B] select-none border-r border-[#E2E8F0]">
              {Math.round(sheetFrame.w)}×{Math.round(sheetFrame.h)}mm
            </span>
            <span className="px-1.5 text-[10px] font-mono text-[#64748B] select-none">
              {Math.round(zoom * 100)}%
            </span>
            <button
              type="button"
              onClick={() => {
                setZoom(1);
                setPan({ x: 0, y: 0 });
              }}
              className="min-h-[28px] px-2 py-1 rounded hover:bg-[#EFF6FF] text-[#2563EB] flex items-center gap-1 transition-colors"
              title="Fit Drawing To Screen"
            >
              <Maximize className="w-3 h-3" />
              <span>Fit</span>
            </button>
            <button
              type="button"
              onClick={() => {
                setZoom(1);
                setPan({ x: 0, y: 0 });
              }}
              className="min-h-[28px] min-w-[28px] inline-flex items-center justify-center p-1 rounded hover:bg-[#F1F5F9] text-[#64748B] hover:text-[#0F172A] transition-colors"
              title="Reset Zoom"
              aria-label="Reset Zoom"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    );
  })
);
