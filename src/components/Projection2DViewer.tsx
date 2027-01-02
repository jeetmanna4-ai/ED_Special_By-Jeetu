"use client";

import React, { forwardRef, useMemo, useState, useEffect, useRef } from "react";
import { ZoomIn, ZoomOut, Maximize, RotateCcw } from "lucide-react";
import { GeometrySolution, Projection2DElement } from "@/types/geometry";
import { AnimationController, PlaybackController } from "@/lib/constructionTimeline";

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
  origIdx: number;
  view: string;
  pos: [number, number];
  color: string;
  step: number;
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
      stepAnimMap,
      stepAnimTotal,
      elOrigIdx,
      animFrameState,
      symScale,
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
          stepAnimMap: new Map<number, number>(),
          stepAnimTotal: 0,
          elOrigIdx: new Map<Projection2DElement, number>(),
          animFrameState: computedAnimState,
          symScale: 1,
        };
      }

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

        const annotations: PlacedPointAnnotation[] = [];
        const pointEls = allInView.filter((el) => el.kind === "point");
        pointEls.forEach((el, idx) => {
          const d = el.data as Record<string, unknown>;
          const orig = d.pos as number[];
          const pos = mapPt(orig, el.view);
          const color = resolveWhite2DColor(d.color as string | undefined, undefined, el.view, inkMode);
          expand(pos[0], pos[1]);
          annotations.push({
            idx,
            origIdx: origIdxMap.get(el) ?? -1,
            view: el.view,
            pos,
            color,
            step: el.step,
          });
        });

        for (const el of allInView) {
          const d = el.data as Record<string, unknown>;
          if (el.kind === "line") {
            const s = mapPt(d.start as number[], el.view);
            const e = mapPt(d.end as number[], el.view);
            expand(s[0], s[1]);
            expand(e[0], e[1]);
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

        // Generous margins and expansive professional drawing sheet proportions (zero label/annotation bloat)
        const padX = isExpandedGraphTopic
          ? Math.max(46, geomW * 0.28)
          : Math.max(32, geomW * 0.22);
        const padTop = isExpandedGraphTopic
          ? Math.max(36, geomH * 0.26)
          : showXY
          ? Math.max(28, geomH * 0.22)
          : Math.max(26, geomH * 0.2);
        const padBottom = isExpandedGraphTopic
          ? Math.max(32, geomH * 0.24)
          : showXY
          ? Math.max(28, geomH * 0.22)
          : Math.max(24, geomH * 0.18);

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
        const naturalH = geomH + padTop + padBottom;
        const extraX = Math.max(0, minSheetW - naturalW) / 2;
        const extraY = Math.max(0, minSheetH - naturalH) / 2;

        const frame = {
          x: minX - padX - extraX,
          y: minY - padTop - extraY,
          w: naturalW + 2 * extraX,
          h: naturalH + 2 * extraY,
        };

        const symS = Number(Math.max(1, Math.min(20, frame.w / 340)).toFixed(3));
        const outerPad = Math.max(4, Math.min(frame.w, frame.h) * 0.025);

        const visibleNonPoints = allInView.filter((el) => {
          if (
            el.kind === "point" ||
            el.kind === "callout" ||
            el.kind === "text" ||
            el.kind === "dimension" ||
            el.kind === "angle"
          ) {
            return false;
          }
          const oIdx = origIdxMap.get(el) ?? -1;
          if (!computedAnimState.visibleElementIndices.has(oIdx)) return false;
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
            computedAnimState.activeElementIndices.has(oIdx) &&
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
          placedAnnotations: annotations.filter((a) => {
            if (!computedAnimState.visibleElementIndices.has(a.origIdx)) return false;
            if (!showAuxiliary && (a.color === "#059669" || a.color === "#34d399")) return false;
            return true;
          }),
          stepAnimMap: animOrder,
          stepAnimTotal: animCount,
          elOrigIdx: origIdxMap,
          animFrameState: computedAnimState,
          symScale: symS,
        };
      }, [solution, activeView, currentStep, showXY, showProjectors, showConstruction, showAuxiliary, inkMode]);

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

      return null;
    };

    const xyLeft = sheetFrame.x + 11 * symScale;
    const xyRight = sheetFrame.x + sheetFrame.w - 11 * symScale;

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

          {/* XY Reference Line (Pure Geometrical Reference — Zero Labels or Symbols) */}
          {showXY && currentStep >= 1 && (
            <g>
              <line x1={xyLeft} y1={0} x2={xyRight} y2={0} stroke="#0F172A" strokeWidth={Number((0.48 * symScale).toFixed(3))} />
              {activeView === "combined" && hasSide && (
                <line
                  x1={sideOffsetX - 24}
                  y1={sheetFrame.y + 13}
                  x2={sideOffsetX - 24}
                  y2={sheetFrame.y + sheetFrame.h - 11}
                  stroke="#64748B"
                  strokeWidth={0.32}
                  strokeDasharray="3.5 2.5"
                />
              )}
            </g>
          )}

          {nonPointElements.map((el, i) => renderNonPointElement(el, i))}

          {/* Unlabeled Construction Point Dots */}
          {placedAnnotations.map((ann) => (
            <circle
              key={`ann_${ann.idx}`}
              cx={ann.pos[0]}
              cy={ann.pos[1]}
              r={Number((0.95 * symScale).toFixed(2))}
              fill={ann.color}
            />
          ))}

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

          {/* Examination Sheet Inner Margin (Unlabeled Frame Only) */}
          {examSheet && (() => {
            const mIn = Math.max(2.5, Math.min(4.5, sheetFrame.w * 0.015));
            return (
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
            );
          })()}
        </svg>
        </div>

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
