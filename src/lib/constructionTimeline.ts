/**
 * Reusable Construction Timeline, AnimationController & PlaybackController
 * for synchronized 1-operation-per-frame 2D & 3D engineering drafting animations.
 */

import type {
  AtomicConstructionStep,
  ConstructionDefinition,
  GeometrySolution,
} from "@/types/geometry";

export const DEFAULT_PLAYBACK_SPEED = 0.5;
export const PLAYBACK_SPEED_OPTIONS = [0.25, 0.5, 0.75, 1, 1.5, 2] as const;

export interface AnimationFrameState {
  currentFrame: number;
  totalFrames: number;
  hasAtomicTimeline: boolean;
  activeEvent: AtomicConstructionStep | null;
  visibleElementIndices: Set<number>;
  activeElementIndices: Set<number>;
  visiblePointIds: Set<string>;
  visibleLineIds: Set<string>;
  visiblePolygonIds: Set<string>;
  visibleSolidIds: Set<string>;
  visibleDimensionIds: Set<string>;
  visibleAngleIds: Set<string>;
  visibleLabelIds: Set<string>;
  activeLineIds: Set<string>;
}

export function getTotalFrames(solution: GeometrySolution | null): number {
  if (!solution) return 1;
  const tlCount = solution.timeline?.events?.length ?? 0;
  if (tlCount > 0) return tlCount;
  return Math.max(1, solution.steps?.length || 1);
}

export function getActiveTimelineEvent(
  solution: GeometrySolution | null,
  currentFrame: number
): AtomicConstructionStep | null {
  if (!solution) return null;
  const events = solution.timeline?.events;
  if (events && events.length > 0) {
    const clamped = Math.max(1, Math.min(events.length, Math.round(currentFrame)));
    return events[clamped - 1] ?? null;
  }
  const stepObj =
    solution.steps?.find((s) => s.step === currentFrame) ??
    solution.steps?.[Math.max(0, Math.min((solution.steps?.length || 1) - 1, currentFrame - 1))];
  if (!stepObj) return null;
  return {
    frame: currentFrame,
    macro_step: stepObj.step,
    operation_type: "draw_line",
    title: stepObj.title,
    description: stepObj.description,
    action_label: stepObj.action_label || stepObj.title,
    current_point: stepObj.from_point || null,
    current_line: stepObj.to_point || null,
    length_mm: stepObj.length_mm || null,
    angle_deg: stepObj.angle_deg || null,
    formula: stepObj.formula || null,
    target_element_indices: [],
    target_point_ids: [],
    target_line_ids: [],
    target_polygon_ids: [],
    target_solid_ids: [],
    target_dimension_ids: [],
    target_angle_ids: [],
    target_label_ids: [],
  };
}

export class AnimationController {
  static computeFrameState(
    solution: GeometrySolution | null,
    currentFrame: number
  ): AnimationFrameState {
    const visibleElementIndices = new Set<number>();
    const activeElementIndices = new Set<number>();
    const visiblePointIds = new Set<string>();
    const visibleLineIds = new Set<string>();
    const visiblePolygonIds = new Set<string>();
    const visibleSolidIds = new Set<string>();
    const visibleDimensionIds = new Set<string>();
    const visibleAngleIds = new Set<string>();
    const visibleLabelIds = new Set<string>();
    const activeLineIds = new Set<string>();

    if (!solution) {
      return {
        currentFrame: 1,
        totalFrames: 1,
        hasAtomicTimeline: false,
        activeEvent: null,
        visibleElementIndices,
        activeElementIndices,
        visiblePointIds,
        visibleLineIds,
        visiblePolygonIds,
        visibleSolidIds,
        visibleDimensionIds,
        visibleAngleIds,
        visibleLabelIds,
        activeLineIds,
      };
    }

    const events = solution.timeline?.events;
    if (events && events.length > 0) {
      const totalFrames = events.length;
      const clampedFrame = Math.max(1, Math.min(totalFrames, Math.round(currentFrame)));
      for (const ev of events) {
        if (ev.frame > clampedFrame) break;
        const isCurrent = ev.frame === clampedFrame;
        for (const idx of ev.target_element_indices) {
          visibleElementIndices.add(idx);
          if (isCurrent) activeElementIndices.add(idx);
        }
        for (const id of ev.target_point_ids) visiblePointIds.add(id);
        for (const id of ev.target_line_ids) {
          visibleLineIds.add(id);
          if (isCurrent) activeLineIds.add(id);
        }
        for (const id of ev.target_polygon_ids) visiblePolygonIds.add(id);
        for (const id of ev.target_solid_ids) visibleSolidIds.add(id);
        for (const id of ev.target_dimension_ids) visibleDimensionIds.add(id);
        for (const id of ev.target_angle_ids) visibleAngleIds.add(id);
        for (const id of ev.target_label_ids) visibleLabelIds.add(id);
      }

      return {
        currentFrame: clampedFrame,
        totalFrames,
        hasAtomicTimeline: true,
        activeEvent: events[clampedFrame - 1] ?? null,
        visibleElementIndices,
        activeElementIndices,
        visiblePointIds,
        visibleLineIds,
        visiblePolygonIds,
        visibleSolidIds,
        visibleDimensionIds,
        visibleAngleIds,
        visibleLabelIds,
        activeLineIds,
      };
    }

    // Legacy fallback when timeline is absent
    const totalFrames = Math.max(1, solution.steps?.length || 1);
    const clamped = Math.max(1, Math.min(totalFrames, Math.round(currentFrame)));
    solution.projections_2d.forEach((el, idx) => {
      if (el.step <= clamped) {
        visibleElementIndices.add(idx);
        if (el.step === clamped) activeElementIndices.add(idx);
      }
    });
    solution.points.forEach((p) => {
      if (p.step <= clamped) visiblePointIds.add(p.id);
    });
    solution.lines.forEach((l) => {
      if (l.step <= clamped) {
        visibleLineIds.add(l.id);
        if (l.step === clamped) activeLineIds.add(l.id);
      }
    });
    solution.polygons.forEach((p) => {
      if (p.step <= clamped) visiblePolygonIds.add(p.id);
    });
    solution.solids.forEach((s) => {
      if (s.step <= clamped) visibleSolidIds.add(s.id);
    });
    solution.dimensions.forEach((d) => {
      if (d.step <= clamped) visibleDimensionIds.add(d.id);
    });
    solution.angles.forEach((a) => {
      if (a.step <= clamped) visibleAngleIds.add(a.id);
    });
    solution.labels.forEach((l) => {
      if (l.step <= clamped) visibleLabelIds.add(l.id);
    });

    return {
      currentFrame: clamped,
      totalFrames,
      hasAtomicTimeline: false,
      activeEvent: getActiveTimelineEvent(solution, clamped),
      visibleElementIndices,
      activeElementIndices,
      visiblePointIds,
      visibleLineIds,
      visiblePolygonIds,
      visibleSolidIds,
      visibleDimensionIds,
      visibleAngleIds,
      visibleLabelIds,
      activeLineIds,
    };
  }
}

export class PlaybackController {
  static getIntervalMs(speed: number, hasAtomicTimeline: boolean): number {
    const safeSpeed = Math.max(0.25, speed || DEFAULT_PLAYBACK_SPEED);
    // Calibrated so 0.5x = 1.36s per atomic operation (~1x = 0.68s) vs 2.4s macro
    const baseMs = hasAtomicTimeline ? 680 : 2400;
    return Math.round(baseMs / safeSpeed);
  }

  static getProgressPercent(currentFrame: number, totalFrames: number): number {
    if (totalFrames <= 1) return 100;
    const clamped = Math.max(1, Math.min(totalFrames, currentFrame));
    return Math.round((clamped / totalFrames) * 100);
  }

  static getDefinitionSummary(
    solution: GeometrySolution | null
  ): ConstructionDefinition | null {
    return solution?.timeline?.definition ?? null;
  }
}
