"use client";

import React, { forwardRef, useMemo, useState, useEffect, useRef } from "react";
import { ZoomIn, ZoomOut, Maximize, RotateCcw } from "lucide-react";
import { GeometrySolution, Projection2DElement } from "@/types/geometry";

interface Projection2DViewerProps {
  solution: GeometrySolution | null;
  currentStep: number;
  isPlaying?: boolean;
  playbackSpeed?: number;
  activeView?: "combined" | "front" | "top" | "side" | "true_shape" | "development";
  showDimensions?: boolean;
  showLabels?: boolean;
  showProjectors?: boolean;
  sheetTheme?: "dark" | "white";
  fitTrigger?: string;
}

interface PlacedPointAnnotation {
  idx: number;
  view: string;
  pos: [number, number];
  origPos: [number, number];
  labelPos: [number, number];
  label: string;
  color: string;
  step: number;
  textAnchor: "start" | "end" | "middle";
}

function normalizePointRoot(lbl: string): string {
  return lbl.replace(/['12\(\)\s]/g, "").toLowerCase();
}

/**
 * Resolve rich, high-contrast engineering colors on a pure white (#FFFFFF) canvas
 * while preserving explicit colored construction lines (blue/green/pink) as-is.
 */
function resolveWhite2DColor(rawColor?: string, style?: string, view?: string): string {
  if (style === "projector") return "#64748B";
  if (style === "section_plane") return "#DC2626";

  if (rawColor) {
    const low = rawColor.toLowerCase();
    const paletteMap: Record<string, string> = {
      "#f8fafc": "#0F172A",
      "#e2e8f0": "#0F172A",
      "#cbd5e1": "#1E293B",
      "#94a3b8": "#475569",
      "#64748b": "#475569",
      "#475569": "#334155",
      "#fbbf24": "#B45309",
      "#fcd34d": "#B45309",
      "#fb923c": "#C2410C",
      "#38bdf8": "#1D4ED8",
      "#0ea5e9": "#0369A1",
      "#f472b6": "#BE185D",
      "#34d399": "#047857",
      "#10b981": "#047857",
      "#a78bfa": "#6D28D9",
      "#f43f5e": "#DC2626",
    };
    if (paletteMap[low]) return paletteMap[low];
    return rawColor;
  }

  if (style === "construction") return "#334155";
  if (view === "front") return "#BE185D";
  if (view === "top") return "#047857";
  if (view === "side") return "#1D4ED8";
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
      showProjectors = true,
      fitTrigger,
    },
    ref
  ) {
    const [zoom, setZoom] = useState(1);
    const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
    const [selectedPoint, setSelectedPoint] = useState<{
      label: string;
      root: string;
      view: string;
      coords: [number, number];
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
        setZoom((z) => Math.min(6, Math.max(0.35, Number((z * factor).toFixed(3)))));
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
      stepAnimMap,
      stepAnimTotal,
      padTopReserved,
    } = useMemo(() => {
      if (!solution) {
        const defaultFrame = { x: -115, y: -115, w: 230, h: 230 };
        return {
          sheetFrame: defaultFrame,
          baseBox: { x: -120, y: -120, w: 240, h: 240 },
          hasSide: false,
          sideOffsetX: 110,
          nonPointElements: [] as Projection2DElement[],
          placedAnnotations: [] as PlacedPointAnnotation[],
          stepAnimMap: new Map<number, number>(),
          stepAnimTotal: 0,
          padTopReserved: 18,
        };
      }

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

        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.kind === "text") {
            const tp = mapPt(d.pos as number[], el.view);
            const txt = (d.text as string) || "";
            placedBoxes.push({ x: tp[0], y: tp[1], w: Math.max(6, txt.length * 2.5), h: 5.5 });
          } else if (el.kind === "dimension") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            const off = Math.abs((d.offset as number) || 14);
            placedBoxes.push({ x: (s[0] + e[0]) / 2, y: (s[1] + e[1]) / 2 - off, w: 20, h: 7 });
          }
        }

        const collides = (bx: number, by: number, bw: number, bh: number, view: string) => {
          if ((view === "front" || view === "top") && by - bh / 2 < 5 && by + bh / 2 > -5) {
            return true;
          }
          for (const ob of placedBoxes) {
            if (
              Math.abs(bx - ob.x) * 2 < bw + ob.w + 3 &&
              Math.abs(by - ob.y) * 2 < bh + ob.h + 2.5
            ) {
              return true;
            }
          }
          return false;
        };

        const pointEls = allInView.filter((el) => el.kind === "point");
        pointEls.forEach((el, idx) => {
          const d = el.data as Record<string, unknown>;
          const orig = d.pos as number[];
          const pos = mapPt(orig, el.view);
          const label = (d.label as string) || "";
          const color = resolveWhite2DColor(d.color as string | undefined, undefined, el.view);
          const vs = viewStats[el.view] || {
            minX: pos[0] - 20,
            maxX: pos[0] + 20,
            minY: pos[1] - 20,
            maxY: pos[1] + 20,
            cx: pos[0],
            cy: pos[1],
          };

          let dx = pos[0] - vs.cx;
          let dy = pos[1] - vs.cy;
          const dist = Math.hypot(dx, dy);
          if (dist < 2.0) {
            dx = -1.0;
            dy = el.view === "top" ? 1.0 : -1.0;
          }
          const baseAng = Math.atan2(dy, dx);
          const bw = Math.max(7, label.length * 2.7);
          const bh = 5.4;

          let chosenPos: [number, number] = [pos[0] + 11 * Math.cos(baseAng), pos[1] + 11 * Math.sin(baseAng)];
          const angleOffsets = [0, 0.35, -0.35, 0.7, -0.7, 1.1, -1.1, Math.PI / 2, -Math.PI / 2];
          const radii = solution.topic === "scales" ? [4.5, 6.5, 9.0, 12.0] : [10, 14.5, 19.5, 25];

          let found = false;
          for (const r of radii) {
            for (const ao of angleOffsets) {
              const ang = baseAng + ao;
              const cx = pos[0] + r * Math.cos(ang);
              const cy = pos[1] + r * Math.sin(ang);
              if (!collides(cx, cy, bw, bh, el.view)) {
                chosenPos = [cx, cy];
                found = true;
                break;
              }
            }
            if (found) break;
          }

          placedBoxes.push({ x: chosenPos[0], y: chosenPos[1], w: bw, h: bh });
          const anchor: "start" | "end" | "middle" =
            chosenPos[0] - pos[0] > 2 ? "start" : chosenPos[0] - pos[0] < -2 ? "end" : "middle";

          annotations.push({
            idx,
            view: el.view,
            pos,
            origPos: [orig[0], orig[1]],
            labelPos: chosenPos,
            label,
            color,
            step: el.step,
            textAnchor: anchor,
          });
        });

        // Compute exact bounding box over ALL rendered geometry + labels + dimension offsets
        let minX = Infinity;
        let maxX = -Infinity;
        let minY = Infinity;
        let maxY = -Infinity;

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
            expand(s[0], s[1]);
            expand(e[0], e[1]);
            expand(s[0] + nx * absOff, s[1] + ny * absOff);
            expand(e[0] + nx * absOff, e[1] + ny * absOff);
            const midX = (s[0] + e[0]) / 2 + nx * absOff;
            const midY = (s[1] + e[1]) / 2 + ny * absOff;
            const dimLbl = (d.label as string) || "";
            const dimHalfW = Math.max(14, dimLbl.length * 2.2);
            expand(midX - dimHalfW, midY - 7);
            expand(midX + dimHalfW, midY + 6);
          } else if (el.kind === "polygon" || el.kind === "hatch_polygon") {
            for (const p of d.points as number[][]) {
              const mp = mapPt(p, el.view);
              expand(mp[0], mp[1]);
            }
          } else if (el.kind === "circle") {
            const c = mapPt((d.center as number[]) || [0, 0], el.view);
            const r = (d.radius as number) || 0;
            expand(c[0] - r, c[1] - r);
            expand(c[0] + r, c[1] + r);
          } else if (el.kind === "text") {
            const tp = mapPt(d.pos as number[], el.view);
            const txt = (d.text as string) || "";
            const fullW = Math.max(10, txt.length * 3.4);
            const halfW = fullW / 2;
            const anchor = (d.textAnchor as string) || "middle";
            if (anchor === "end") {
              expand(tp[0] - fullW, tp[1] - 5);
              expand(tp[0] + 2, tp[1] + 5);
            } else if (anchor === "start") {
              expand(tp[0] - 2, tp[1] - 5);
              expand(tp[0] + fullW, tp[1] + 5);
            } else {
              expand(tp[0] - halfW, tp[1] - 5);
              expand(tp[0] + halfW, tp[1] + 5);
            }
          }
        }
        for (const ann of annotations) {
          expand(ann.pos[0], ann.pos[1]);
          const labelPad = Math.max(8, ann.label.length * 2.5);
          expand(ann.labelPos[0] - labelPad, ann.labelPos[1] - 5);
          expand(ann.labelPos[0] + labelPad, ann.labelPos[1] + 5);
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

        // Generous margins around geometry scaled to the question & construction method
        const padX = isExpandedGraphTopic
          ? Math.max(34, geomW * 0.21)
          : Math.max(22, geomW * 0.14);
        const padTop = isScalesTopic
          ? Math.max(36, geomH * 0.28 + 14)
          : isExpandedGraphTopic
          ? Math.max(26, geomH * 0.21)
          : showXY
          ? Math.max(26, geomH * 0.2)
          : Math.max(18, geomH * 0.14);
        const padBottom = isExpandedGraphTopic
          ? Math.max(24, geomH * 0.19)
          : showXY
          ? Math.max(24, geomH * 0.18)
          : Math.max(16, geomH * 0.12);

        const minSheetW = isExpandedGraphTopic
          ? Math.max(205, boundsMm * 1.55)
          : isScalesTopic
          ? Math.max(195, boundsMm * 1.30)
          : solution.topic === "points"
          ? 130
          : Math.max(165, boundsMm * 1.25);
        const minSheetH = isExpandedGraphTopic
          ? Math.max(150, boundsMm * 1.12)
          : isScalesTopic
          ? 115
          : solution.topic === "points"
          ? 110
          : Math.max(135, boundsMm * 1.00);

        const naturalW = geomW + 2 * padX;
        const naturalH = geomH + padTop + padBottom;
        const extraX = Math.max(0, minSheetW - naturalW) / 2;
        const extraY = Math.max(0, minSheetH - naturalH) / 2;

        const frame = {
          x: minX - padX - extraX,
          y: minY - padTop - extraY,
          w: naturalW + 2 * extraX,
          h: naturalH + 2 * extraY,
        };

        // Viewport viewBox sits slightly outside the black border so the border strokes are 100% visible
        const outerPad = Math.max(4, Math.min(frame.w, frame.h) * 0.025);

        const visibleNonPoints = allInView.filter((el) => {
          if (el.kind === "point" || el.step > currentStep) return false;
          if (el.kind === "line") {
            const st = ((el.data as Record<string, unknown>).style as string) || "solid";
            if ((st === "projector" || st === "construction") && !showProjectors) return false;
          }
          return true;
        });

        const animOrder = new Map<number, number>();
        let animCount = 0;
        visibleNonPoints.forEach((el, i) => {
          if (
            el.step === currentStep &&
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
          placedAnnotations: annotations.filter((a) => a.step <= currentStep),
          stepAnimMap: animOrder,
          stepAnimTotal: animCount,
          padTopReserved: padTop,
        };
      }, [solution, activeView, currentStep, showXY, showProjectors]);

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
        setZoom(Math.min(6, Math.max(0.35, Number((pinchStartZoomRef.current * ratio).toFixed(2)))));
        return;
      }
      if (!draggingRef.current.active) return;
      const dxPx = e.clientX - draggingRef.current.startX;
      const dyPx = e.clientY - draggingRef.current.startY;
      const scale = vbW / 500;
      setPan({
        x: draggingRef.current.origPanX + dxPx * scale,
        y: draggingRef.current.origPanY + dyPx * scale,
      });
    };

    const handlePointerUp = (e: React.PointerEvent) => {
      activePointersRef.current.delete(e.pointerId);
      if (activePointersRef.current.size < 2) {
        pinchStartDistRef.current = null;
      }
      draggingRef.current.active = false;
    };

    const totalSteps = solution.steps?.length || 1;
    const stepAnimating = isPlaying || currentStep < totalSteps;
    const stepWindowMs = 1300 / Math.max(0.25, playbackSpeed);

    const renderNonPointElement = (el: Projection2DElement, idx: number) => {
      const d = el.data as Record<string, unknown>;
      const isCurrent = stepAnimating && el.step === currentStep;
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

        const strokeColor = resolveWhite2DColor(d.color as string | undefined, style, el.view);
        const strokeDasharray =
          style === "dashed"
            ? "2.4 1.6"
            : style === "projector"
            ? "1.2 1.2"
            : style === "dash_dot" || style === "section_plane"
            ? "5.0 1.6 1.1 1.6"
            : undefined;

        const strokeWidth =
          style === "construction"
            ? 0.22
            : style === "projector"
            ? 0.19
            : style === "dashed"
            ? 0.34
            : style === "dash_dot"
            ? 0.26
            : style === "section_plane"
            ? 0.72
            : 0.6;

        const isDashed = Boolean(strokeDasharray);
        const animStyle = isCurrent
          ? ({
              "--normal-stroke": strokeColor,
              "--draw-delay": `${delayMs}ms`,
              "--draw-dur": `${durMs}ms`,
            } as React.CSSProperties)
          : undefined;

        const arrowMarkerForColor = (hex: string): string => {
          const low = hex.toLowerCase();
          if (low === "#dc2626" || low === "#e11d48") return "arrowRed";
          if (low === "#1d4ed8" || low === "#2563eb" || low === "#0369a1") return "arrowBlue";
          if (low === "#047857" || low === "#059669") return "arrowGreen";
          if (low === "#334155" || low === "#0f172a") return "arrowSlate";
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
        const strokeColor = resolveWhite2DColor(d.color as string | undefined, "solid", el.view);
        const fill =
          el.kind === "hatch_polygon"
            ? "url(#hatch45)"
            : d.fill === "none"
            ? "none"
            : `${strokeColor}14`;
        const polyAnimStyle = isCurrent
          ? ({
              "--normal-stroke": strokeColor,
              "--draw-delay": `${delayMs}ms`,
              "--draw-dur": `${durMs}ms`,
            } as React.CSSProperties)
          : undefined;
        return (
          <polygon
            key={`p_${idx}_${animEpoch}`}
            points={ptsStr}
            stroke={strokeColor}
            strokeWidth={0.58}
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
        const pos = toSvg(d.pos as number[], el.view);
        const text = (d.text as string) || "";
        const fillColor = resolveWhite2DColor(d.color as string | undefined, undefined, el.view);
        const fontSize =
          typeof d.fontSize === "number"
            ? Math.max(3.1, Math.min(4.4, d.fontSize * 0.48))
            : 3.7;
        const anchor = (d.textAnchor as "start" | "middle" | "end") || "middle";
        return (
          <text
            key={`txt_${idx}`}
            x={pos[0]}
            y={pos[1]}
            fill={fillColor}
            fontSize={fontSize}
            fontFamily="monospace"
            fontWeight="600"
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
        const label = (d.label as string) || "";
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
        const dimColor = customColor
          ? resolveWhite2DColor(customColor, "solid", el.view)
          : "#B45309";
        const extColor = customColor ? dimColor : "#D97706";
        const isSolidExt = d.extStyle === "solid" || (customColor && customColor.toLowerCase() === "#dc2626");
        const hideExt = d.extStyle === "none";
        const dimMarkerId =
          dimColor.toLowerCase() === "#dc2626"
            ? "arrowRed"
            : dimColor.toLowerCase() === "#1d4ed8"
            ? "arrowBlue"
            : dimColor.toLowerCase() === "#047857"
            ? "arrowGreen"
            : "arrow";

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
                  strokeWidth={isSolidExt ? 0.42 : 0.2}
                  strokeDasharray={isSolidExt ? undefined : "1.4 1.4"}
                />
                <line
                  x1={end[0]}
                  y1={end[1]}
                  x2={e2[0]}
                  y2={e2[1]}
                  stroke={extColor}
                  strokeWidth={isSolidExt ? 0.42 : 0.2}
                  strokeDasharray={isSolidExt ? undefined : "1.4 1.4"}
                />
              </>
            )}
            <line
              x1={s2[0]}
              y1={s2[1]}
              x2={e2[0]}
              y2={e2[1]}
              stroke={dimColor}
              strokeWidth={customColor ? 0.48 : 0.3}
              markerStart={`url(#${dimMarkerId})`}
              markerEnd={`url(#${dimMarkerId})`}
            />
            <text
              x={mid[0]}
              y={mid[1] - 2.8}
              fill={customColor ? dimColor : "#92400E"}
              fontSize={customColor ? 4.1 : 3.9}
              fontFamily="monospace"
              fontWeight="700"
              textAnchor="middle"
            >
              {label}
            </text>
          </g>
        );
      }

      return null;
    };

    const isFirstAngle = solution.projection_convention === "first_angle";
    const xyLeft = sheetFrame.x + 11;
    const xyRight = sheetFrame.x + sheetFrame.w - 11;

    // Top-right ISO Projection Symbol center coordinates inside top header band
    const symY = sheetFrame.y + 7.5;
    const symCircleX = sheetFrame.x + sheetFrame.w - 10;
    const symTrapX = sheetFrame.x + sheetFrame.w - 20;

    const maxSheetDim = Math.max(sheetFrame.w, sheetFrame.h);
    const minorGridMm = maxSheetDim > 480 ? 10 : maxSheetDim > 260 ? 5 : 2;
    const majorGridMm = maxSheetDim > 480 ? 50 : maxSheetDim > 260 ? 20 : 10;

    return (
      <div
        ref={containerRef}
        className="relative w-full h-full overflow-hidden touch-none bg-white"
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
                strokeWidth="0.22"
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
                strokeWidth="0.42"
              />
            </pattern>
            <pattern
              id="hatch45"
              width="6"
              height="6"
              patternTransform="rotate(45 0 0)"
              patternUnits="userSpaceOnUse"
            >
              <line x1="0" y1="0" x2="0" y2="6" stroke="#D97706" strokeWidth="0.75" />
            </pattern>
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
          </defs>

          {/* Pure white drafting sheet & grid */}
          <rect x={vbX - 500} y={vbY - 500} width={vbW + 1000} height={vbH + 1000} fill="#ffffff" />
          <rect
            x={sheetFrame.x}
            y={sheetFrame.y}
            width={sheetFrame.w}
            height={sheetFrame.h}
            fill="url(#cadGrid2D)"
          />

          {/* XY Reference Line + Well-Separated Corner HP, VP & Projection Symbol */}
          {showXY && currentStep >= 1 && (
            <g>
              <line x1={xyLeft} y1={0} x2={xyRight} y2={0} stroke="#0F172A" strokeWidth={0.55} />
              {showLabels && (
                <>
                  {/* X and Y endpoints clearly flanking XY line */}
                  <text
                    x={xyLeft - 3.5}
                    y={0}
                    fill="#0F172A"
                    fontSize={4.4}
                    fontFamily="monospace"
                    fontWeight="700"
                    textAnchor="end"
                    dominantBaseline="central"
                  >
                    X
                  </text>
                  <text
                    x={xyRight + 3.5}
                    y={0}
                    fill="#0F172A"
                    fontSize={4.4}
                    fontFamily="monospace"
                    fontWeight="700"
                    textAnchor="start"
                    dominantBaseline="central"
                  >
                    Y
                  </text>

                  {/* Top-Left Corner: VP Label clearly separated above XY */}
                  <text
                    x={sheetFrame.x + 5.5}
                    y={sheetFrame.y + 7.5}
                    fill="#BE185D"
                    fontSize={4.0}
                    fontFamily="monospace"
                    fontWeight="700"
                    textAnchor="start"
                    dominantBaseline="central"
                  >
                    {isFirstAngle ? "VP – Front View (Above XY)" : "HP – Top View (Above XY)"}
                  </text>

                  {/* Bottom-Left Corner: HP Label clearly separated below XY */}
                  <text
                    x={sheetFrame.x + 5.5}
                    y={sheetFrame.y + sheetFrame.h - 6.5}
                    fill="#047857"
                    fontSize={4.0}
                    fontFamily="monospace"
                    fontWeight="700"
                    textAnchor="start"
                    dominantBaseline="central"
                  >
                    {isFirstAngle ? "HP – Top View (Below XY)" : "VP – Front View (Below XY)"}
                  </text>

                  {/* Top-Right Corner: First/Third-Angle Reference Label + ISO Symbol */}
                  <g>
                    <text
                      x={symTrapX - 8}
                      y={symY}
                      fill="#334155"
                      fontSize={3.9}
                      fontFamily="monospace"
                      fontWeight="700"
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
                        y1={sheetFrame.y + 13}
                        x2={sideOffsetX - 24}
                        y2={sheetFrame.y + sheetFrame.h - 11}
                        stroke="#64748B"
                        strokeWidth={0.32}
                        strokeDasharray="3.5 2.5"
                      />
                      <text
                        x={sideOffsetX - 21}
                        y={sheetFrame.y + 17}
                        fill="#1D4ED8"
                        fontSize={4.0}
                        fontFamily="monospace"
                        fontWeight="600"
                      >
                        X1
                      </text>
                      <text
                        x={sideOffsetX - 21}
                        y={sheetFrame.y + sheetFrame.h - 12}
                        fill="#1D4ED8"
                        fontSize={4.0}
                        fontFamily="monospace"
                        fontWeight="600"
                      >
                        Y1
                      </text>
                      <text
                        x={sideOffsetX - 11}
                        y={sheetFrame.y + 17}
                        fill="#1D4ED8"
                        fontSize={4.0}
                        fontFamily="monospace"
                        fontWeight="600"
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

          {/* External Point Numbering with Leader Arrows & Interactive Highlighting */}
          {placedAnnotations.map((ann) => {
            const root = normalizePointRoot(ann.label);
            const isHighlighted =
              selectedPoint !== null &&
              (selectedPoint.label === ann.label || (root.length > 0 && selectedPoint.root === root));

            const dx = ann.pos[0] - ann.labelPos[0];
            const dy = ann.pos[1] - ann.labelPos[1];
            const len = Math.hypot(dx, dy) || 1;
            const arrowEnd: [number, number] = [
              ann.pos[0] - (dx / len) * 1.8,
              ann.pos[1] - (dy / len) * 1.8,
            ];

            const selectThis = (e: React.MouseEvent) => {
              e.stopPropagation();
              setSelectedPoint((prev) =>
                prev?.label === ann.label && prev?.view === ann.view
                  ? null
                  : { label: ann.label, root, view: ann.view, coords: ann.origPos }
              );
            };

            return (
              <g
                key={`ann_${ann.idx}_${ann.label}`}
                onClick={selectThis}
                className="cursor-pointer"
              >
                <circle
                  cx={ann.pos[0]}
                  cy={ann.pos[1]}
                  r={isHighlighted ? 1.65 : 0.95}
                  fill={isHighlighted ? "#2563EB" : ann.color}
                />
                {isHighlighted && (
                  <circle
                    cx={ann.pos[0]}
                    cy={ann.pos[1]}
                    r={3.0}
                    fill="none"
                    stroke="#2563EB"
                    strokeWidth={0.45}
                  />
                )}

                {showLabels && ann.label && (
                  <>
                    <line
                      x1={ann.labelPos[0]}
                      y1={ann.labelPos[1]}
                      x2={arrowEnd[0]}
                      y2={arrowEnd[1]}
                      stroke={isHighlighted ? "#2563EB" : "#64748B"}
                      strokeWidth={isHighlighted ? 0.55 : 0.28}
                      markerEnd="url(#leaderArrow)"
                    />
                    <text
                      x={
                        ann.labelPos[0] +
                        (ann.textAnchor === "start" ? 1.5 : ann.textAnchor === "end" ? -1.5 : 0)
                      }
                      y={ann.labelPos[1] + 1.3}
                      fill={isHighlighted ? "#2563EB" : ann.color}
                      fontSize={isHighlighted ? 4.6 : 4.0}
                      fontFamily="monospace"
                      fontWeight="600"
                      textAnchor={ann.textAnchor}
                    >
                      {ann.label}
                    </text>
                  </>
                )}
              </g>
            );
          })}

          {/* Compact Top-Right Corner Given Data Box (Scales Only, Clear of Construction) */}
          {solution.topic === "scales" && currentStep >= 1 && showLabels && (() => {
            const calcByLabel = new Map(solution.calculations.map((c) => [c.label, c]));
            const rfCalc = calcByLabel.get("Representative Fraction (RF)");
            const maxCalc = calcByLabel.get("Maximum Capacity");
            const readCalc = calcByLabel.get("Target Reading");
            const chordTypeCalc = calcByLabel.get("Scale Type");
            const cleanNumStr = (raw: string) => {
              const n = Number(raw);
              return Number.isFinite(n) ? String(n) : raw.trim();
            };

            const cardRows: { text: string; color: string; bold?: boolean }[] = [];
            if (rfCalc || maxCalc) {
              if (solution.method) {
                cardRows.push({ text: `Scale: ${solution.method}`, color: "#0F172A", bold: true });
              }
              if (rfCalc) {
                const rfRatioClean = rfCalc.value.replace(/\s*\([^)]+\)/, "").replace(/\s*:\s*/, "/");
                cardRows.push({ text: `R.F. = ${rfRatioClean}`, color: "#1D4ED8", bold: true });
              }
              if (maxCalc) {
                cardRows.push({
                  text: `Max = ${cleanNumStr(maxCalc.value)} ${maxCalc.unit}`.trim(),
                  color: "#334155",
                });
              }
              if (readCalc) {
                cardRows.push({
                  text: `Mark = ${cleanNumStr(readCalc.value)} ${readCalc.unit}`.trim(),
                  color: "#B91C1C",
                  bold: true,
                });
              }
            } else if (chordTypeCalc) {
              cardRows.push({ text: "Scale: Scale of Chords", color: "#1D4ED8", bold: true });
              cardRows.push({ text: "Range: 0° – 90°", color: "#334155" });
            }

            if (cardRows.length === 0) return null;
            const fSize = Number(Math.max(2.4, Math.min(2.95, sheetFrame.w * 0.0125)).toFixed(2));
            const maxBoxW = sheetFrame.w * 0.42;
            const padInsideX = 2.6;
            const padInsideY = 2.0;
            const charW = fSize * 0.59;
            const maxCharsPerLine = Math.max(20, Math.floor((maxBoxW - 2 * padInsideX) / charW));

            const wrappedRows: { text: string; color: string; bold?: boolean }[] = [];
            for (const row of cardRows) {
              if (row.text.length <= maxCharsPerLine) {
                wrappedRows.push(row);
              } else {
                const words = row.text.split(" ");
                let curLine = "";
                for (const w of words) {
                  const cand = curLine ? `${curLine} ${w}` : w;
                  if (cand.length > maxCharsPerLine && curLine) {
                    wrappedRows.push({ text: curLine, color: row.color, bold: row.bold });
                    curLine = `  ${w}`;
                  } else {
                    curLine = cand;
                  }
                }
                if (curLine) {
                  wrappedRows.push({ text: curLine, color: row.color, bold: row.bold });
                }
              }
            }

            const headerH = fSize + 2.1;
            const rowStep = fSize * 1.32;
            const maxAvailH = Math.max(18, padTopReserved - 4.0);
            const neededH = padInsideY * 2 + headerH + wrappedRows.length * rowStep;
            const scaleFit = Math.min(1, maxAvailH / neededH);
            const effFont = Number((fSize * scaleFit).toFixed(2));
            const effHeaderH = Number((headerH * scaleFit).toFixed(2));
            const effStep = Number((rowStep * scaleFit).toFixed(2));
            const effPadY = Number((padInsideY * scaleFit).toFixed(2));
            const boxH = Number((effPadY * 2 + effHeaderH + wrappedRows.length * effStep).toFixed(2));

            const longestLine = Math.max(...wrappedRows.map((r) => r.text.length), 18);
            const boxW = Number(
              Math.min(maxBoxW, Math.max(46, longestLine * (effFont * 0.59) + padInsideX * 2)).toFixed(2)
            );
            const boxX = Number((sheetFrame.x + sheetFrame.w - boxW - 3.5).toFixed(2));
            const boxY = Number((sheetFrame.y + 3.0).toFixed(2));

            return (
              <g pointerEvents="none">
                <defs>
                  <clipPath id="scaleCalcBoxClip">
                    <rect
                      x={boxX + 0.8}
                      y={boxY + 0.8}
                      width={Math.max(8, boxW - 1.6)}
                      height={Math.max(8, boxH - 1.6)}
                      rx={1.2}
                    />
                  </clipPath>
                </defs>
                <rect
                  x={boxX}
                  y={boxY}
                  width={boxW}
                  height={boxH}
                  rx={1.5}
                  fill="#F8FAFC"
                  fillOpacity={0.98}
                  stroke="#94A3B8"
                  strokeWidth={0.45}
                />
                <g clipPath="url(#scaleCalcBoxClip)">
                  <text
                    x={boxX + padInsideX}
                    y={boxY + effPadY}
                    fill="#0F172A"
                    fontSize={Number((effFont * 0.94).toFixed(2))}
                    fontFamily="monospace"
                    fontWeight="700"
                    textAnchor="start"
                    dominantBaseline="hanging"
                  >
                    GIVEN DATA
                  </text>
                  <line
                    x1={boxX + padInsideX}
                    y1={boxY + effPadY + effHeaderH - 1.1}
                    x2={boxX + boxW - padInsideX}
                    y2={boxY + effPadY + effHeaderH - 1.1}
                    stroke="#CBD5E1"
                    strokeWidth={0.3}
                  />
                  {wrappedRows.map((row, rIdx) => (
                    <text
                      key={`sc_given_${rIdx}`}
                      x={boxX + padInsideX}
                      y={boxY + effPadY + effHeaderH + rIdx * effStep}
                      fill={row.color}
                      fontSize={effFont}
                      fontFamily="monospace"
                      fontWeight={row.bold ? "700" : "500"}
                      textAnchor="start"
                      dominantBaseline="hanging"
                    >
                      {row.text}
                    </text>
                  ))}
                </g>
              </g>
            );
          })()}

          {/* Thin, Professional Black Rectangular Workspace Border Around 2D Sheet */}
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
        </svg>

        {/* Selected Point Inspector Pill */}
        {selectedPoint && (
          <div
            className="absolute top-2.5 right-2.5 px-2.5 py-1 rounded-md bg-[#EFF6FF] border border-[#93C5FD] text-[11px] font-mono text-[#1D4ED8] shadow-sm flex items-center gap-2"
            onPointerDown={(e) => e.stopPropagation()}
          >
            <span>
              Point <strong>{selectedPoint.label}</strong> ({selectedPoint.view.toUpperCase()}): (
              {selectedPoint.coords[0].toFixed(1)}, {selectedPoint.coords[1].toFixed(1)}) mm
            </span>
            <button
              type="button"
              onClick={() => setSelectedPoint(null)}
              className="text-[#475569] hover:text-[#0F172A]"
            >
              ×
            </button>
          </div>
        )}

        {/* Technical Line-Type Legend (Bottom-Left) */}
        <div className="hidden sm:flex items-center gap-3 absolute bottom-2.5 left-2.5 px-2.5 py-1 rounded-md border border-[#E2E8F0] bg-white/95 text-[10px] font-mono text-[#334155] pointer-events-none shadow-2xs">
          <span className="flex items-center gap-1.5">
            <span className="w-3.5 h-[2px] bg-[#1D4ED8] inline-block" /> Object
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3.5 h-0 border-t-[1.5px] border-dashed border-[#475569] inline-block" /> Hidden
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3.5 h-0 border-t border-dotted border-[#64748B] inline-block" /> Projector
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-3.5 h-0 border-t border-dashed border-[#D97706] inline-block" /> Dimension
          </span>
          {solution.topic !== "scales" && (
            <span className="pl-2 border-l border-[#E2E8F0] font-semibold text-[#1D4ED8]">
              ALL DIMENSIONS IN MM
            </span>
          )}
        </div>

        {/* Zoom / Pan / Fit Controls */}
        <div
          className="absolute bottom-2 right-2 flex items-center gap-0.5 bg-white/95 border border-[#E2E8F0] rounded-md p-0.5 sm:p-1 text-[10px] sm:text-[11px] font-mono text-[#0F172A] shadow-sm max-w-[calc(100%-1rem)]"
          onPointerDown={(e) => e.stopPropagation()}
        >
          <button
            type="button"
            onClick={() => setZoom((z) => Math.min(6, Number((z * 1.25).toFixed(2))))}
            className="p-1.5 rounded hover:bg-[#EFF6FF] hover:text-[#2563EB] transition-colors"
            title="Zoom In"
          >
            <ZoomIn className="w-3.5 h-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setZoom((z) => Math.max(0.35, Number((z * 0.8).toFixed(2))))}
            className="p-1.5 rounded hover:bg-[#EFF6FF] hover:text-[#2563EB] transition-colors"
            title="Zoom Out"
          >
            <ZoomOut className="w-3.5 h-3.5" />
          </button>
          <span className="hidden sm:inline px-1.5 text-[10px] font-mono text-[#64748B] select-none border-r border-[#E2E8F0]">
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
            className="px-2 py-1 rounded hover:bg-[#EFF6FF] text-[#2563EB] flex items-center gap-1 font-semibold transition-colors"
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
            className="p-1.5 rounded hover:bg-[#F1F5F9] text-[#64748B] hover:text-[#0F172A] transition-colors"
            title="Reset Zoom"
          >
            <RotateCcw className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    );
  })
);
