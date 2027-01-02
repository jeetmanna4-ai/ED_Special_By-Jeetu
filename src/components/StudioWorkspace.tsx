"use client";

import React, { useState, useEffect, useRef, useCallback, useMemo } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Play,
  Pause,
  SkipBack,
  SkipForward,
  RotateCcw,
  Maximize2,
  Minimize2,
  Download,
  Bookmark,
  PanelLeftClose,
  PanelLeftOpen,
  PanelRightClose,
  PanelRightOpen,
  Camera,
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  MessageSquare,
  Send,
  Columns2,
  SlidersHorizontal,
  ListChecks,
  Square,
  ArrowLeft,
  History,
  ChevronLeft,
  ChevronRight,
  Upload,
  CheckCheck,
} from "lucide-react";
import {
  EDTopic,
  GeometrySolution,
  ViewportVisibility,
} from "@/types/geometry";
import {
  solveGeometry,
  saveSolution,
  interpretQuestionBatch,
  chatWithEngineeringModel,
  ApiRequestError,
} from "@/lib/api";
import {
  QuestionQueueItem,
  QuestionQueueSession,
  buildQuestionQueueFromBatch,
  loadQuestionQueueSession,
  saveQuestionQueueSession,
} from "@/lib/questionQueue";
import { CameraCaptureCropModal } from "./CameraCaptureCropModal";
import {
  AnimationController,
  DEFAULT_PLAYBACK_SPEED,
  PlaybackController,
  getActiveTimelineEvent,
  getTotalFrames,
} from "@/lib/constructionTimeline";
import {
  getMemoryEntry,
  getActiveMemorySession,
  upsertMemoryEntry,
  markMemoryEntrySaved,
  setActiveMemorySessionId,
  StudioView2D,
} from "@/lib/memoryStorage";
import { Viewport3D, Viewport3DHandle } from "./Viewport3D";
import { Projection2DViewer } from "./Projection2DViewer";
import { AutoResizeTextarea } from "./AutoResizeTextarea";
import { VoiceInputButton } from "./VoiceInputButton";
import {
  exportPngDataUrl,
  exportSvgElement,
  exportSvgAsPng,
  exportSolutionPdf,
  exportSolutionDxf,
} from "@/lib/export";
import { assignPointColours } from "@/lib/pointColors";

const TOPIC_DEFAULTS: Record<EDTopic, Record<string, unknown>> = {
  intro: {
    construction_type: "bisect_line",
    length: 80,
    angle_deg: 60,
    sides: 6,
  },
  scales: {
    scale_type: "diagonal",
    rf_numerator: 1,
    rf_denominator: 50,
    max_length_value: 6,
    max_unit: "m",
    target_reading: 4.7,
  },
  conics: {
    conic_type: "ellipse",
    method: "concentric_circle",
    major_axis: 100,
    minor_axis: 60,
    focus_directrix_dist: 50,
    base_width: 80,
    height: 60,
    eccentricity: 1.5,
    point_x: 35,
    point_y: 25,
  },
  curves: {
    curve_type: "cycloid",
    radius: 25,
    directing_radius: 75,
    point_offset: 25,
    rolling_direction: "clockwise",
    initial_position: "contact",
    pitch: 60,
    turns: 1,
    divisions: 12,
    show_tangent_normal: true,
  },
  points: {
    label: "A",
    hp_dist: 30,
    hp_pos: "above",
    vp_dist: 40,
    vp_pos: "in_front",
    convention: "first_angle",
  },
  lines: {
    label_start: "A",
    label_end: "B",
    solve_mode: "true_angles",
    true_length: 70,
    theta_deg: 30,
    phi_deg: 45,
    alpha_deg: 45,
    beta_deg: 60,
    start_hp_dist: 15,
    start_hp_pos: "above",
    start_vp_dist: 20,
    start_vp_pos: "in_front",
    vt_dist: 0,
    vt_pos: "none",
    quadrant: "auto",
    convention: "first_angle",
  },
  planes: {
    shape: "pentagon",
    size: 35,
    width: 50,
    theta_hp_deg: 40,
    phi_vp_deg: 30,
    convention: "first_angle",
  },
  solids: {
    solid_type: "hexagonal_prism",
    base_size: 25,
    height: 60,
    axis_hp_deg: 45,
    axis_vp_deg: 30,
    convention: "first_angle",
  },
  sections: {
    solid_type: "square_pyramid",
    base_size: 35,
    height: 65,
    section_angle_hp_deg: 45,
    section_height_z: 30,
    convention: "first_angle",
  },
  development: {
    solid_type: "cone",
    base_size: 50,
    height: 60,
    cut_angle_deg: 0,
    cut_height_z: 40,
    convention: "first_angle",
  },
  isometric_orthographic: {
    block_type: "l_bracket",
    length: 60,
    width: 40,
    height: 45,
    isometric_mode: "isometric_view",
    convention: "first_angle",
  },
  oblique_auxiliary: {
    mode: "oblique",
    projection_type: "cabinet",
    perspective_type: "two_point",
    length: 60,
    width: 40,
    height: 45,
    aux_angle_deg: 35,
    eye_height: 55,
    station_dist: 80,
    object_angle_deg: 30,
  },
  intersections: {
    intersection_type: "cylinder_cylinder",
    main_size: 50,
    branch_size: 32,
    main_height: 80,
    branch_length: 55,
  },
  mechanisms_gears: {
    mode: "cam_profile",
    motion_type: "simple_harmonic",
    base_radius: 35,
    lift: 24,
    module: 5,
    teeth: 16,
    crank_radius: 22,
    rod_length: 70,
    bolt_diameter: 24,
    thread_pitch: 12,
    plate_thickness: 16,
  },
};

const HP_POS_LABELS: Record<string, string> = {
  above: "Above HP",
  below: "Below HP",
  on: "On HP",
};

const VP_POS_LABELS: Record<string, string> = {
  in_front: "In Front Of VP",
  behind: "Behind VP",
  on: "On VP",
};

const LINE_SOLVE_MODE_LABELS: Record<string, string> = {
  true_angles: "True Angles (θ, φ)",
  apparent_angles: "Apparent Angles (α, β)",
};

const VT_POS_LABELS: Record<string, string> = {
  none: "Not Fixed",
  above: "Above XY",
  below: "Below XY",
  on: "On XY",
};

const QUADRANT_LABELS: Record<string, string> = {
  auto: "Auto (From HP/VP)",
  "1": "1st Quadrant",
  "2": "2nd Quadrant",
  "3": "3rd Quadrant",
  "4": "4th Quadrant",
};

function normalizeHpPosValue(raw: unknown, fallback = "above"): string {
  if (typeof raw !== "string") return fallback;
  const s = raw.trim().toLowerCase().replace(/[-_]+/g, " ");
  if (s.includes("below")) return "below";
  if (s.includes("above")) return "above";
  if (/\b(on|in)\b/.test(s)) return "on";
  return fallback;
}

function normalizeVpPosValue(raw: unknown, fallback = "in_front"): string {
  if (typeof raw !== "string") return fallback;
  const s = raw.trim().toLowerCase().replace(/[-_]+/g, " ");
  if (s.includes("behind") || s.includes("back")) return "behind";
  if (s.includes("front") || s.includes("ahead") || s.includes("before")) return "in_front";
  if (/\b(on|in)\b/.test(s)) return "on";
  return fallback;
}

function normalizeTopicParams(
  targetTopic: EDTopic,
  raw?: Record<string, unknown>
): Record<string, unknown> {
  const merged: Record<string, unknown> = { ...TOPIC_DEFAULTS[targetTopic] };
  if (raw) {
    for (const [k, v] of Object.entries(raw)) {
      if (v !== undefined && v !== null && v !== "") {
        merged[k] = v;
      }
    }
  }
  if (targetTopic === "points") {
    merged.hp_pos = normalizeHpPosValue(merged.hp_pos, "above");
    merged.vp_pos = normalizeVpPosValue(merged.vp_pos, "in_front");
    if (merged.hp_pos === "on") merged.hp_dist = 0;
    if (merged.vp_pos === "on") merged.vp_dist = 0;
  } else if (targetTopic === "lines") {
    merged.start_hp_pos = normalizeHpPosValue(merged.start_hp_pos, "above");
    merged.start_vp_pos = normalizeVpPosValue(merged.start_vp_pos, "in_front");
    merged.solve_mode =
      String(merged.solve_mode || "").toLowerCase() === "apparent_angles"
        ? "apparent_angles"
        : "true_angles";
    if (merged.vt_pos && merged.vt_pos !== "none") {
      merged.vt_pos = normalizeHpPosValue(merged.vt_pos, "below");
    } else {
      merged.vt_pos = "none";
    }
    if (
      merged.quadrant !== undefined &&
      merged.quadrant !== null &&
      merged.quadrant !== "auto"
    ) {
      merged.quadrant = String(merged.quadrant);
    } else {
      merged.quadrant = "auto";
    }
  }
  if (typeof merged.convention === "string") {
    merged.convention = merged.convention.toLowerCase().includes("third")
      ? "third_angle"
      : "first_angle";
  }
  return merged;
}

const VISIBILITY_ACTIVE_CLASSES: Record<keyof ViewportVisibility, string> = {
  hp: "bg-[#ECFDF5] text-[#047857] border-[#6EE7B7]",
  vp: "bg-[#FFF1F2] text-[#BE185D] border-[#FDA4AF]",
  xy: "bg-[#0F172A] text-white border-[#0F172A]",
  projectors: "bg-[#EFF6FF] text-[#1D4ED8] border-[#93C5FD]",
  dimensions: "bg-[#FFFBEB] text-[#B45309] border-[#FCD34D]",
  labels: "bg-[#EEF2FF] text-[#4338CA] border-[#A5B4FC]",
  hiddenEdges: "bg-[#F1F5F9] text-[#0F172A] border-[#94A3B8]",
  axes: "bg-[#EFF6FF] text-[#1D4ED8] border-[#93C5FD]",
};

interface StudioWorkspaceProps {
  initialTopic?: EDTopic;
  initialParams?: Record<string, unknown>;
  initialMissingFields?: string[];
  initialQuestion?: string;
  initialViewMode?: "2d" | "3d" | "split";
  memoryId?: string;
  initialQueueId?: string;
  hasExplicitParams?: boolean;
}

export function StudioWorkspace({
  initialTopic = "points",
  initialParams,
  initialMissingFields = [],
  initialQuestion = "",
  initialViewMode = "split",
  memoryId,
  initialQueueId,
  hasExplicitParams = false,
}: StudioWorkspaceProps) {
  const router = useRouter();
  const [topic, setTopic] = useState<EDTopic>(initialTopic);
  const [params, setParams] = useState<Record<string, unknown>>(() =>
    normalizeTopicParams(initialTopic, initialParams)
  );
  const [originalQuestion, setOriginalQuestion] = useState(initialQuestion);
  const [interpretNotice, setInterpretNotice] = useState<string | null>(null);
  const [missingFields, setMissingFields] = useState<string[]>(initialMissingFields);
  const [solution, setSolution] = useState<GeometrySolution | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [isDesktop, setIsDesktop] = useState(true);

  const [leftOpen, setLeftOpen] = useState(true);
  const [rightOpen, setRightOpen] = useState(true);
  const [mobileTab, setMobileTab] = useState<"canvas" | "controls" | "steps">("canvas");
  const [fullscreen3D, setFullscreen3D] = useState(false);
  const [examMode, setExamMode] = useState(false);
  const [showWhyStep, setShowWhyStep] = useState(false);
  const [showAllPointLabels, setShowAllPointLabels] = useState(false);
  const [exportMenuOpen, setExportMenuOpen] = useState(false);
  const [viewMode, setViewMode] = useState<"2d" | "3d" | "split">(initialViewMode);

  const [chatInput, setChatInput] = useState("");
  const [chatLoading, setChatLoading] = useState(false);
  const [chatMessages, setChatMessages] = useState<
    { role: "user" | "assistant"; text: string; meta?: string }[]
  >([]);

  const [cameraMode, setCameraMode] = useState<"perspective" | "orthographic">(
    "perspective"
  );
  const [visibility, setVisibility] = useState<ViewportVisibility>({
    hp: true,
    vp: true,
    xy: true,
    dimensions: true,
    labels: true,
    projectors: true,
    hiddenEdges: true,
    axes: false,
  });

  const [view2D, setView2D] = useState<
    "combined" | "front" | "top" | "side" | "true_shape" | "development"
  >("combined");

  const [currentStep, setCurrentStep] = useState<number>(1);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState<number>(DEFAULT_PLAYBACK_SPEED);
  const [stepByStep, setStepByStep] = useState<boolean>(false);
  const [paramHistory, setParamHistory] = useState<Record<string, unknown>[]>([]);
  const [paramFuture, setParamFuture] = useState<Record<string, unknown>[]>([]);

  const viewportRef = useRef<Viewport3DHandle | null>(null);
  const svg2DRef = useRef<SVGSVGElement | null>(null);
  const requestSeqRef = useRef<number>(0);
  const activeAbortRef = useRef<AbortController | null>(null);
  const chatAbortRef = useRef<AbortController | null>(null);
  const paramSyncTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const memoryEntryIdRef = useRef<string>("");
  const savedToLibraryRef = useRef<boolean>(false);
  const memoryReadyRef = useRef<boolean>(false);
  const questionEditedRef = useRef<boolean>(false);
  const lastAnalyzedQuestionRef = useRef<string>(initialQuestion.trim());
  const [questionId, setQuestionId] = useState<string>(() => `q_${Date.now()}`);
  const [questionQueue, setQuestionQueue] = useState<QuestionQueueSession | null>(null);
  const [cameraModalOpen, setCameraModalOpen] = useState(false);
  const [batchFinishedNotice, setBatchFinishedNotice] = useState<string | null>(null);
  const questionQueueRef = useRef<QuestionQueueSession | null>(null);
  const batchUploadInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    return () => {
      if (paramSyncTimerRef.current) clearTimeout(paramSyncTimerRef.current);
      activeAbortRef.current?.abort("unmount");
      chatAbortRef.current?.abort("unmount");
    };
  }, []);

  const runSolve = useCallback(
    async (
      t: EDTopic,
      p: Record<string, unknown>,
      existingReqId?: number,
      qText?: string,
      opts?: {
        preserveView2D?: StudioView2D;
        restoreStep?: number;
        preserveSpeed?: boolean;
        signal?: AbortSignal;
      }
    ) => {
      const isTopLevel = existingReqId === undefined;
      const reqId = existingReqId ?? ++requestSeqRef.current;
      let ac: AbortController | null = null;
      if (!opts?.signal) {
        if (isTopLevel) {
          activeAbortRef.current?.abort("superseded");
        }
        ac = new AbortController();
        activeAbortRef.current = ac;
      }
      const sig = opts?.signal || ac?.signal;
      setLoading(true);
      setError(null);
      try {
        const cleanParams: Record<string, unknown> = { ...p };
        if (cleanParams.vt_pos === "none" || cleanParams.vt_pos === undefined) {
          delete cleanParams.vt_dist;
          delete cleanParams.vt_pos;
        }
        if (cleanParams.quadrant === "auto" || cleanParams.quadrant === undefined) {
          delete cleanParams.quadrant;
        } else {
          const qNum = Number(cleanParams.quadrant);
          if (Number.isFinite(qNum) && qNum >= 1 && qNum <= 4) {
            cleanParams.quadrant = qNum;
          } else {
            delete cleanParams.quadrant;
          }
        }
        const sol = await solveGeometry(t, cleanParams, qText || undefined, sig);
        if (reqId !== requestSeqRef.current || sig?.aborted) return;
        setSolution(sol);
        setQuestionId(`q_${reqId}_${Date.now()}`);
        const totalFrames = getTotalFrames(sol);
        if (typeof opts?.restoreStep === "number" && opts.restoreStep >= 1) {
          setCurrentStep(Math.min(totalFrames, opts.restoreStep));
        } else {
          // Immediately render complete final construction on both 2D & 3D sheets upon solving
          setCurrentStep(totalFrames);
        }
        if (!opts?.preserveSpeed && typeof opts?.restoreStep !== "number") {
          setSpeed(DEFAULT_PLAYBACK_SPEED);
        }
        setPlaying(false);
        const targetView2D: StudioView2D = opts?.preserveView2D
          ? opts.preserveView2D
          : t === "development"
          ? "development"
          : "combined";
        setView2D(targetView2D);

        if (questionQueueRef.current) {
          const qCur = questionQueueRef.current;
          const idx = qCur.activeIndex;
          if (idx >= 0 && idx < qCur.items.length) {
            const nextItems = qCur.items.map((item, i) =>
              i === idx
                ? {
                    ...item,
                    topic: t,
                    parameters: cleanParams,
                    solution: sol,
                    currentStep: totalFrames,
                    view2D: targetView2D,
                    error: null,
                  }
                : item
            );
            const updatedQ: QuestionQueueSession = {
              ...qCur,
              items: nextItems,
              updatedAt: new Date().toISOString(),
            };
            questionQueueRef.current = updatedQ;
            setQuestionQueue(updatedQ);
            saveQuestionQueueSession(updatedQ);
          }
        }
      } catch (e: unknown) {
        if (e instanceof ApiRequestError && e.category === "cancelled") return;
        if (reqId !== requestSeqRef.current) return;
        setSolution(null);
        setError(e instanceof Error ? e.message : "Failed to compute geometry");
      } finally {
        if (reqId === requestSeqRef.current) {
          setLoading(false);
        }
      }
    },
    []
  );

  useEffect(() => {
    if (typeof window === "undefined") return;
    const mq = window.matchMedia("(min-width: 1024px)");
    const syncDesktop = () => setIsDesktop(mq.matches);
    syncDesktop();
    mq.addEventListener("change", syncDesktop);
    return () => mq.removeEventListener("change", syncDesktop);
  }, []);

  useEffect(() => {
    let targetTopic: EDTopic = topic;
    let resolvedParams = params;
    let targetQuestion = originalQuestion;
    let restoreOpts: { preserveView2D?: StudioView2D; restoreStep?: number } | undefined =
      undefined;

    if (typeof window !== "undefined") {
      if (window.innerWidth < 1024) {
        setLeftOpen(false);
        setRightOpen(false);
      }

      const incomingQueue = initialQueueId
        ? loadQuestionQueueSession(initialQueueId)
        : null;
      if (incomingQueue && incomingQueue.items.length > 0) {
        const clampedIdx = Math.max(
          0,
          Math.min(incomingQueue.items.length - 1, incomingQueue.activeIndex || 0)
        );
        const normalizedQueue: QuestionQueueSession = {
          ...incomingQueue,
          activeIndex: clampedIdx,
        };
        questionQueueRef.current = normalizedQueue;
        setQuestionQueue(normalizedQueue);
        const activeItem = normalizedQueue.items[clampedIdx];
        const qTopic = (activeItem.topic || "points") as EDTopic;
        const qParams = normalizeTopicParams(qTopic, activeItem.parameters);
        memoryEntryIdRef.current = `mem_${Date.now()}_${Math.random()
          .toString(36)
          .slice(2, 7)}`;
        savedToLibraryRef.current = false;
        memoryReadyRef.current = true;
        setTopic(qTopic);
        setParams(qParams);
        setOriginalQuestion(activeItem.questionText);
        setInterpretNotice(activeItem.interpretNotice);
        setMissingFields(activeItem.missingFields || []);
        setError(activeItem.error || null);
        setViewMode(initialViewMode || "split");
        lastAnalyzedQuestionRef.current = activeItem.questionText.trim();

        if (activeItem.solution) {
          const cachedSol = activeItem.solution;
          const totalFrames = getTotalFrames(cachedSol);
          setSolution(cachedSol);
          setCurrentStep(activeItem.currentStep ?? totalFrames);
          setView2D(
            activeItem.view2D ||
              (qTopic === "development" ? "development" : "combined")
          );
          setQuestionId(`q_queue_${clampedIdx}_${Date.now()}`);
          return;
        }
        if (activeItem.topic && !activeItem.clarificationNeeded) {
          runSolve(qTopic, qParams, undefined, activeItem.questionText);
        } else {
          setSolution(null);
        }
        return;
      }

      const restored = memoryId
        ? getMemoryEntry(memoryId)
        : !hasExplicitParams
        ? getActiveMemorySession()
        : null;

      if (restored) {
        memoryEntryIdRef.current = restored.id;
        savedToLibraryRef.current = restored.savedToLibrary;
        targetTopic = restored.topic;
        resolvedParams = normalizeTopicParams(restored.topic, restored.parameters);
        targetQuestion = restored.questionText;
        setTopic(restored.topic);
        setParams(resolvedParams);
        setOriginalQuestion(restored.questionText);
        setViewMode(restored.viewMode);
        setCameraMode(restored.cameraMode);
        setChatMessages(restored.chatMessages || []);
        restoreOpts = {
          preserveView2D: restored.view2D,
          restoreStep: restored.currentStep,
        };
      } else {
        memoryEntryIdRef.current = `mem_${Date.now()}_${Math.random()
          .toString(36)
          .slice(2, 7)}`;
        savedToLibraryRef.current = false;
        if (!initialParams) {
          try {
            const raw = window.localStorage.getItem("ed3d_profile");
            if (raw) {
              const parsed = JSON.parse(raw);
              if (
                parsed?.convention === "first_angle" ||
                parsed?.convention === "third_angle"
              ) {
                resolvedParams = { ...params, convention: parsed.convention };
                setParams(resolvedParams);
              }
            }
          } catch {
            // Ignore malformed profile storage
          }
        }
      }
      memoryReadyRef.current = true;
    }

    lastAnalyzedQuestionRef.current = targetQuestion.trim();
    runSolve(targetTopic, resolvedParams, undefined, targetQuestion, restoreOpts);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const persistActiveSession = useCallback(() => {
    if (!memoryReadyRef.current || typeof window === "undefined") return;
    if (!memoryEntryIdRef.current) {
      memoryEntryIdRef.current = `mem_${Date.now()}_${Math.random()
        .toString(36)
        .slice(2, 7)}`;
    }
    const readableTopic = formatOptionLabel(topic);
    upsertMemoryEntry({
      id: memoryEntryIdRef.current,
      kind: "studio",
      title: solution?.title || `${readableTopic} Draft`,
      topic,
      questionText: originalQuestion,
      parameters: params,
      viewMode,
      view2D,
      cameraMode,
      currentStep,
      chatMessages,
      savedToLibrary: savedToLibraryRef.current,
    });
  }, [
    topic,
    originalQuestion,
    params,
    viewMode,
    view2D,
    cameraMode,
    currentStep,
    chatMessages,
    solution,
  ]);

  useEffect(() => {
    if (!memoryReadyRef.current) return;
    const timer = setTimeout(() => {
      persistActiveSession();
    }, 380);
    return () => clearTimeout(timer);
  }, [persistActiveSession]);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const flushNow = () => persistActiveSession();
    window.addEventListener("pagehide", flushNow);
    window.addEventListener("beforeunload", flushNow);
    return () => {
      flushNow();
      window.removeEventListener("pagehide", flushNow);
      window.removeEventListener("beforeunload", flushNow);
    };
  }, [persistActiveSession]);

  useEffect(() => {
    if (!playing || !solution) return;
    const maxStep = getTotalFrames(solution);
    const hasAtomic = Boolean(solution.timeline?.events?.length);
    const intervalMs = PlaybackController.getIntervalMs(speed, hasAtomic);
    if (currentStep >= maxStep) {
      const endTimer = setTimeout(() => {
        setPlaying(false);
      }, intervalMs);
      return () => clearTimeout(endTimer);
    }
    const timer = setTimeout(() => {
      setCurrentStep((s) => Math.min(maxStep, s + 1));
      if (stepByStep) {
        setPlaying(false);
      }
    }, intervalMs);
    return () => clearTimeout(timer);
  }, [playing, currentStep, speed, stepByStep, solution]);

  const handleTopicChange = (newTopic: EDTopic) => {
    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
      paramSyncTimerRef.current = null;
    }
    const nextParams = { ...TOPIC_DEFAULTS[newTopic] };
    savedToLibraryRef.current = false;
    questionEditedRef.current = false;
    setInterpretNotice(null);
    setChatMessages([]);
    setPlaying(false);
    setTopic(newTopic);
    setParams(nextParams);
    runSolve(newTopic, nextParams, undefined, originalQuestion);
  };

  const handleInterpretOnly = async () => {
    await handleGenerateSolution(originalQuestion, true);
  };

  const handleGenerateSolution = async (
    overrideQuestion?: string,
    forceReinterpret = false,
    overrideFiles?: File[]
  ) => {
    const activeQ =
      typeof overrideQuestion === "string" ? overrideQuestion : originalQuestion;
    const trimmedQ = activeQ.trim();
    const hasFiles = Boolean(overrideFiles && overrideFiles.length > 0);
    if (!trimmedQ && !hasFiles) {
      setError("Please enter one or more Engineering Drawing questions (or upload an image/PDF) before clicking Generate.");
      return;
    }
    activeAbortRef.current?.abort("superseded");
    const ac = new AbortController();
    activeAbortRef.current = ac;
    const reqId = ++requestSeqRef.current;
    savedToLibraryRef.current = false;
    setChatMessages([]);
    setPlaying(false);
    setError(null);
    setBatchFinishedNotice(null);

    const needsAnalysis =
      hasFiles ||
      (Boolean(trimmedQ) &&
        (forceReinterpret ||
          questionEditedRef.current ||
          !interpretNotice ||
          trimmedQ !== lastAnalyzedQuestionRef.current ||
          typeof overrideQuestion === "string"));

    if (needsAnalysis) {
      setLoading(true);
      try {
        const batch = await interpretQuestionBatch(
          activeQ,
          overrideFiles,
          undefined,
          ac.signal
        );
        if (reqId !== requestSeqRef.current || ac.signal.aborted) return;

        if (!batch.items || batch.items.length === 0) {
          setSolution(null);
          setError("Could not detect any Engineering Drawing question from the supplied input.");
          setLoading(false);
          return;
        }

        const nextQueue = buildQuestionQueueFromBatch(batch);
        questionQueueRef.current = nextQueue;
        setQuestionQueue(nextQueue);
        saveQuestionQueueSession(nextQueue);

        const first = nextQueue.items[0];
        const firstTopic = (first.topic || topic) as EDTopic;
        const firstParams = first.topic
          ? normalizeTopicParams(firstTopic, first.parameters)
          : normalizeTopicParams(firstTopic, { ...params, ...first.parameters });

        if (first.questionText.trim() !== lastAnalyzedQuestionRef.current) {
          memoryEntryIdRef.current = `mem_${Date.now()}_${Math.random()
            .toString(36)
            .slice(2, 7)}`;
          setActiveMemorySessionId(null);
        }
        lastAnalyzedQuestionRef.current = first.questionText.trim();
        questionEditedRef.current = false;
        setOriginalQuestion(first.questionText);
        setTopic(firstTopic);
        setParams(firstParams);
        setMissingFields(first.missingFields || []);
        setInterpretNotice(first.interpretNotice);

        if (first.clarificationNeeded || !first.topic) {
          setSolution(null);
          setError(
            first.clarificationQuestion ||
              "Question contains missing or contradictory constraints."
          );
          setLoading(false);
          return;
        }

        if (first.solution) {
          const preSol = first.solution;
          const totalFrames = getTotalFrames(preSol);
          const initView2D: StudioView2D =
            firstTopic === "development" ? "development" : "combined";
          setSolution(preSol);
          setView2D(initView2D);
          setCurrentStep(totalFrames);
          setQuestionId(`q_batch_${reqId}_1_${Date.now()}`);
          setLoading(false);
          return;
        }

        await runSolve(firstTopic, firstParams, reqId, first.questionText, {
          signal: ac.signal,
        });
      } catch (e: unknown) {
        if (e instanceof ApiRequestError && e.category === "cancelled") return;
        if (reqId !== requestSeqRef.current) return;
        setError(
          e instanceof Error ? e.message : "Failed to analyze and solve question"
        );
        setLoading(false);
      }
      return;
    }

    await runSolve(topic, params, reqId, activeQ, { signal: ac.signal });
  };

  const navigateToQuestion = async (targetIdx: number) => {
    const qCur = questionQueueRef.current;
    if (!qCur || targetIdx < 0 || targetIdx >= qCur.items.length) return;
    if (targetIdx === qCur.activeIndex) return;

    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
      paramSyncTimerRef.current = null;
    }
    activeAbortRef.current?.abort("question_navigation");
    chatAbortRef.current?.abort("question_navigation");
    const reqId = ++requestSeqRef.current;

    const updatedItems: QuestionQueueItem[] = qCur.items.map((item, idx) =>
      idx === qCur.activeIndex
        ? {
            ...item,
            topic,
            parameters: params,
            questionText: originalQuestion,
            interpretNotice,
            missingFields,
            solution,
            view2D,
            currentStep,
            chatMessages,
            error,
          }
        : item
    );

    const nextQueue: QuestionQueueSession = {
      ...qCur,
      activeIndex: targetIdx,
      items: updatedItems,
      updatedAt: new Date().toISOString(),
    };
    questionQueueRef.current = nextQueue;
    setQuestionQueue(nextQueue);
    saveQuestionQueueSession(nextQueue);

    const targetItem = nextQueue.items[targetIdx];
    const targetTopic = (targetItem.topic || "points") as EDTopic;
    const targetParams = normalizeTopicParams(targetTopic, targetItem.parameters);

    savedToLibraryRef.current = false;
    questionEditedRef.current = false;
    lastAnalyzedQuestionRef.current = targetItem.questionText.trim();
    setPlaying(false);
    setBatchFinishedNotice(null);
    setError(null);
    setSolution(null);
    setChatMessages(targetItem.chatMessages || []);
    setOriginalQuestion(targetItem.questionText);
    setTopic(targetTopic);
    setParams(targetParams);
    setInterpretNotice(targetItem.interpretNotice);
    setMissingFields(targetItem.missingFields || []);
    setQuestionId(`q_nav_${targetIdx + 1}_${Date.now()}`);

    if (targetItem.clarificationNeeded || !targetItem.topic) {
      setError(
        targetItem.clarificationQuestion ||
          targetItem.error ||
          "This question requires additional dimensions or clarification."
      );
      setLoading(false);
      return;
    }

    if (targetItem.solution) {
      const cached = targetItem.solution;
      const totalFrames = getTotalFrames(cached);
      setSolution(cached);
      setCurrentStep(targetItem.currentStep ?? totalFrames);
      setView2D(
        targetItem.view2D ||
          (targetTopic === "development" ? "development" : "combined")
      );
      setLoading(false);
      return;
    }

    await runSolve(targetTopic, targetParams, reqId, targetItem.questionText);
  };

  const handleResetAll = () => {
    // 1. Immediately abort any pending network requests & invalidate in-flight promises (Part 11)
    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
      paramSyncTimerRef.current = null;
    }
    activeAbortRef.current?.abort("reset");
    activeAbortRef.current = null;
    chatAbortRef.current?.abort("reset");
    chatAbortRef.current = null;
    ++requestSeqRef.current;

    memoryEntryIdRef.current = `mem_${Date.now()}_${Math.random()
      .toString(36)
      .slice(2, 7)}`;
    savedToLibraryRef.current = false;
    questionEditedRef.current = false;
    lastAnalyzedQuestionRef.current = "";
    setActiveMemorySessionId(null);
    setLoading(false);
    setChatLoading(false);
    setPlaying(false);
    setCurrentStep(1);
    setSpeed(DEFAULT_PLAYBACK_SPEED);
    setShowWhyStep(false);
    setSaveMsg(null);
    setOriginalQuestion("");
    setInterpretNotice(null);
    setMissingFields([]);
    questionQueueRef.current = null;
    setQuestionQueue(null);
    setBatchFinishedNotice(null);
    setTopic("points");
    setParams({ ...TOPIC_DEFAULTS.points });
    setSolution(null);
    setQuestionId(`q_reset_${Date.now()}`);
    setChatMessages([]);
    setChatInput("");
    setParamHistory([]);
    setParamFuture([]);
    setError(null);
  };

  const handleSave = async () => {
    if (!solution) return;
    try {
      await saveSolution({
        title: solution.title,
        topic: solution.topic,
        question_text: originalQuestion || solution.explanation.given,
        parameters: params,
        solution_data: solution,
      });
      savedToLibraryRef.current = true;
      if (memoryEntryIdRef.current) {
        persistActiveSession();
        markMemoryEntrySaved(memoryEntryIdRef.current);
      }
      setSaveMsg("Saved!");
      setTimeout(() => setSaveMsg(null), 2500);
    } catch {
      setError("Failed to save solution.");
    }
  };

  const handleSendChat = async (e?: React.FormEvent, presetMsg?: string) => {
    if (e) e.preventDefault();
    const userMsg = (presetMsg ?? chatInput).trim();
    if (!userMsg || !solution || chatLoading) return;
    if (!presetMsg) setChatInput("");
    chatAbortRef.current?.abort("superseded");
    const chatAc = new AbortController();
    chatAbortRef.current = chatAc;
    const chatSeq = requestSeqRef.current;
    setChatMessages((prev) => [...prev, { role: "user", text: userMsg }]);
    setChatLoading(true);
    try {
      const compactSummary = {
        title: solution.title,
        method: solution.method,
        projection_convention: solution.projection_convention,
        instruments: solution.instruments,
        calculations: solution.calculations,
        explanation: solution.explanation,
        steps: solution.steps,
      };
      const historySlice = chatMessages
        .slice(-8)
        .map(({ role, text }) => ({ role, text: text.slice(0, 800) }));
      const res = await chatWithEngineeringModel(
        {
          message: userMsg,
          topic,
          parameters: params,
          current_step: currentStep,
          solution_summary: compactSummary,
          history: historySlice,
        },
        chatAc.signal
      );
      if (chatAc.signal.aborted || chatSeq !== requestSeqRef.current) return;
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          meta: `${res.provider} (${res.model})`,
        },
      ]);
      if (res.suggested_parameters || res.suggested_topic) {
        const nextTopic = ((res.suggested_topic as EDTopic) || topic) as EDTopic;
        const nextParams = normalizeTopicParams(
          nextTopic,
          res.suggested_parameters || params
        );
        savedToLibraryRef.current = false;
        questionEditedRef.current = false;
        setParamHistory((h) => [...h.slice(-19), params]);
        setParamFuture([]);
        setTopic(nextTopic);
        setParams(nextParams);
        if (res.mutation_summary && res.mutation_summary.length > 0) {
          setInterpretNotice(`AI Updated: ${res.mutation_summary.join(" · ")}`);
        }
        await runSolve(nextTopic, nextParams, undefined, originalQuestion);
      }
    } catch (err: unknown) {
      if (err instanceof ApiRequestError && err.category === "cancelled") return;
      if (chatSeq !== requestSeqRef.current) return;
      setChatMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text:
            err instanceof Error
              ? err.message
              : "Unable to reach AI chat service.",
        },
      ]);
    } finally {
      if (chatAbortRef.current === chatAc) {
        setChatLoading(false);
      }
    }
  };

  const updateParam = (key: string, val: unknown) => {
    savedToLibraryRef.current = false;
    questionEditedRef.current = false;
    setParamHistory((h) => [...h.slice(-19), params]);
    setParamFuture([]);

    const next: Record<string, unknown> = { ...params, [key]: val };
    delete next.parameter_provenance;

    // Synchronize dependent parameters atomically (Part 10)
    if (topic === "points") {
      if (key === "hp_pos" && val === "on") next.hp_dist = 0;
      if (key === "vp_pos" && val === "on") next.vp_dist = 0;
    } else if (topic === "lines") {
      if (key === "vt_pos" && val === "on") next.vt_dist = 0;
    } else if (topic === "curves") {
      const cType = String(next.curve_type ?? "cycloid");
      const rVal = Math.max(2, Number(next.radius ?? 25) || 25);
      if (key === "curve_type" || key === "radius") {
        if (cType.includes("prolate")) {
          next.point_offset = Number((rVal * 1.4).toFixed(2));
        } else if (cType.includes("curtate")) {
          next.point_offset = Number((rVal * 0.6).toFixed(2));
        } else {
          next.point_offset = rVal;
        }
        if (key === "radius") {
          delete next.tangent_height_mm;
          delete next.tangent_distance_mm;
        }
        if (!cType.includes("cycloid")) {
          delete next.surface_angle_deg;
        }
      }
      if (key === "initial_position" || key === "rolling_direction" || key === "surface_angle_deg") {
        delete next.tangent_height_mm;
        delete next.tangent_at;
      }
      if (key === "divisions" && next.tangent_point_index !== undefined) {
        const divN = Math.max(6, Number(val) || 12);
        if (Number(next.tangent_point_index) > divN) {
          delete next.tangent_point_index;
        }
      }
    }

    setParams(next);
    setPlaying(false);

    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
    }
    const delayMs = typeof val === "string" || typeof val === "boolean" ? 60 : 220;
    paramSyncTimerRef.current = setTimeout(() => {
      paramSyncTimerRef.current = null;
      void runSolve(topic, next, undefined, originalQuestion, {
        preserveView2D: view2D,
        preserveSpeed: true,
      });
    }, delayMs);
  };

  const handleUndoParams = () => {
    if (paramHistory.length === 0) return;
    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
      paramSyncTimerRef.current = null;
    }
    const previous = paramHistory[paramHistory.length - 1];
    setParamHistory((h) => h.slice(0, -1));
    setParamFuture((f) => [params, ...f.slice(0, 19)]);
    setParams(previous);
    void runSolve(topic, previous, undefined, originalQuestion, {
      preserveView2D: view2D,
      preserveSpeed: true,
    });
  };

  const handleRedoParams = () => {
    if (paramFuture.length === 0) return;
    if (paramSyncTimerRef.current) {
      clearTimeout(paramSyncTimerRef.current);
      paramSyncTimerRef.current = null;
    }
    const next = paramFuture[0];
    setParamFuture((f) => f.slice(1));
    setParamHistory((h) => [...h.slice(-19), params]);
    setParams(next);
    void runSolve(topic, next, undefined, originalQuestion, {
      preserveView2D: view2D,
      preserveSpeed: true,
    });
  };

  const handleBack = () => {
    persistActiveSession();
    if (typeof window !== "undefined" && window.history.length > 1) {
      router.back();
    } else {
      router.push("/");
    }
  };

  const maxSteps = getTotalFrames(solution);
  const animStateStudio = useMemo(
    () => AnimationController.computeFrameState(solution, currentStep),
    [solution, currentStep]
  );
  const pointColorRegistry = useMemo(
    () => assignPointColours(solution),
    [solution]
  );
  const visiblePointRows = useMemo(() => {
    if (!solution)
      return [] as {
        label: string;
        view: string;
        coords: number[];
        color: string;
        colorName: string;
        pointDisplay: string;
      }[];
    const rows: {
      label: string;
      view: string;
      coords: number[];
      color: string;
      colorName: string;
      pointDisplay: string;
    }[] = [];
    solution.projections_2d.forEach((el, idx) => {
      if (el.kind === "point" && animStateStudio.visibleElementIndices.has(idx)) {
        const d = el.data as Record<string, unknown>;
        const lbl = String(d.label || "").trim();
        const pos = d.pos as number[];
        if (lbl && Array.isArray(pos) && pos.length >= 2) {
          const assigned = pointColorRegistry.getFor2DPoint(el.view, lbl, [
            Number(pos[0]),
            Number(pos[1]),
          ]);
          rows.push({
            label: lbl,
            view: el.view,
            coords: [pos[0], pos[1]],
            color: assigned.hex,
            colorName: assigned.colorName,
            pointDisplay: assigned.pointDisplay,
          });
        }
      }
    });
    return rows;
  }, [solution, animStateStudio, pointColorRegistry]);
  const activeEvent = useMemo(
    () => getActiveTimelineEvent(solution, currentStep),
    [solution, currentStep]
  );
  const activeStepObj =
    solution?.steps.find((s) => s.step === (activeEvent?.macro_step ?? currentStep)) ??
    solution?.steps?.[0];
  const activeStepTelemetry = useMemo(() => {
    if (!solution || (!activeEvent && !activeStepObj)) return null;
    const lengthMm =
      activeEvent?.length_mm ?? activeStepObj?.length_mm ?? null;
    const angleDeg =
      activeEvent?.angle_deg ?? activeStepObj?.angle_deg ?? null;
    const actionLabel =
      activeEvent?.action_label ?? activeStepObj?.action_label ?? activeStepObj?.title ?? "Step";
    return {
      actionLabel,
      lengthMm: lengthMm && !String(lengthMm).includes("mm") ? `${lengthMm} mm` : lengthMm,
      angleDeg: angleDeg && !String(angleDeg).includes("°") ? `${angleDeg}°` : angleDeg,
      fromPoint: activeEvent?.current_point ?? activeStepObj?.from_point,
      toPoint: activeEvent?.current_line ?? activeStepObj?.to_point,
      purpose: activeEvent?.description ?? activeStepObj?.why_required ?? activeStepObj?.description,
      formula: activeEvent?.formula ?? activeStepObj?.formula,
    };
  }, [solution, activeEvent, activeStepObj]);

  const needsExpandedGraph = useMemo(() => {
    if (!solution) return false;
    const methodLow = (solution.method || "").toLowerCase();
    return (
      solution.topic === "conics" ||
      solution.topic === "curves" ||
      solution.topic === "scales" ||
      methodLow.includes("arc") ||
      (solution.bounds_mm || 0) >= 135
    );
  }, [solution]);

  return (
    <div className="w-full flex-none flex flex-col min-h-[calc(100vh-65px)] lg:h-[calc(100dvh-65px)] lg:max-h-[calc(100dvh-65px)] lg:overflow-hidden bg-white text-[#0F172A]">
      {/* Top CAD Toolbar (wraps cleanly so Export always fits inside monitor screen) */}
      <div className="min-h-11 px-2.5 py-1.5 border-b border-[#E2E8F0] bg-[#F8FAFC] flex flex-wrap items-center justify-between gap-1.5 relative z-30 shrink-0">
        <div className="flex items-center gap-1.5 min-w-0">
          <button
            type="button"
            onClick={handleBack}
            className="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-white hover:bg-[#EFF6FF] text-[#0F172A] hover:text-[#1D4ED8] border border-[#CBD5E1] hover:border-[#93C5FD] text-[11px] font-medium transition-colors shrink-0"
            title="Back To Previous Tab"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            <span>Back</span>
          </button>

          <button
            type="button"
            onClick={() => setLeftOpen((o) => !o)}
            className="hidden lg:inline-flex p-1.5 rounded-md hover:bg-[#EFF6FF] text-[#334155] hover:text-[#2563EB] transition-colors shrink-0"
            title="Toggle Parameters Panel"
          >
            {leftOpen ? (
              <PanelLeftClose className="w-4 h-4" />
            ) : (
              <PanelLeftOpen className="w-4 h-4" />
            )}
          </button>

          <span className="hidden sm:inline-block text-[11px] font-mono font-semibold text-[#1D4ED8] px-2 py-1 rounded-md bg-[#EFF6FF] border border-[#BFDBFE] truncate max-w-[140px] xl:max-w-[190px]">
            {solution?.title || "Jeetu Drafting Studio"}
          </span>

          {solution?.validated && (
            <span className="hidden 2xl:inline-flex items-center gap-1 text-[10px] font-mono text-[#047857] px-2 py-0.5 rounded bg-[#ECFDF5] border border-[#A7F3D0] shrink-0">
              <CheckCircle2 className="w-3 h-3" /> Validated
            </span>
          )}

          {/* Segmented View Mode Switcher */}
          <div className="inline-flex items-center rounded-md border border-[#E2E8F0] bg-white p-0.5 text-[11px] font-mono shrink-0">
            <button
              type="button"
              onClick={() => setViewMode("2d")}
              className={`min-h-[26px] px-2.5 py-0.5 rounded transition-colors ${
                viewMode === "2d"
                  ? "bg-[#2563EB] text-white"
                  : "text-[#475569] hover:text-[#1D4ED8]"
              }`}
            >
              2D
            </button>
            <button
              type="button"
              onClick={() => setViewMode("split")}
              className={`hidden md:inline-flex items-center gap-1 min-h-[26px] px-2 py-0.5 rounded transition-colors ${
                viewMode === "split"
                  ? "bg-[#2563EB] text-white"
                  : "text-[#475569] hover:text-[#1D4ED8]"
              }`}
            >
              <Columns2 className="w-3 h-3" />
              Split
            </button>
            <button
              type="button"
              onClick={() => setViewMode("3d")}
              className={`min-h-[26px] px-2.5 py-0.5 rounded transition-colors ${
                viewMode === "3d"
                  ? "bg-[#2563EB] text-white"
                  : "text-[#475569] hover:text-[#1D4ED8]"
              }`}
            >
              3D
            </button>
          </div>
        </div>

        {/* Camera & Export (always inside monitor screen) */}
        <div className="flex flex-wrap items-center gap-1 ml-auto shrink-0 md:order-3">
          <button
            type="button"
            onClick={() =>
              setCameraMode((m) =>
                m === "perspective" ? "orthographic" : "perspective"
              )
            }
            className="min-h-[28px] px-2 py-1 rounded-md text-[11px] font-mono bg-white hover:bg-[#EFF6FF] text-[#0F172A] border border-[#E2E8F0] hover:border-[#93C5FD] flex items-center gap-1 transition-colors"
            title="Switch Camera Projection"
          >
            <Camera className="w-3.5 h-3.5 text-[#2563EB]" />
            <span className="hidden sm:inline">
              {cameraMode === "perspective" ? "Persp" : "Ortho"}
            </span>
          </button>

          <button
            type="button"
            onClick={() => {
              if (solution) {
                setPlaying(false);
                setCurrentStep(1);
              }
              setVisibility({
                hp: true,
                vp: true,
                xy: true,
                dimensions: true,
                labels: true,
                projectors: true,
                hiddenEdges: true,
                axes: false,
              });
              viewportRef.current?.resetCamera();
            }}
            className="min-h-[28px] px-2 py-1 rounded-md bg-white hover:bg-[#F1F5F9] text-[11px] font-mono text-[#0F172A] border border-[#E2E8F0] flex items-center gap-1 transition-colors"
            title="Reset Camera & Visibility"
          >
            <RotateCcw className="w-3 h-3" />
            <span className="hidden xl:inline">Reset</span>
          </button>

          <button
            type="button"
            onClick={() => setFullscreen3D((f) => !f)}
            className="hidden lg:inline-flex p-1.5 rounded-md bg-white hover:bg-[#EFF6FF] text-[#334155] hover:text-[#2563EB] border border-[#E2E8F0] transition-colors"
            title={fullscreen3D ? "Exit Fullscreen" : "Maximize Workspace"}
          >
            {fullscreen3D ? (
              <Minimize2 className="w-3.5 h-3.5" />
            ) : (
              <Maximize2 className="w-3.5 h-3.5" />
            )}
          </button>

          <Link
            href="/memory"
            className="min-h-[28px] inline-flex items-center gap-1 px-2 py-1 rounded-md text-[11px] font-medium bg-[#FFFBEB] hover:bg-[#FEF3C7] text-[#B45309] border border-[#FDE68A] transition-colors"
            title="View Auto-Saved & Unsaved Work In Memory"
          >
            <History className="w-3.5 h-3.5" />
            <span className="hidden lg:inline">Memory</span>
          </Link>

          <button
            type="button"
            onClick={handleSave}
            className="min-h-[28px] px-2 py-1 rounded-md text-[11px] font-medium bg-[#ECFDF5] hover:bg-[#D1FAE5] text-[#047857] border border-[#A7F3D0] flex items-center gap-1 transition-colors"
          >
            <Bookmark className="w-3.5 h-3.5" />
            <span>{saveMsg || "Save"}</span>
          </button>

          <div className="relative">
            <button
              type="button"
              onClick={() => setExportMenuOpen((o) => !o)}
              aria-expanded={exportMenuOpen}
              aria-haspopup="menu"
              className="min-h-[28px] px-2.5 py-1 rounded-md text-[11px] font-medium bg-[#2563EB] hover:bg-[#1D4ED8] text-white flex items-center gap-1 transition-colors shadow-2xs"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Export</span>
            </button>
            {exportMenuOpen && (
              <>
                <div
                  className="fixed inset-0 z-40"
                  onClick={() => setExportMenuOpen(false)}
                  aria-hidden="true"
                />
                <div
                  data-menu="export"
                  role="menu"
                  className="flex flex-col absolute right-0 top-full mt-1 w-48 max-w-[calc(100vw-1rem)] bg-white border border-[#E2E8F0] rounded-md shadow-lg z-50 p-1 text-xs"
                >
                <button
                  type="button"
                  onClick={() => {
                    setExportMenuOpen(false);
                    exportPngDataUrl(
                      viewportRef.current?.capturePng() || null,
                      `${topic}_3d.png`
                    );
                  }}
                  className="text-left px-3 py-2 rounded hover:bg-[#EFF6FF] hover:text-[#1D4ED8] text-[#0F172A]"
                >
                  Export 3D View (PNG)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setExportMenuOpen(false);
                    exportSvgAsPng(svg2DRef.current, `${topic}_2d.png`);
                  }}
                  className="text-left px-3 py-2 rounded hover:bg-[#EFF6FF] hover:text-[#1D4ED8] text-[#0F172A]"
                >
                  Export 2D Drawing (PNG)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setExportMenuOpen(false);
                    exportSvgElement(svg2DRef.current, `${topic}_2d.svg`);
                  }}
                  className="text-left px-3 py-2 rounded hover:bg-[#EFF6FF] hover:text-[#1D4ED8] text-[#0F172A]"
                >
                  Export 2D Vector (SVG)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setExportMenuOpen(false);
                    if (solution) exportSolutionDxf(solution);
                  }}
                  className="text-left px-3 py-2 rounded hover:bg-[#ECFDF5] hover:text-[#047857] text-[#0F172A]"
                >
                  Export CAD (DXF)
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setExportMenuOpen(false);
                    if (solution) {
                      exportSolutionPdf(
                        solution,
                        viewportRef.current?.capturePng() || null,
                        svg2DRef.current
                      );
                    }
                  }}
                  className="text-left px-3 py-2 rounded hover:bg-[#EFF6FF] text-[#2563EB] font-semibold border-t border-[#E2E8F0] mt-1 pt-2"
                >
                  Export Full Plate (PDF)
                </button>
                </div>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setRightOpen((o) => !o)}
            className="hidden lg:inline-flex p-1.5 rounded-md hover:bg-[#EFF6FF] text-[#334155] hover:text-[#2563EB] transition-colors"
            title="Toggle Views & Steps Panel"
          >
            {rightOpen ? (
              <PanelRightClose className="w-4 h-4" />
            ) : (
              <PanelRightOpen className="w-4 h-4" />
            )}
          </button>
        </div>

        {/* Visibility toggles (wraps cleanly at all phone widths including 320px) */}
        <div className="w-full md:w-auto md:order-2 flex flex-wrap items-center gap-1 text-[10px] font-mono pt-1 md:pt-0 border-t border-[#E2E8F0]/70 md:border-t-0">
          {(
            [
              ["hp", "HP"],
              ["vp", "VP"],
              ["xy", "XY"],
              ["projectors", "Proj"],
              ["dimensions", "Dim"],
              ["labels", "Lbl"],
              ["hiddenEdges", "Hidden"],
              ["axes", "Axes"],
            ] as [keyof ViewportVisibility, string][]
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() =>
                setVisibility((v) => ({ ...v, [key]: !v[key] }))
              }
              title={`Toggle ${label}`}
              className={`min-h-[24px] px-2 py-0.5 rounded border shrink-0 transition-colors ${
                visibility[key]
                  ? VISIBILITY_ACTIVE_CLASSES[key]
                  : "bg-white text-[#64748B] border-[#E2E8F0] hover:text-[#0F172A]"
              }`}
            >
              {label}
            </button>
          ))}
          <button
            type="button"
            onClick={() => setShowAllPointLabels((v) => !v)}
            data-testid="toggle-all-point-labelling"
            className={`min-h-[24px] px-2.5 py-0.5 rounded border font-mono text-[10px] font-semibold shrink-0 transition-colors ${
              showAllPointLabels
                ? "bg-[#1D4ED8] text-white border-[#1D4ED8] shadow-2xs"
                : "bg-white text-[#0F172A] border-[#CBD5E1] hover:border-[#2563EB] hover:text-[#1D4ED8]"
            }`}
            title="Show or Hide All Construction Point Labels Across 2D & 3D"
          >
            {showAllPointLabels ? "HIDE ALL POINT LABELLING" : "SHOW ALL POINT LABELLING"}
          </button>
        </div>
      </div>

      {/* Mobile / Tablet Quick Panel Switcher */}
      <div className="lg:hidden grid grid-cols-3 border-b border-[#E2E8F0] bg-white text-[11px] sm:text-xs font-medium shrink-0">
        <button
          type="button"
          onClick={() => setMobileTab("canvas")}
          className={`py-2.5 px-1 flex items-center justify-center gap-1 border-b-2 transition-colors min-w-0 ${
            mobileTab === "canvas"
              ? "border-[#2563EB] text-[#2563EB] bg-[#EFF6FF]/40"
              : "border-transparent text-[#64748B]"
          }`}
        >
          <Square className="w-3.5 h-3.5 shrink-0" />
          <span className="truncate">Workspace</span>
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("controls")}
          className={`py-2.5 px-1 flex items-center justify-center gap-1 border-b-2 transition-colors min-w-0 ${
            mobileTab === "controls"
              ? "border-[#2563EB] text-[#2563EB] bg-[#EFF6FF]/40"
              : "border-transparent text-[#64748B]"
          }`}
        >
          <SlidersHorizontal className="w-3.5 h-3.5 shrink-0" />
          <span className="truncate">Parameters</span>
        </button>
        <button
          type="button"
          onClick={() => setMobileTab("steps")}
          className={`py-2.5 px-1 flex items-center justify-center gap-1 border-b-2 transition-colors min-w-0 ${
            mobileTab === "steps"
              ? "border-[#2563EB] text-[#2563EB] bg-[#EFF6FF]/40"
              : "border-transparent text-[#64748B]"
          }`}
        >
          <ListChecks className="w-3.5 h-3.5 shrink-0" />
          <span className="truncate">Data &amp; Steps</span>
        </button>
      </div>

      {/* Unified Multi-Question Navigation Bar (Always Visible On Mobile & Desktop) */}
      {questionQueue && questionQueue.items.length > 1 && (() => {
        const qTotal = questionQueue.items.length;
        const qIdx = questionQueue.activeIndex;
        const curItem = questionQueue.items[qIdx];
        const isFirstQ = qIdx <= 0;
        const isLastQ = qIdx >= qTotal - 1;
        return (
          <div
            data-testid="multi-question-nav-bar"
            className="px-3 py-2 border-b border-[#BFDBFE] bg-[#EFF6FF] flex flex-wrap items-center justify-between gap-2 shrink-0"
          >
            <div className="flex items-center gap-2 min-w-0">
              <span className="px-2.5 py-1 rounded-md bg-[#1D4ED8] text-white text-[11px] font-mono font-bold tracking-wide shrink-0">
                QUESTION {qIdx + 1} OF {qTotal}
              </span>
              <span
                className="text-xs text-[#1E3A8A] font-medium truncate max-w-[220px] sm:max-w-[440px] lg:max-w-[560px]"
                title={curItem?.questionText}
              >
                {curItem?.questionText}
              </span>
            </div>
            <div className="flex items-center gap-1.5 shrink-0 ml-auto">
              <button
                type="button"
                disabled={isFirstQ || loading}
                onClick={() => void navigateToQuestion(qIdx - 1)}
                className="min-h-[30px] px-2.5 py-1 rounded-md bg-white hover:bg-[#DBEAFE] disabled:opacity-45 disabled:pointer-events-none border border-[#93C5FD] text-[#1D4ED8] text-[11px] font-semibold inline-flex items-center gap-1 transition-colors"
              >
                <ChevronLeft className="w-3.5 h-3.5" />
                <span>PREVIOUS QUESTION</span>
              </button>
              {!isLastQ ? (
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => void navigateToQuestion(qIdx + 1)}
                  className="min-h-[30px] px-3 py-1 rounded-md bg-[#059669] hover:bg-[#047857] disabled:opacity-50 text-white text-[11px] font-semibold inline-flex items-center gap-1 shadow-2xs transition-colors"
                >
                  <span>NEXT QUESTION</span>
                  <ChevronRight className="w-3.5 h-3.5" />
                </button>
              ) : (
                <button
                  type="button"
                  disabled={loading}
                  onClick={() =>
                    setBatchFinishedNotice(
                      `Completed review of all ${qTotal} detected questions. Use PREVIOUS QUESTION to revisit any drawing or Analyze new questions anytime.`
                    )
                  }
                  className="min-h-[30px] px-3 py-1 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-[11px] font-semibold inline-flex items-center gap-1 shadow-2xs transition-colors"
                >
                  <CheckCheck className="w-3.5 h-3.5" />
                  <span>FINISH</span>
                </button>
              )}
            </div>
          </div>
        );
      })()}

      {batchFinishedNotice && (
        <div className="px-3 py-2 border-b border-[#A7F3D0] bg-[#ECFDF5] text-[#065F46] text-xs font-medium flex items-center justify-between gap-2 shrink-0">
          <span>{batchFinishedNotice}</span>
          <button
            type="button"
            onClick={() => setBatchFinishedNotice(null)}
            className="px-2 py-0.5 rounded bg-white border border-[#6EE7B7] text-[11px] shrink-0"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* Main 3-Panel CAD Workspace */}
      <div className="flex-1 flex flex-col lg:flex-row min-h-0 lg:overflow-hidden">
        {/* LEFT PANEL */}
        <aside
          className={`${
            mobileTab === "controls" ? "flex" : "hidden"
          } ${
            leftOpen && !fullscreen3D ? "lg:flex" : "lg:hidden"
          } w-full lg:w-[292px] xl:w-[310px] lg:h-full lg:min-h-0 border-b lg:border-b-0 lg:border-r border-[#E2E8F0] bg-[#F8FAFC] flex-col overflow-y-auto shrink-0`}
        >
          {/* Section A: Original Question */}
          <div className="p-3.5 border-b border-[#E2E8F0] space-y-2.5">
            <div className="flex items-center justify-between gap-1.5">
              <label className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                A. Problem Statement
              </label>
              <div className="flex items-center gap-1 shrink-0">
                <VoiceInputButton
                  compact
                  currentText={originalQuestion}
                  disabled={loading}
                  onTranscript={(combined) => {
                    savedToLibraryRef.current = false;
                    questionEditedRef.current = true;
                    setOriginalQuestion(combined);
                    setInterpretNotice(null);
                    setError(null);
                  }}
                  onAutoSubmit={(spokenQuestion) => handleGenerateSolution(spokenQuestion)}
                  onError={(msg) => setError(msg)}
                />
                <button
                  type="button"
                  onClick={handleResetAll}
                  className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#FFF1F2] hover:bg-[#FFE4E6] text-[#BE123C] border border-[#FECDD3]"
                >
                  Reset
                </button>
              </div>
            </div>
            <AutoResizeTextarea
              minHeightPx={74}
              value={originalQuestion}
              onChange={(e) => {
                savedToLibraryRef.current = false;
                questionEditedRef.current = true;
                setOriginalQuestion(e.target.value);
                setInterpretNotice(null);
                setMissingFields([]);
                setError(null);
              }}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  void handleGenerateSolution(originalQuestion, true);
                }
              }}
              placeholder="Type, paste, or click Mic for an Engineering Drawing question, then click Generate or Auto-Detect..."
              className="w-full rounded-md border px-3 py-2 text-xs leading-relaxed focus:outline-none transition-colors bg-white border-[#CBD5E1] text-[#0F172A] focus:border-[#2563EB]"
            />
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={handleInterpretOnly}
                disabled={loading}
                className="py-2 rounded-md bg-[#EFF6FF] hover:bg-[#DBEAFE] text-[#1D4ED8] border border-[#BFDBFE] text-xs font-medium flex items-center justify-center gap-1.5 transition-colors"
              >
                <Sparkles className="w-3.5 h-3.5" />
                {loading ? "Analyzing..." : "ANALYZE"}
              </button>
              <button
                type="button"
                onClick={() => handleGenerateSolution(originalQuestion, true)}
                disabled={loading}
                className="py-2 rounded-md bg-[#059669] hover:bg-[#047857] text-white text-xs font-medium flex items-center justify-center gap-1.5 transition-colors"
              >
                {loading ? "Solving..." : "GENERATE"}
              </button>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                disabled={loading}
                onClick={() => setCameraModalOpen(true)}
                className="py-1.5 px-2 rounded-md bg-white hover:bg-[#ECFDF5] text-[#047857] border border-[#A7F3D0] text-[11px] font-medium flex items-center justify-center gap-1 transition-colors"
              >
                <Camera className="w-3.5 h-3.5" />
                <span>CAPTURE HIGH CAMERA</span>
              </button>
              <button
                type="button"
                disabled={loading}
                onClick={() => batchUploadInputRef.current?.click()}
                className="py-1.5 px-2 rounded-md bg-white hover:bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] text-[11px] font-medium flex items-center justify-center gap-1 transition-colors"
              >
                <Upload className="w-3.5 h-3.5" />
                <span>Upload Images / PDF</span>
              </button>
              <input
                ref={batchUploadInputRef}
                type="file"
                accept=".jpg,.jpeg,.png,.webp,.pdf"
                multiple
                className="hidden"
                onChange={(e) => {
                  const picked = e.target.files ? Array.from(e.target.files).slice(0, 15) : [];
                  e.target.value = "";
                  if (picked.length > 0) {
                    void handleGenerateSolution("", true, picked);
                  }
                }}
              />
            </div>
            {interpretNotice && (
              <div className="text-[11px] font-mono text-[#047857] bg-[#ECFDF5] border border-[#A7F3D0] rounded px-2.5 py-1.5">
                {interpretNotice}
              </div>
            )}
          </div>

          {error && (
            <div
              role="alert"
              className="m-3 p-3 rounded-md bg-[#FFF1F2] border border-[#FECDD3] text-[#BE123C] text-xs flex flex-col gap-2"
            >
              <div className="flex items-start gap-2">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-[#E11D48]" />
                <span className="whitespace-pre-line font-medium leading-relaxed">{error}</span>
              </div>
              <div className="flex justify-end">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => {
                    if (originalQuestion.trim()) {
                      void handleGenerateSolution(originalQuestion, true);
                    } else {
                      void runSolve(topic, params);
                    }
                  }}
                  className="px-2.5 py-1 rounded bg-white hover:bg-[#FFE4E6] border border-[#FDA4AF] text-[#9F1239] text-[11px] font-semibold transition-colors"
                >
                  Retry Analysis
                </button>
              </div>
            </div>
          )}

          {/* Module & Parameter Controls */}
          <div className="p-3.5 border-b border-[#E2E8F0] space-y-3">
            <div className="flex items-center justify-between gap-2">
              <label className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                Drafting Module
              </label>
              <div className="flex items-center gap-1 text-[10px] font-mono">
                <button
                  type="button"
                  onClick={handleUndoParams}
                  disabled={paramHistory.length === 0}
                  className="px-1.5 py-0.5 rounded bg-white border border-[#E2E8F0] text-[#334155] hover:bg-[#EFF6FF] disabled:opacity-40"
                  title="Undo Parameter Change"
                >
                  Undo
                </button>
                <button
                  type="button"
                  onClick={handleRedoParams}
                  disabled={paramFuture.length === 0}
                  className="px-1.5 py-0.5 rounded bg-white border border-[#E2E8F0] text-[#334155] hover:bg-[#EFF6FF] disabled:opacity-40"
                  title="Redo Parameter Change"
                >
                  Redo
                </button>
              </div>
            </div>
            <div>
              <select
                value={topic}
                onChange={(e) => handleTopicChange(e.target.value as EDTopic)}
                className="w-full rounded-md bg-white border border-[#CBD5E1] px-2.5 py-2 text-xs text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
              >
                <option value="intro">Geometrical Constructions</option>
                <option value="scales">Engineering Scales</option>
                <option value="conics">Conic Sections</option>
                <option value="curves">Engineering Curves</option>
                <option value="points">Projection Of Points</option>
                <option value="lines">Projection Of Straight Lines</option>
                <option value="planes">Projection Of Planes</option>
                <option value="solids">Projection Of Solids</option>
                <option value="sections">Section Of Solids</option>
                <option value="development">Development Of Surfaces</option>
                <option value="isometric_orthographic">Isometric &amp; Orthographic</option>
                <option value="oblique_auxiliary">Oblique &amp; Auxiliary Projections</option>
                <option value="intersections">Intersections Of Solids</option>
                <option value="mechanisms_gears">Cams, Gears &amp; Loci</option>
              </select>
            </div>

            <div className="grid grid-cols-1 min-[360px]:grid-cols-2 gap-2 text-xs">
              {topic === "intro" && (
                <>
                  <ParamSelect
                    label="Construction"
                    value={String(params.construction_type ?? "bisect_line")}
                    options={[
                      "bisect_line",
                      "bisect_angle",
                      "divide_line",
                      "divide_circle",
                      "regular_polygon",
                      "triangle_sss",
                      "triangle_sas",
                      "quadrilateral",
                      "circle_3_points",
                      "inscribed_circle",
                      "tangency",
                      "internal_tangent",
                      "equal_area_triangle",
                      "line_types",
                      "lettering",
                      "transformation",
                    ]}
                    onChange={(v) => updateParam("construction_type", v)}
                  />
                  <ParamNumber label="Length (mm)" value={Number(params.length ?? 80)} onChange={(v) => updateParam("length", v)} />
                  <ParamNumber label="Angle (°)" value={Number(params.angle_deg ?? 60)} onChange={(v) => updateParam("angle_deg", v)} />
                  <ParamNumber label="Sides" value={Number(params.sides ?? 6)} onChange={(v) => updateParam("sides", v)} />
                </>
              )}

              {topic === "scales" && (
                <>
                  <ParamSelect label="Scale Type" value={String(params.scale_type ?? "diagonal")} options={["plain", "diagonal", "vernier", "comparative", "scale_of_chords"]} onChange={(v) => updateParam("scale_type", v)} />
                  <ParamSelect label="Unit" value={String(params.max_unit ?? "m")} options={["km", "hm", "dam", "m", "dm", "cm", "mm", "mi", "yd", "ft", "in"]} onChange={(v) => updateParam("max_unit", v)} />
                  <ParamNumber label="RF Numerator" value={Number(params.rf_numerator ?? 1)} onChange={(v) => updateParam("rf_numerator", v)} />
                  <ParamNumber label="RF Denom (1:N)" value={Number(params.rf_denominator ?? 50)} onChange={(v) => updateParam("rf_denominator", v)} />
                  <ParamNumber label="Max Length" value={Number(params.max_length_value ?? 6)} onChange={(v) => updateParam("max_length_value", v)} />
                  <ParamNumber label="Target Reading" value={Number(params.target_reading ?? 4.7)} onChange={(v) => updateParam("target_reading", v)} />
                </>
              )}

              {topic === "conics" && (
                <>
                  <ParamSelect
                    label="Conic"
                    value={String(params.conic_type ?? "ellipse")}
                    options={["ellipse", "parabola", "hyperbola"]}
                    onChange={(v) => {
                      const validByConic: Record<string, string[]> = {
                        ellipse: ["concentric_circle", "rectangle", "focus_directrix", "arcs_of_circles", "trammel", "tangent_method"],
                        parabola: ["rectangle", "tangent_method", "focus_directrix", "ordinate_method"],
                        hyperbola: ["focus_directrix", "rectangular_hyperbola", "tangent_method"],
                      };
                      const allowed = validByConic[v] || validByConic.ellipse;
                      const curMethod = String(params.method ?? "concentric_circle");
                      savedToLibraryRef.current = false;
                      questionEditedRef.current = false;
                      setParams((prev) => ({
                        ...prev,
                        conic_type: v,
                        method: allowed.includes(curMethod) ? curMethod : allowed[0],
                      }));
                    }}
                  />
                  <ParamSelect
                    label="Method"
                    value={String(params.method ?? "concentric_circle")}
                    options={
                      String(params.conic_type ?? "ellipse") === "parabola"
                        ? ["rectangle", "tangent_method", "focus_directrix", "ordinate_method"]
                        : String(params.conic_type ?? "ellipse") === "hyperbola"
                        ? ["focus_directrix", "rectangular_hyperbola", "tangent_method"]
                        : ["concentric_circle", "rectangle", "focus_directrix", "arcs_of_circles", "trammel", "tangent_method"]
                    }
                    onChange={(v) => updateParam("method", v)}
                  />
                  {String(params.conic_type ?? "ellipse") === "ellipse" ? (
                    <>
                      <ParamNumber label="Major Axis (mm)" value={Number(params.major_axis ?? 100)} onChange={(v) => updateParam("major_axis", v)} />
                      <ParamNumber label="Minor Axis (mm)" value={Number(params.minor_axis ?? 60)} onChange={(v) => updateParam("minor_axis", v)} />
                      {String(params.method ?? "") === "focus_directrix" && (
                        <ParamNumber label="Focus-Dir (mm)" value={Number(params.focus_directrix_dist ?? 50)} onChange={(v) => updateParam("focus_directrix_dist", v)} />
                      )}
                    </>
                  ) : String(params.method ?? "") === "rectangular_hyperbola" ? (
                    <>
                      <ParamNumber label="Point X (mm)" value={Number(params.point_x ?? 35)} onChange={(v) => updateParam("point_x", v)} />
                      <ParamNumber label="Point Y (mm)" value={Number(params.point_y ?? 25)} onChange={(v) => updateParam("point_y", v)} />
                    </>
                  ) : String(params.method ?? "") === "focus_directrix" ? (
                    <>
                      <ParamNumber label="Focus-Dir (mm)" value={Number(params.focus_directrix_dist ?? 50)} onChange={(v) => updateParam("focus_directrix_dist", v)} />
                      <ParamNumber label="Eccentricity" value={Number(params.eccentricity ?? 1.5)} onChange={(v) => updateParam("eccentricity", v)} />
                    </>
                  ) : (
                    <>
                      <ParamNumber label="Base/Width (mm)" value={Number(params.base_width ?? 80)} onChange={(v) => updateParam("base_width", v)} />
                      <ParamNumber label="Height (mm)" value={Number(params.height ?? 60)} onChange={(v) => updateParam("height", v)} />
                      <ParamNumber label="Eccentricity" value={Number(params.eccentricity ?? 1.5)} onChange={(v) => updateParam("eccentricity", v)} />
                    </>
                  )}
                  <ParamSelect
                    label="Tangent & Normal"
                    value={params.show_tangent_normal === true ? "show" : "hide"}
                    options={["show", "hide"]}
                    optionLabels={{ show: "Show (T & N)", hide: "Hide Unless Asked" }}
                    onChange={(v) => updateParam("show_tangent_normal", v === "show")}
                  />
                </>
              )}

              {topic === "curves" && (
                <>
                  <ParamSelect
                    label="Curve Type"
                    value={String(params.curve_type ?? "cycloid")}
                    options={[
                      "cycloid",
                      "prolate_cycloid",
                      "curtate_cycloid",
                      "epicycloid",
                      "prolate_epicycloid",
                      "curtate_epicycloid",
                      "hypocycloid",
                      "prolate_hypocycloid",
                      "curtate_hypocycloid",
                      "involute_circle",
                      "involute_polygon",
                      "archimedean_spiral",
                      "logarithmic_spiral",
                      "hyperbolic_spiral",
                      "helix",
                      "conical_helix",
                      "catenary",
                      "evolute",
                      "lissajous",
                    ]}
                    onChange={(v) => updateParam("curve_type", v)}
                  />
                  <ParamNumber label="Radius / Side (mm)" value={Number(params.radius ?? 25)} onChange={(v) => updateParam("radius", v)} />
                  {String(params.curve_type ?? "").includes("epicycloid") || String(params.curve_type ?? "").includes("hypocycloid") ? (
                    <ParamNumber label="Directing R (mm)" value={Number(params.directing_radius ?? 75)} onChange={(v) => updateParam("directing_radius", v)} />
                  ) : null}
                  {(String(params.curve_type ?? "").includes("prolate") || String(params.curve_type ?? "").includes("curtate")) && (
                    <ParamNumber label="Point Offset (mm)" value={Number(params.point_offset ?? 35)} onChange={(v) => updateParam("point_offset", v)} />
                  )}
                  {String(params.curve_type ?? "").includes("cycloid") && (
                    <>
                      <ParamSelect label="Roll Direction" value={String(params.rolling_direction ?? "clockwise")} options={["clockwise", "counterclockwise"]} onChange={(v) => updateParam("rolling_direction", v)} />
                      <ParamSelect
                        label="Initial Point P"
                        value={String(params.initial_position ?? "contact")}
                        options={["contact", "top", "left", "right"]}
                        optionLabels={{
                          contact: "Bottom (Contact)",
                          top: "Top (Opposite)",
                          left: "Left (9 o'clock)",
                          right: "Right (3 o'clock)",
                        }}
                        onChange={(v) => updateParam("initial_position", v)}
                      />
                      <ParamNumber
                        label="Incline α (°)"
                        value={Number(params.surface_angle_deg ?? 0)}
                        onChange={(v) => updateParam("surface_angle_deg", Math.max(-60, Math.min(60, v)))}
                      />
                      <div className="min-w-0">
                        <label className="text-[10px] font-mono text-[#475569] block mb-1 truncate">
                          Dia / Pitch (mm)
                        </label>
                        <div className="w-full rounded-md bg-[#F8FAFC] border border-[#E2E8F0] px-2 py-2 sm:py-1.5 text-[11px] font-mono text-[#0F172A] truncate">
                          d = {(Number(params.radius ?? 25) * 2).toFixed(0)} mm · L = {(2 * Math.PI * Number(params.radius ?? 25) * Number(params.turns ?? 1)).toFixed(1)} mm
                        </div>
                      </div>
                    </>
                  )}
                  {(String(params.curve_type ?? "") === "helix" || String(params.curve_type ?? "") === "conical_helix") && (
                    <ParamNumber label="Pitch / H (mm)" value={Number(params.pitch ?? 60)} onChange={(v) => updateParam("pitch", v)} />
                  )}
                  <ParamNumber label="Turns / Revs" value={Number(params.turns ?? 1)} onChange={(v) => updateParam("turns", v)} />
                  <ParamNumber
                    label="Divisions"
                    value={Number(params.divisions ?? 12)}
                    onChange={(v) => updateParam("divisions", Math.max(6, Math.min(36, Math.round(v))))}
                  />
                  <ParamSelect
                    label="Tangent & Normal"
                    value={params.show_tangent_normal === false ? "hide" : "show"}
                    options={["show", "hide"]}
                    optionLabels={{ show: "Show (T & N)", hide: "Hide Unless Asked" }}
                    onChange={(v) => updateParam("show_tangent_normal", v === "show")}
                  />
                  {String(params.curve_type ?? "") === "involute_polygon" && (
                    <ParamNumber label="Polygon Sides" value={Number(params.sides ?? 4)} onChange={(v) => updateParam("sides", v)} />
                  )}
                </>
              )}

              {topic === "points" && (
                <>
                  <ParamText label="Point Label" value={String(params.label ?? "A")} onChange={(v) => updateParam("label", v.toUpperCase().slice(0, 2) || "A")} />
                  <ParamNumber label="HP Dist (mm)" value={Number(params.hp_dist ?? 30)} onChange={(v) => updateParam("hp_dist", v)} />
                  <ParamSelect
                    label="HP Pos"
                    value={normalizeHpPosValue(params.hp_pos, "above")}
                    options={["above", "below", "on"]}
                    optionLabels={HP_POS_LABELS}
                    onChange={(v) => updateParam("hp_pos", v)}
                  />
                  <ParamNumber label="VP Dist (mm)" value={Number(params.vp_dist ?? 40)} onChange={(v) => updateParam("vp_dist", v)} />
                  <ParamSelect
                    label="VP Pos"
                    value={normalizeVpPosValue(params.vp_pos, "in_front")}
                    options={["in_front", "behind", "on"]}
                    optionLabels={VP_POS_LABELS}
                    onChange={(v) => updateParam("vp_pos", v)}
                  />
                </>
              )}

              {topic === "lines" && (
                <>
                  <ParamText label="End 1 Label" value={String(params.label_start ?? "A")} onChange={(v) => updateParam("label_start", v.toUpperCase().slice(0, 2) || "A")} />
                  <ParamText label="End 2 Label" value={String(params.label_end ?? "B")} onChange={(v) => updateParam("label_end", v.toUpperCase().slice(0, 2) || "B")} />
                  <ParamSelect
                    label="Solve By"
                    value={String(params.solve_mode ?? "true_angles")}
                    options={["true_angles", "apparent_angles"]}
                    optionLabels={LINE_SOLVE_MODE_LABELS}
                    onChange={(v) => updateParam("solve_mode", v)}
                  />
                  <ParamNumber label="True Length (mm)" value={Number(params.true_length ?? 70)} onChange={(v) => updateParam("true_length", v)} />
                  {String(params.solve_mode ?? "true_angles") === "apparent_angles" ? (
                    <>
                      <ParamNumber label="FV Angle α (°)" value={Number(params.alpha_deg ?? 45)} onChange={(v) => updateParam("alpha_deg", v)} />
                      <ParamNumber label="TV Angle β (°)" value={Number(params.beta_deg ?? 60)} onChange={(v) => updateParam("beta_deg", v)} />
                      <div className="col-span-2 px-2 py-1 rounded bg-[#EFF6FF] border border-[#BFDBFE] text-[10px] font-mono text-[#1D4ED8] flex flex-wrap gap-x-3">
                        <span>Derived θ = {Number(params.theta_deg ?? 0).toFixed(2)}°</span>
                        <span>φ = {Number(params.phi_deg ?? 0).toFixed(2)}°</span>
                      </div>
                    </>
                  ) : (
                    <>
                      <ParamNumber label="θ to HP (°)" value={Number(params.theta_deg ?? 30)} onChange={(v) => updateParam("theta_deg", v)} />
                      <ParamNumber label="φ to VP (°)" value={Number(params.phi_deg ?? 45)} onChange={(v) => updateParam("phi_deg", v)} />
                    </>
                  )}
                  <ParamNumber label={`${String(params.label_start ?? "A")} HP Dist (mm)`} value={Number(params.start_hp_dist ?? 15)} onChange={(v) => updateParam("start_hp_dist", v)} />
                  <ParamSelect
                    label={`${String(params.label_start ?? "A")} HP Pos`}
                    value={normalizeHpPosValue(params.start_hp_pos, "above")}
                    options={["above", "below", "on"]}
                    optionLabels={HP_POS_LABELS}
                    onChange={(v) => updateParam("start_hp_pos", v)}
                  />
                  <ParamNumber label={`${String(params.label_start ?? "A")} VP Dist (mm)`} value={Number(params.start_vp_dist ?? 20)} onChange={(v) => updateParam("start_vp_dist", v)} />
                  <ParamSelect
                    label={`${String(params.label_start ?? "A")} VP Pos`}
                    value={normalizeVpPosValue(params.start_vp_pos, "in_front")}
                    options={["in_front", "behind", "on"]}
                    optionLabels={VP_POS_LABELS}
                    onChange={(v) => updateParam("start_vp_pos", v)}
                  />
                  <ParamSelect
                    label="VT Pos"
                    value={String(params.vt_pos ?? "none")}
                    options={["none", "above", "below", "on"]}
                    optionLabels={VT_POS_LABELS}
                    onChange={(v) => {
                      updateParam("vt_pos", v);
                      if (v === "on") updateParam("vt_dist", 0);
                    }}
                  />
                  {(params.vt_pos === "above" || params.vt_pos === "below") && (
                    <ParamNumber label="VT Dist XY (mm)" value={Number(params.vt_dist ?? 20)} onChange={(v) => updateParam("vt_dist", v)} />
                  )}
                  <ParamSelect
                    label="Quadrant"
                    value={String(params.quadrant ?? "auto")}
                    options={["auto", "1", "2", "3", "4"]}
                    optionLabels={QUADRANT_LABELS}
                    onChange={(v) => updateParam("quadrant", v)}
                  />
                </>
              )}

              {topic === "planes" && (
                <>
                  <ParamSelect label="Shape" value={String(params.shape ?? "pentagon")} options={["triangle", "square", "rectangle", "circle", "pentagon", "hexagon"]} onChange={(v) => updateParam("shape", v)} />
                  <ParamNumber label="Side/Dia (mm)" value={Number(params.size ?? 35)} onChange={(v) => updateParam("size", v)} />
                  {String(params.shape ?? "") === "rectangle" && (
                    <ParamNumber label="Width (mm)" value={Number(params.width ?? 50)} onChange={(v) => updateParam("width", v)} />
                  )}
                  <ParamNumber label="θ to HP (°)" value={Number(params.theta_hp_deg ?? 40)} onChange={(v) => updateParam("theta_hp_deg", v)} />
                  <ParamNumber label="φ to VP (°)" value={Number(params.phi_vp_deg ?? 30)} onChange={(v) => updateParam("phi_vp_deg", v)} />
                </>
              )}

              {(topic === "solids" || topic === "sections" || topic === "development") && (
                <>
                  <ParamSelect
                    label="Solid Type"
                    value={String(params.solid_type ?? "hexagonal_prism")}
                    options={[
                      "cube",
                      "cuboid",
                      "triangular_prism",
                      "square_prism",
                      "pentagonal_prism",
                      "hexagonal_prism",
                      "cylinder",
                      "tetrahedron",
                      "octahedron",
                      "sphere",
                      "square_pyramid",
                      "pentagonal_pyramid",
                      "hexagonal_pyramid",
                      "cone",
                      ...(topic === "development" ? ["transition_piece"] : []),
                    ]}
                    onChange={(v) => updateParam("solid_type", v)}
                  />
                  <ParamNumber label="Base/Dia (mm)" value={Number(params.base_size ?? 30)} onChange={(v) => updateParam("base_size", v)} />
                  <ParamNumber label="Height (mm)" value={Number(params.height ?? 60)} onChange={(v) => updateParam("height", v)} />
                  {topic === "solids" && (
                    <>
                      <ParamNumber label="Axis to HP (°)" value={Number(params.axis_hp_deg ?? 45)} onChange={(v) => updateParam("axis_hp_deg", v)} />
                      <ParamNumber label="Axis to VP (°)" value={Number(params.axis_vp_deg ?? 0)} onChange={(v) => updateParam("axis_vp_deg", v)} />
                      <ParamSelect label="Resting On" value={String(params.resting_on ?? "base")} options={["base", "rectangular_face", "generator", "edge"]} onChange={(v) => updateParam("resting_on", v)} />
                    </>
                  )}
                  {topic === "sections" && (
                    <>
                      <ParamNumber label="Cut Angle (°)" value={Number(params.section_angle_hp_deg ?? 45)} onChange={(v) => updateParam("section_angle_hp_deg", v)} />
                      <ParamNumber label="Cut Height Z" value={Number(params.section_height_z ?? 30)} onChange={(v) => updateParam("section_height_z", v)} />
                    </>
                  )}
                </>
              )}

              {topic === "isometric_orthographic" && (
                <>
                  <ParamSelect label="Block" value={String(params.block_type ?? "l_bracket")} options={["l_bracket", "stepped_block", "isometric_cube", "isometric_cylinder", "isometric_cone", "isometric_circle"]} onChange={(v) => updateParam("block_type", v)} />
                  <ParamSelect label="Mode" value={String(params.isometric_mode ?? "isometric_view")} options={["isometric_view", "isometric_projection", "orthographic_views"]} onChange={(v) => updateParam("isometric_mode", v)} />
                  <ParamNumber label="Length (mm)" value={Number(params.length ?? 60)} onChange={(v) => updateParam("length", v)} />
                  <ParamNumber label="Width (mm)" value={Number(params.width ?? 40)} onChange={(v) => updateParam("width", v)} />
                  <ParamNumber label="Height (mm)" value={Number(params.height ?? 45)} onChange={(v) => updateParam("height", v)} />
                </>
              )}

              {topic === "oblique_auxiliary" && (
                <>
                  <ParamSelect label="Mode" value={String(params.mode ?? "oblique")} options={["oblique", "auxiliary", "perspective"]} onChange={(v) => updateParam("mode", v)} />
                  {String(params.mode ?? "oblique") === "perspective" ? (
                    <>
                      <ParamSelect label="Perspective" value={String(params.perspective_type ?? "two_point")} options={["two_point", "one_point"]} onChange={(v) => updateParam("perspective_type", v)} />
                      <ParamNumber label="Length (mm)" value={Number(params.length ?? 45)} onChange={(v) => updateParam("length", v)} />
                      <ParamNumber label="Eye Height (mm)" value={Number(params.eye_height ?? 55)} onChange={(v) => updateParam("eye_height", v)} />
                      <ParamNumber label="SP Dist (mm)" value={Number(params.station_dist ?? 80)} onChange={(v) => updateParam("station_dist", v)} />
                      {String(params.perspective_type ?? "two_point") === "two_point" && (
                        <ParamNumber label="PP Angle (°)" value={Number(params.object_angle_deg ?? 30)} onChange={(v) => updateParam("object_angle_deg", v)} />
                      )}
                    </>
                  ) : (
                    <>
                      <ParamSelect label="Oblique Type" value={String(params.projection_type ?? "cabinet")} options={["cabinet", "cavalier"]} onChange={(v) => updateParam("projection_type", v)} />
                      <ParamNumber label="Length (mm)" value={Number(params.length ?? 60)} onChange={(v) => updateParam("length", v)} />
                      <ParamNumber label="Aux Angle (°)" value={Number(params.aux_angle_deg ?? 35)} onChange={(v) => updateParam("aux_angle_deg", v)} />
                    </>
                  )}
                </>
              )}

              {topic === "intersections" && (
                <>
                  <ParamSelect label="Intersection" value={String(params.intersection_type ?? "cylinder_cylinder")} options={["cylinder_cylinder", "prism_prism", "cone_cylinder", "prism_pyramid"]} onChange={(v) => updateParam("intersection_type", v)} />
                  <ParamNumber label="Main Size (mm)" value={Number(params.main_size ?? 50)} onChange={(v) => updateParam("main_size", v)} />
                  <ParamNumber label="Branch Size (mm)" value={Number(params.branch_size ?? 32)} onChange={(v) => updateParam("branch_size", v)} />
                  <ParamNumber label="Height (mm)" value={Number(params.main_height ?? 80)} onChange={(v) => updateParam("main_height", v)} />
                </>
              )}

              {topic === "mechanisms_gears" && (
                <>
                  <ParamSelect label="Mode" value={String(params.mode ?? "cam_profile")} options={["cam_profile", "involute_gear", "slider_crank", "hexagonal_nut", "screw_thread", "riveted_joint"]} onChange={(v) => updateParam("mode", v)} />
                  {String(params.mode ?? "cam_profile") === "hexagonal_nut" ? (
                    <ParamNumber label="Bolt Dia (mm)" value={Number(params.bolt_diameter ?? 24)} onChange={(v) => updateParam("bolt_diameter", v)} />
                  ) : String(params.mode ?? "cam_profile") === "screw_thread" ? (
                    <ParamNumber label="Pitch P (mm)" value={Number(params.thread_pitch ?? 12)} onChange={(v) => updateParam("thread_pitch", v)} />
                  ) : String(params.mode ?? "cam_profile") === "riveted_joint" ? (
                    <ParamNumber label="Plate t (mm)" value={Number(params.plate_thickness ?? 16)} onChange={(v) => updateParam("plate_thickness", v)} />
                  ) : (
                    <>
                      <ParamSelect label="Cam Motion" value={String(params.motion_type ?? "simple_harmonic")} options={["simple_harmonic", "uniform_velocity", "uniform_acceleration"]} onChange={(v) => updateParam("motion_type", v)} />
                      <ParamNumber label="Base R / Mod" value={Number(params.base_radius ?? 35)} onChange={(v) => updateParam("base_radius", v)} />
                      <ParamNumber label="Lift / Teeth" value={Number(params.lift ?? 24)} onChange={(v) => updateParam("lift", v)} />
                    </>
                  )}
                </>
              )}

              <ParamSelect
                label="Convention"
                value={String(params.convention ?? "first_angle")}
                options={["first_angle", "third_angle"]}
                onChange={(v) => updateParam("convention", v)}
              />
            </div>

            <button
              type="button"
              onClick={() => {
                if (questionEditedRef.current && originalQuestion.trim()) {
                  void handleGenerateSolution(originalQuestion, true);
                } else {
                  void runSolve(topic, params, undefined, originalQuestion);
                }
              }}
              disabled={loading}
              className="w-full py-2.5 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium transition-colors shadow-2xs"
            >
              {loading ? "Recalculating..." : "Update 2D & 3D Geometry"}
            </button>
          </div>

          {/* Explanation */}
          {solution && (
            <div className="p-3.5 border-b border-[#E2E8F0] space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                  Engineering Notes
                </span>
                <button
                  type="button"
                  onClick={() => setExamMode((m) => !m)}
                  className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#EFF6FF] text-[#1D4ED8] border border-[#BFDBFE] hover:bg-[#DBEAFE]"
                >
                  {examMode ? "Concise View" : "Detailed View"}
                </button>
              </div>
              {examMode ? (
                <div className="p-3 rounded-md bg-white border border-[#E2E8F0] text-[#0F172A] leading-relaxed space-y-1.5">
                  <div className="font-semibold text-[#2563EB]">A–J Summary &amp; Verification</div>
                  <div><strong>Result:</strong> {solution.explanation.exam_answer}</div>
                  {solution.explanation.method && <div><strong>Method:</strong> {solution.explanation.method}</div>}
                  {solution.explanation.intermediate_points && <div><strong>Construction Geometry:</strong> {solution.explanation.intermediate_points}</div>}
                  {solution.explanation.verification && <div><strong>Verification:</strong> {solution.explanation.verification}</div>}
                  {solution.explanation.common_mistake && <div><strong>Avoid Mistake:</strong> {solution.explanation.common_mistake}</div>}
                </div>
              ) : (
                <div className="space-y-2 text-[#334155] leading-relaxed">
                  <div>
                    <span className="text-[#1D4ED8] font-semibold">Interpretation: </span>
                    {solution.explanation.interpretation}
                  </div>
                  <div>
                    <span className="text-[#047857] font-semibold">Given: </span>
                    {solution.explanation.given}
                  </div>
                  <div>
                    <span className="text-[#B45309] font-semibold">Concept: </span>
                    {solution.explanation.concept}
                  </div>
                  {solution.instruments && solution.instruments.length > 0 && (
                    <div className="pt-1">
                      <span className="text-[#4F46E5] font-semibold">Instruments: </span>
                      {solution.instruments.join(", ")}
                    </div>
                  )}
                  {solution.explanation.parameter_provenance &&
                    Object.values(solution.explanation.parameter_provenance).some((m) => m.is_assumed) && (
                      <div className="mt-2 p-2 rounded bg-[#FFFBEB] border border-[#FDE68A] text-[10.5px] text-[#78350F] space-y-1">
                        <div className="font-mono font-semibold text-[#92400E] uppercase tracking-wide">
                          Declared Software Defaults / Assumptions
                        </div>
                        {Object.entries(solution.explanation.parameter_provenance)
                          .filter(([, meta]) => meta.is_assumed)
                          .map(([k, meta]) => (
                            <div key={k} className="leading-snug">
                              <strong className="font-mono">{k}:</strong>{" "}
                              {String(meta.value)}
                              {meta.unit && !["bool", "dir", "ratio", "unit"].includes(meta.unit) ? ` ${meta.unit}` : ""}{" "}
                              <span className="text-[#92400E]/85">— {meta.reason}</span>
                            </div>
                          ))}
                      </div>
                    )}
                </div>
              )}
            </div>
          )}

          {/* AI Chat */}
          <div className="p-3.5 space-y-2.5 text-xs">
            <div className="text-[11px] font-mono uppercase tracking-wider text-[#475569] flex items-center gap-1.5">
              <MessageSquare className="w-3.5 h-3.5 text-[#059669]" />
              Ask Engineering Assistant
            </div>
            <div className="flex flex-wrap gap-1.5">
              {[
                "Why This Step?",
                "Explain Simply",
                "1st Vs 3rd Angle?",
                "Full Construction Guide",
                ...(topic === "conics" ? ["How To Draw Tangent Method?"] : []),
              ].map((q) => (
                <button
                  key={q}
                  type="button"
                  disabled={chatLoading}
                  onClick={() => handleSendChat(undefined, q)}
                  className="text-[10px] px-2 py-1 rounded bg-white hover:bg-[#EFF6FF] hover:text-[#1D4ED8] text-[#334155] border border-[#E2E8F0] transition-colors"
                >
                  {q}
                </button>
              ))}
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto pr-0.5">
              {chatMessages.map((m, idx) => (
                <div
                  key={idx}
                  className={`p-3 rounded-md border leading-relaxed ${
                    m.role === "user"
                      ? "bg-[#2563EB] border-[#2563EB] text-white ml-4 text-xs"
                      : "bg-white border-[#E2E8F0] text-[#0F172A] mr-1 text-[12px]"
                  }`}
                >
                  {m.role === "assistant" ? (
                    <AssistantMessageBody text={m.text} />
                  ) : (
                    <div>{m.text}</div>
                  )}
                  {m.meta && (
                    <div className="text-[9px] font-mono text-[#64748B] mt-2 pt-1.5 border-t border-[#F1F5F9]">
                      {m.meta}
                    </div>
                  )}
                </div>
              ))}
              {chatLoading && (
                <div className="p-2.5 rounded-md border bg-white border-[#E2E8F0] text-[#475569] font-mono text-[11px] mr-2">
                  Preparing Step-By-Step Explanation...
                </div>
              )}
            </div>
            <form onSubmit={handleSendChat} className="flex gap-1.5 items-end">
              <AutoResizeTextarea
                minHeightPx={34}
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    handleSendChat();
                  }
                }}
                placeholder="Type, Paste, Or Click Mic To Ask..."
                className="flex-1 min-w-0 rounded-md bg-white border border-[#CBD5E1] px-2.5 py-1.5 text-xs leading-relaxed text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
              />
              <VoiceInputButton
                variant="icon"
                currentText={chatInput}
                disabled={chatLoading || !solution}
                onTranscript={(combined) => setChatInput(combined)}
                onAutoSubmit={(spoken) => {
                  setChatInput("");
                  handleSendChat(undefined, spoken);
                }}
                onError={(msg) => setError(msg)}
              />
              <button
                type="submit"
                disabled={chatLoading}
                className="px-3 py-1.5 rounded-md bg-[#059669] hover:bg-[#047857] text-white transition-colors shrink-0"
                title="Send Message"
              >
                <Send className="w-3.5 h-3.5" />
              </button>
            </form>
          </div>
        </aside>

        {/* CENTER PANEL: PURE WHITE 2D & 3D VIEWPORTS + TIMELINE */}
        <section
          className={`${
            mobileTab === "canvas" ? "flex" : "hidden lg:flex"
          } flex-1 flex-col min-w-0 min-h-[420px] lg:h-full lg:min-h-0 lg:overflow-hidden bg-white relative`}
        >
          <div className="flex-1 relative flex flex-col min-h-0">
            {viewMode === "split" ? (
              <div
                className={`flex-1 grid ${
                  needsExpandedGraph ? "md:grid-cols-[1.32fr_0.68fr]" : "md:grid-cols-2"
                } min-h-0 divide-y md:divide-y-0 md:divide-x divide-[#E2E8F0]`}
              >
                {/* Left Split: 2D White Technical Sheet */}
                <div
                  className={`flex flex-col ${
                    needsExpandedGraph ? "min-h-[340px] sm:min-h-[380px]" : "min-h-[260px]"
                  } min-w-0 bg-white`}
                >
                  <div className="min-h-8 px-2.5 py-1 bg-[#F8FAFC] border-b border-[#E2E8F0] flex flex-wrap items-center justify-between gap-1 text-[10px] font-mono text-[#0F172A] shrink-0">
                    <span className="font-semibold text-[#1D4ED8]">
                      2D Orthographic ({solution?.projection_convention === "third_angle" ? "3rd Angle" : "1st Angle"})
                    </span>
                    <div className="flex flex-wrap items-center gap-0.5">
                      {(
                        [
                          ["combined", "FV+TV"],
                          ["front", "FV"],
                          ["top", "TV"],
                          ["side", "SV"],
                          ["true_shape", "True"],
                          ["development", "Dev"],
                        ] as const
                      ).map(([vKey, vLbl]) => (
                        <button
                          key={vKey}
                          type="button"
                          onClick={() => setView2D(vKey)}
                          className={`px-1.5 py-0.5 rounded transition-colors ${
                            view2D === vKey
                              ? "bg-[#2563EB] text-white"
                              : "text-[#475569] hover:text-[#1D4ED8]"
                          }`}
                        >
                          {vLbl}
                        </button>
                      ))}
                    </div>
                  </div>
                  <div className="flex-1 min-h-0 bg-white">
                    {solution && !solution.validated ? (
                      <div className="h-full flex items-center justify-center p-6 text-center text-sm text-[#BE123C] bg-[#FFF1F2]">
                        Geometry Validation Failed. Please Verify Input Dimensions.
                      </div>
                    ) : (
                      <Projection2DViewer
                        key={`2d_${questionId}`}
                        ref={svg2DRef}
                        solution={solution}
                        currentStep={currentStep}
                        isPlaying={playing}
                        playbackSpeed={speed}
                        activeView={view2D}
                        showDimensions={visibility.dimensions}
                        showLabels={visibility.labels}
                        showAllPointLabels={showAllPointLabels}
                        showProjectors={visibility.projectors}
                        sheetTheme="white"
                        fitTrigger={`${viewMode}_${view2D}_${cameraMode}_${questionId}`}
                      />
                    )}
                  </div>
                </div>

                {/* Right Split: 3D White Interactive Viewport */}
                <div className="flex flex-col min-h-[260px] min-w-0 bg-white">
                  <div className="h-8 px-3 bg-[#F8FAFC] border-b border-[#E2E8F0] flex items-center justify-between text-[10px] font-mono text-[#0F172A] shrink-0">
                    <span className="font-semibold text-[#047857]">
                      3D Interactive View (HP / VP / XY)
                    </span>
                    <span className="hidden xl:inline text-[#64748B]">
                      Drag To Orbit · Scroll To Zoom · Double-Click Reset
                    </span>
                  </div>
                  <div className="flex-1 min-h-0 relative bg-white">
                    <Viewport3D
                      key={`3d_${questionId}`}
                      ref={viewportRef}
                      solution={solution}
                      currentStep={currentStep}
                      isPlaying={playing}
                      playbackSpeed={speed}
                      visibility={visibility}
                      cameraMode={cameraMode}
                      showAllPointLabels={showAllPointLabels}
                      fitTrigger={`${viewMode}_${cameraMode}_${questionId}`}
                    />
                  </div>
                </div>
              </div>
            ) : viewMode === "2d" ? (
              <div className="flex-1 flex flex-col min-h-0 bg-white">
                <div className="min-h-8 px-2.5 py-1 bg-[#F8FAFC] border-b border-[#E2E8F0] flex flex-wrap items-center justify-between gap-1.5 text-[10px] font-mono text-[#0F172A] shrink-0">
                  <span className="font-semibold text-[#1D4ED8] truncate">
                    2D Sheet ({solution?.projection_convention === "third_angle" ? "Third-Angle" : "First-Angle"})
                  </span>
                  <div className="flex flex-wrap items-center gap-1">
                    {(
                      [
                        ["combined", "FV+TV"],
                        ["front", "FV"],
                        ["top", "TV"],
                        ["side", "SV"],
                        ["true_shape", "True"],
                        ["development", "Dev"],
                      ] as const
                    ).map(([vKey, vLbl]) => (
                      <button
                        key={vKey}
                        type="button"
                        onClick={() => setView2D(vKey)}
                        className={`min-h-[24px] px-2 py-0.5 rounded transition-colors ${
                          view2D === vKey
                            ? "bg-[#2563EB] text-white"
                            : "text-[#475569] hover:text-[#1D4ED8]"
                        }`}
                      >
                        {vLbl}
                      </button>
                    ))}
                  </div>
                </div>
                <div
                  className={`flex-1 ${
                    needsExpandedGraph
                      ? "h-[56vh] min-h-[360px] max-h-[540px] lg:h-auto lg:max-h-none"
                      : "h-[52vh] min-h-[330px] max-h-[500px] lg:h-auto lg:max-h-none"
                  } bg-white`}
                >
                  {solution && !solution.validated ? (
                    <div className="h-full flex items-center justify-center p-6 text-center text-sm text-[#BE123C] bg-[#FFF1F2]">
                      Geometry Validation Failed. Please Verify The Dimensions And Conditions In Your Question.
                    </div>
                  ) : (
                    <Projection2DViewer
                      key={`2d_${questionId}`}
                      ref={svg2DRef}
                      solution={solution}
                      currentStep={currentStep}
                      isPlaying={playing}
                      playbackSpeed={speed}
                      activeView={view2D}
                      showDimensions={visibility.dimensions}
                      showLabels={visibility.labels}
                      showAllPointLabels={showAllPointLabels}
                      showProjectors={visibility.projectors}
                      sheetTheme="white"
                      fitTrigger={`${viewMode}_${view2D}_${cameraMode}_${questionId}`}
                    />
                  )}
                </div>

                {/* Mobile & Tablet Top Dual Preview: Keep Small Interactive 3D Visible At Top */}
                {!isDesktop && (
                  <div className="h-52 sm:h-60 border-t border-[#E2E8F0] flex flex-col bg-white shrink-0">
                    <div className="h-7 px-3 bg-[#F8FAFC] border-b border-[#E2E8F0] flex items-center justify-between text-[10px] font-mono text-[#0F172A] shrink-0">
                      <span className="font-semibold text-[#047857]">
                        3D Interactive Preview
                      </span>
                      <span className="text-[#64748B]">Drag · Zoom · Tilt</span>
                    </div>
                    <div className="flex-1 min-h-0 relative bg-white">
                      <Viewport3D
                        key={`3d_mob_${questionId}`}
                        ref={viewportRef}
                        solution={solution}
                        currentStep={currentStep}
                        isPlaying={playing}
                        playbackSpeed={speed}
                        visibility={visibility}
                        cameraMode={cameraMode}
                        showAllPointLabels={showAllPointLabels}
                        fitTrigger={`${viewMode}_${cameraMode}_${questionId}_mob`}
                      />
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="flex-1 flex flex-col min-h-0 bg-white">
                <div className="h-8 px-3 bg-[#F8FAFC] border-b border-[#E2E8F0] flex items-center justify-between text-[10px] font-mono text-[#0F172A] shrink-0">
                  <span className="font-semibold text-[#047857]">
                    3D Interactive View — Spatial Positioning (HP / VP / XY)
                  </span>
                  <span className="hidden sm:inline text-[#64748B]">
                    Move Cursor To Inspect · Drag To Orbit · Right-Drag Pan · Scroll Zoom · Double-Click Reset
                  </span>
                </div>
                <div className="flex-1 min-h-[260px] relative bg-white">
                  <Viewport3D
                    key={`3d_${questionId}`}
                    ref={viewportRef}
                    solution={solution}
                    currentStep={currentStep}
                    isPlaying={playing}
                    playbackSpeed={speed}
                    visibility={visibility}
                    cameraMode={cameraMode}
                    showAllPointLabels={showAllPointLabels}
                    fitTrigger={`${viewMode}_${cameraMode}_${questionId}`}
                  />
                </div>

                {!isDesktop && (
                  <div className="h-52 sm:h-60 border-t border-[#E2E8F0] flex flex-col bg-white shrink-0">
                    <div className="h-7 px-3 bg-[#F8FAFC] border-b border-[#E2E8F0] flex items-center justify-between text-[10px] font-mono text-[#0F172A] shrink-0">
                      <span className="font-semibold text-[#1D4ED8]">
                        2D Orthographic Preview
                      </span>
                    </div>
                    <div className="flex-1 min-h-0 bg-white">
                      <Projection2DViewer
                        key={`2d_mob_${questionId}`}
                        ref={svg2DRef}
                        solution={solution}
                        currentStep={currentStep}
                        isPlaying={playing}
                        playbackSpeed={speed}
                        activeView={view2D}
                        showDimensions={visibility.dimensions}
                        showLabels={visibility.labels}
                        showAllPointLabels={showAllPointLabels}
                        showProjectors={visibility.projectors}
                        sheetTheme="white"
                        fitTrigger={`${viewMode}_${view2D}_${cameraMode}_${questionId}_mob`}
                      />
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Step-by-Step Construction Timeline */}
          <div className="border-t border-[#E2E8F0] bg-[#F8FAFC] px-2.5 sm:px-4 py-2 flex flex-col gap-1.5 shrink-0">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <div className="flex items-center gap-1 flex-wrap">
                <button
                  type="button"
                  onClick={() => {
                    setCurrentStep(1);
                    setPlaying(true);
                  }}
                  className="min-h-[30px] px-2 py-1 rounded-md bg-white hover:bg-[#EFF6FF] border border-[#E2E8F0] text-[#334155] hover:text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition-colors"
                  title="Restart Animation"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span className="hidden sm:inline">Restart</span>
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setCurrentStep((s) => Math.max(1, s - 1));
                  }}
                  disabled={currentStep <= 1}
                  className="min-h-[30px] p-1.5 rounded-md bg-white hover:bg-[#EFF6FF] disabled:opacity-45 border border-[#E2E8F0] text-[#334155] hover:text-[#2563EB] transition-colors"
                  title="Previous Step"
                  aria-label="Previous Step"
                >
                  <SkipBack className="w-3.5 h-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (!playing && currentStep >= maxSteps) setCurrentStep(1);
                    setPlaying((p) => !p);
                  }}
                  className="min-h-[30px] px-3 py-1 rounded-md bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs font-medium inline-flex items-center gap-1.5 transition-colors shadow-2xs"
                >
                  {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {playing ? "Pause" : currentStep > 1 && currentStep < maxSteps ? "Resume" : "Play"}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setCurrentStep((s) => Math.min(maxSteps, s + 1));
                  }}
                  disabled={currentStep >= maxSteps}
                  className="min-h-[30px] p-1.5 rounded-md bg-white hover:bg-[#EFF6FF] disabled:opacity-45 border border-[#E2E8F0] text-[#334155] hover:text-[#2563EB] transition-colors"
                  title="Next Step"
                  aria-label="Next Step"
                >
                  <SkipForward className="w-3.5 h-3.5" />
                </button>
                <select
                  aria-label="Playback Speed"
                  value={speed}
                  onChange={(e) => setSpeed(Math.max(1, Number(e.target.value) || 1))}
                  className="min-h-[30px] rounded-md bg-white border border-[#E2E8F0] px-1.5 py-1 text-[11px] font-mono text-[#0F172A]"
                >
                  <option value={1}>1x</option>
                  <option value={1.5}>1.5x</option>
                  <option value={2}>2x</option>
                </select>
                <button
                  type="button"
                  onClick={() => setStepByStep((m) => !m)}
                  className={`min-h-[30px] px-2 py-1 rounded-md border text-[11px] font-mono transition-colors ${
                    stepByStep
                      ? "bg-[#ECFDF5] border-[#6EE7B7] text-[#047857] font-semibold"
                      : "bg-white border-[#E2E8F0] text-[#475569] hover:text-[#0F172A]"
                  }`}
                  title="Pause automatically after each step"
                >
                  Step-by-Step
                </button>
              </div>

              <div className="flex-1 min-w-[140px] flex items-center gap-2 sm:gap-3">
                <input
                  type="range"
                  min={1}
                  max={maxSteps}
                  value={Math.min(currentStep, maxSteps)}
                  onChange={(e) => {
                    setPlaying(false);
                    setCurrentStep(Number(e.target.value));
                  }}
                  className="w-full accent-[#2563EB]"
                />
                <span className="text-[11px] font-mono text-[#475569] whitespace-nowrap">
                  Step {Math.min(currentStep, maxSteps)} / {maxSteps} ({PlaybackController.getProgressPercent(currentStep, maxSteps)}%)
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setCurrentStep(maxSteps);
                  }}
                  disabled={currentStep >= maxSteps}
                  className="min-h-[26px] px-2 py-0.5 rounded bg-white hover:bg-[#EFF6FF] disabled:opacity-45 border border-[#E2E8F0] text-[#334155] text-[10px] font-mono shrink-0"
                  title="Jump to Final Completed Drawing"
                >
                  Final
                </button>
              </div>
            </div>

            {(activeEvent || activeStepObj) && (
              <div
                aria-live="polite"
                className="flex flex-col gap-1.5 p-2 rounded-md bg-white border border-[#CBD5E1] text-xs text-[#0F172A] shadow-2xs"
              >
                <div className="flex items-start sm:items-center justify-between gap-2">
                  <div className="min-w-0 flex-1 leading-snug">
                    <span className="inline-flex items-center px-1.5 py-0.5 rounded bg-[#ECFEFF] border border-[#A5F3FC] text-[#0E7490] font-mono font-semibold text-[11px] mr-2">
                      STEP {Math.min(currentStep, maxSteps)} OF {maxSteps}
                    </span>
                    <span className="font-semibold text-[#0F172A] mr-2">
                      {activeEvent?.title ?? activeStepObj?.title}
                    </span>
                    <span className="text-[#475569]">
                      {activeEvent?.description ?? activeStepObj?.description}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => setShowWhyStep((w) => !w)}
                    className="px-2.5 py-1 sm:py-0.5 rounded bg-[#FFFBEB] hover:bg-[#FEF3C7] border border-[#FDE68A] text-[#B45309] text-[10px] font-mono shrink-0 transition-colors"
                  >
                    {showWhyStep ? "Hide Why" : "Why This Step?"}
                  </button>
                </div>
                {activeStepTelemetry && (
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1 px-2 py-1 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[10.5px] font-mono text-[#334155]">
                    <span>
                      <strong className="text-[#0F172A]">Action:</strong>{" "}
                      {activeStepTelemetry.actionLabel}
                    </span>
                    {activeStepTelemetry.lengthMm && (
                      <span className="text-[#EA580C]">
                        <strong>Length / Radius:</strong> {activeStepTelemetry.lengthMm}
                      </span>
                    )}
                    {activeStepTelemetry.angleDeg && (
                      <span className="text-[#7C3AED]">
                        <strong>Angle:</strong> {activeStepTelemetry.angleDeg}
                      </span>
                    )}
                    {activeStepTelemetry.fromPoint && (
                      <span className="text-[#059669]">
                        <strong>Point:</strong> {activeStepTelemetry.fromPoint}
                      </span>
                    )}
                    {activeStepTelemetry.toPoint && (
                      <span className="text-[#1D4ED8]">
                        <strong>Line:</strong> {activeStepTelemetry.toPoint}
                      </span>
                    )}
                    {activeStepTelemetry.formula && (
                      <span className="text-[#2563EB]">
                        <strong>Formula:</strong> {activeStepTelemetry.formula}
                      </span>
                    )}
                  </div>
                )}
              </div>
            )}
            {showWhyStep && activeStepObj && (
              <div className="p-2.5 rounded-md bg-[#FFFBEB] border border-[#FDE68A] text-[11px] text-[#78350F] space-y-0.5">
                <div>
                  <strong className="text-[#92400E]">Why:</strong>{" "}
                  {activeStepObj.why_required || activeStepObj.description}
                </div>
                {activeStepObj.common_mistake && (
                  <div>
                    <strong className="text-[#92400E]">Avoid Mistake:</strong>{" "}
                    {activeStepObj.common_mistake}
                  </div>
                )}
              </div>
            )}
          </div>
        </section>

        {/* RIGHT PANEL: Pinned Top Compact 3D/2D Preview + Independently Scrollable Calculations & Steps */}
        <aside
          className={`${
            mobileTab === "steps" ? "flex" : "hidden"
          } ${
            rightOpen && !fullscreen3D ? "lg:flex" : "lg:hidden"
          } w-full lg:w-[305px] xl:w-[348px] lg:h-full lg:min-h-0 border-t lg:border-t-0 lg:border-l border-[#E2E8F0] bg-[#F8FAFC] flex-col lg:overflow-hidden shrink-0`}
        >
          {isDesktop && viewMode !== "split" && (
            <div className="shrink-0">
              <div className="p-2.5 border-b border-[#E2E8F0] flex items-center justify-between gap-1 bg-white">
                <span className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                  {viewMode === "3d" ? "2D Orthographic" : "3D Preview"}
                </span>
                {viewMode === "3d" && (
                  <div className="flex items-center gap-0.5 text-[10px] font-mono">
                    {(
                      [
                        ["combined", "FV+TV"],
                        ["front", "FV"],
                        ["top", "TV"],
                        ["side", "SV"],
                        ["true_shape", "True"],
                        ["development", "Dev"],
                      ] as const
                    ).map(([vKey, vLbl]) => (
                      <button
                        key={vKey}
                        type="button"
                        onClick={() => setView2D(vKey)}
                        className={`px-1.5 py-0.5 rounded transition-colors ${
                          view2D === vKey
                            ? "bg-[#2563EB] text-white"
                            : "text-[#475569] hover:text-[#1D4ED8]"
                        }`}
                      >
                        {vLbl}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div className="h-[245px] xl:h-[260px] border-b border-[#E2E8F0] bg-white">
                {viewMode === "3d" ? (
                  <Projection2DViewer
                    ref={svg2DRef}
                    solution={solution}
                    currentStep={currentStep}
                    isPlaying={playing}
                    playbackSpeed={speed}
                    activeView={view2D}
                    showDimensions={visibility.dimensions}
                    showLabels={visibility.labels}
                    showAllPointLabels={showAllPointLabels}
                    showProjectors={visibility.projectors}
                    sheetTheme="white"
                    fitTrigger={`${viewMode}_${view2D}_${cameraMode}_${questionId}`}
                  />
                ) : (
                  <Viewport3D
                    ref={viewportRef}
                    solution={solution}
                    currentStep={currentStep}
                    isPlaying={playing}
                    playbackSpeed={speed}
                    visibility={visibility}
                    cameraMode={cameraMode}
                    showAllPointLabels={showAllPointLabels}
                    fitTrigger={`${viewMode}_${cameraMode}_${questionId}`}
                  />
                )}
              </div>
            </div>
          )}

          {/* Independently Scrollable Compact Measurements & Construction Procedure */}
          <div className="flex-1 min-h-0 overflow-y-auto">
            {/* Compact Construction Measurements Panel */}
            {solution && (
              <div className="p-2.5 border-b border-[#E2E8F0] space-y-2">
                {solution.calculations && solution.calculations.length > 0 && (
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wider text-[#475569] mb-1">
                      Measurements
                    </div>
                    <div className="space-y-1">
                      {solution.calculations.map((calc, idx) => (
                        <div
                          key={`calc_${idx}`}
                          className="flex items-center justify-between gap-2 text-[10.5px] bg-white px-2.5 py-1 rounded border border-[#E2E8F0]"
                          title={calc.formula || calc.label}
                        >
                          <span className="text-[#475569]">{calc.label}</span>
                          <span className="font-mono text-[#047857] text-right shrink-0">
                            {calc.value}
                            {calc.unit ? ` ${calc.unit}` : ""}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {missingFields.length > 0 && (
                  <div className="px-2.5 py-1.5 rounded bg-[#FFFBEB] border border-[#FDE68A] text-[10px] font-mono text-[#92400E]">
                    Missing (Defaulted): {missingFields.join(", ")}
                  </div>
                )}

                {solution.explanation?.assumptions && (
                  <div className="px-2.5 py-1.5 rounded bg-[#F8FAFC] border border-[#E2E8F0] text-[10px] text-[#334155]">
                    <span className="font-mono font-semibold text-[#0F172A]">Assumptions: </span>
                    <span>{solution.explanation.assumptions}</span>
                  </div>
                )}

                {solution.explanation?.verification_report && (() => {
                  const vr = solution.explanation.verification_report;
                  const fvr = vr.final_verification_report;
                  const badgeStatus = fvr?.status || "VERIFIED";
                  const badgeStyle =
                    badgeStatus === "ERROR"
                      ? "bg-[#FFF1F2] border-[#FDA4AF] text-[#9F1239]"
                      : badgeStatus === "WARNING"
                      ? "bg-[#FFFBEB] border-[#FDE68A] text-[#92400E]"
                      : "bg-[#ECFDF5] border-[#A7F3D0] text-[#065F46]";
                  return (
                    <div className={`px-2.5 py-2 rounded border text-[10px] font-mono space-y-1 ${badgeStyle}`}>
                      <div className="flex items-center justify-between gap-2 font-semibold">
                        <span>
                          Verification: {vr.checks_passed}/{vr.checks_total} (max err {vr.max_error_mm} mm)
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-white/80 border border-current text-[9px]">
                          {badgeStatus}
                        </span>
                      </div>
                      {vr.error_checking_report && (
                        <div className="text-[9.5px] opacity-90 leading-snug">
                          Loop: {vr.error_checking_report.iterations} pass(es) | Auto-fixes: {vr.error_checking_report.auto_corrections.length} | Remaining errors: {vr.error_checking_report.remaining_errors.length}
                        </div>
                      )}
                      {fvr && (
                        <div className="text-[9.5px] opacity-90 leading-snug space-y-0.5 border-t border-current/20 pt-1">
                          <div>
                            Divisions: {fvr.construction_divisions} | {fvr.projection_convention}
                          </div>
                          {(fvr.starting_position || fvr.ending_position) && (
                            <div>
                              Start: {fvr.starting_position ? `${fvr.starting_position.label}(${fvr.starting_position.x},${fvr.starting_position.y})` : "N/A"} | End: {fvr.ending_position ? `${fvr.ending_position.label}(${fvr.ending_position.x},${fvr.ending_position.y})` : "N/A"}
                            </div>
                          )}
                          <div>T/N: {fvr.tangent_normal_verification}</div>
                        </div>
                      )}
                    </div>
                  );
                })()}

                <div>
                  <div className="text-[10px] font-mono uppercase tracking-wider text-[#475569] mb-1">
                    Given Parameters
                  </div>
                  <div className="grid grid-cols-1 min-[360px]:grid-cols-2 gap-1">
                    {buildGivenDataRows(topic, params).map((row, idx) => (
                      <div
                        key={idx}
                        className="flex items-center justify-between gap-1 text-[10.5px] bg-white px-2 py-1 rounded border border-[#E2E8F0] min-w-0"
                        title={`${row.label}: ${row.value}`}
                      >
                        <span className="text-[#475569] truncate">{row.label}</span>
                        <span className="font-mono text-[#1D4ED8] shrink-0">
                          {row.value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>

                {visiblePointRows.length > 0 && viewMode !== "3d" && (
                  <div>
                    <div className="text-[10px] font-mono uppercase tracking-wider text-[#475569] mb-1">
                      Colour-Coded Point Identification ({visiblePointRows.length})
                    </div>
                    <div className="max-h-36 overflow-y-auto grid grid-cols-1 gap-1 pr-0.5">
                      {visiblePointRows.map((pt, idx) => (
                        <div
                          key={`${pt.label}_${pt.view}_${idx}`}
                          className="flex items-center justify-between gap-1.5 px-2 py-0.5 rounded bg-white border border-[#E2E8F0] text-[10px] font-mono text-[#0F172A]"
                        >
                          <span className="flex items-center gap-1.5 min-w-0 truncate">
                            <span
                              className="inline-block w-2.5 h-2.5 rounded-full border border-[#0F172A] shrink-0"
                              style={{ backgroundColor: pt.color }}
                            />
                            <span className="truncate">
                              {pt.colorName} {pt.pointDisplay.includes("=") ? ":" : "="}{" "}
                              <strong>{pt.pointDisplay}</strong> ({pt.view.toUpperCase()})
                            </span>
                          </span>
                          <span className="text-[#475569] shrink-0">
                            ({pt.coords[0].toFixed(1)}, {pt.coords[1].toFixed(1)})
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Atomic Construction Timeline (Never spoils future explanations before execution) */}
            {solution && (
              <div className="p-3.5 space-y-1.5">
                <div className="flex items-center justify-between gap-2 mb-1">
                  <div className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                    Construction Timeline ({Math.min(currentStep, maxSteps)} / {maxSteps})
                  </div>
                  {solution.timeline?.definition && (
                    <span className="text-[10px] font-mono text-[#64748B]">
                      {solution.timeline.definition.macro_steps} stages
                    </span>
                  )}
                </div>
                {(solution.timeline?.events && solution.timeline.events.length > 0
                  ? solution.timeline.events
                  : solution.steps.map((s) => ({
                      frame: s.step,
                      macro_step: s.step,
                      operation_type: "step",
                      title: s.title,
                      description: s.description,
                      action_label: s.action_label || s.title,
                      current_point: s.from_point || null,
                      current_line: s.to_point || null,
                      length_mm: s.length_mm || null,
                      angle_deg: s.angle_deg || null,
                      formula: s.formula || null,
                    }))
                ).map((ev) => {
                  const isActive = currentStep === ev.frame;
                  const isCompleted = currentStep > ev.frame;
                  const isFuture = ev.frame > currentStep;
                  return (
                    <button
                      key={ev.frame}
                      type="button"
                      onClick={() => {
                        setPlaying(false);
                        setCurrentStep(ev.frame);
                      }}
                      className={`w-full text-left p-2.5 rounded-md border text-xs transition-colors ${
                        isActive
                          ? "bg-[#EFF6FF] border-[#93C5FD] text-[#0F172A] shadow-2xs"
                          : isCompleted
                          ? "bg-white border-[#E2E8F0] text-[#334155] hover:border-[#CBD5E1]"
                          : "bg-[#F8FAFC] border-[#E2E8F0]/70 text-[#94A3B8] hover:border-[#CBD5E1]"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div
                          className={`font-mono font-semibold text-[11px] ${
                            isActive ? "text-[#1D4ED8]" : isCompleted ? "text-[#0F172A]" : "text-[#64748B]"
                          }`}
                        >
                          Step {ev.frame}: {isFuture ? ev.action_label : ev.title}
                        </div>
                        <span className="font-mono text-[9.5px] text-[#64748B] shrink-0">
                          Stage {ev.macro_step}
                        </span>
                      </div>
                      {isFuture ? (
                        <div className="text-[10.5px] text-[#94A3B8] mt-0.5 italic">
                          Upcoming operation (explanation unlocks at Step {ev.frame})
                        </div>
                      ) : (
                        <>
                          <div className="text-[11px] text-[#475569] mt-0.5 leading-relaxed">
                            {ev.description}
                          </div>
                          {isActive && (
                            <div className="mt-1.5 p-1.5 rounded bg-white/90 border border-[#BFDBFE] grid grid-cols-1 gap-0.5 text-[9.5px] font-mono text-[#0F172A]">
                              <div><strong>STEP {ev.frame}:</strong> {ev.title}</div>
                              <div><strong>ACTION:</strong> {ev.action_label}</div>
                              <div>
                                <strong>POINTS:</strong>{" "}
                                {"points_involved" in ev && ev.points_involved && ev.points_involved.length > 0
                                  ? ev.points_involved.join(", ")
                                  : ev.current_point || "N/A"}
                              </div>
                              <div>
                                <strong>DIMENSIONS:</strong>{" "}
                                {"dimensions" in ev && ev.dimensions
                                  ? ev.dimensions
                                  : ev.length_mm
                                  ? `${ev.length_mm} mm`
                                  : "Reference geometry"}
                                {" | "}
                                <strong>ANGLE:</strong>{" "}
                                {"angle" in ev && ev.angle
                                  ? ev.angle
                                  : ev.angle_deg
                                  ? `${ev.angle_deg}°`
                                  : "N/A"}
                              </div>
                              <div>
                                <strong>METHOD:</strong>{" "}
                                {"construction_method" in ev && ev.construction_method
                                  ? ev.construction_method
                                  : solution.method || solution.title}
                              </div>
                              <div>
                                <strong>FORMULA:</strong> {ev.formula || "Geometric invariant"}
                              </div>
                              <div>
                                <strong>VERIFICATION:</strong>{" "}
                                {"verification" in ev && ev.verification
                                  ? ev.verification
                                  : "Coordinates verified"}
                              </div>
                              <div>
                                <strong>EXPECTED RESULT:</strong>{" "}
                                {"expected_result" in ev && ev.expected_result
                                  ? ev.expected_result
                                  : ev.title}
                              </div>
                            </div>
                          )}
                        </>
                      )}
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        </aside>
      </div>

      <CameraCaptureCropModal
        open={cameraModalOpen}
        onClose={() => setCameraModalOpen(false)}
        onConfirmCrop={({ file: croppedFile }) => {
          setCameraModalOpen(false);
          void handleGenerateSolution("", true, [croppedFile]);
        }}
      />
    </div>
  );
}

function buildGivenDataRows(
  topic: EDTopic,
  params: Record<string, unknown>
): { label: string; value: string }[] {
  if (topic === "scales") {
    const scaleType = String(params.scale_type ?? "diagonal");
    if (scaleType === "scale_of_chords") {
      return [
        { label: "Scale Type", value: "Scale Of Chords" },
        { label: "Angle Range", value: "0° – 90°" },
      ];
    }
    const maxVal = params.max_length_value ?? 6;
    const maxUnit = String(params.max_unit ?? "m");
    const target = Number(params.target_reading ?? 0);
    const rows: { label: string; value: string }[] = [
      { label: "Scale Type", value: formatOptionLabel(scaleType) },
      { label: "Representative Fraction", value: `${params.rf_numerator ?? 1} : ${params.rf_denominator ?? 50}` },
      { label: "Maximum Length", value: `${maxVal} ${maxUnit}` },
    ];
    if (target > 0) {
      rows.push({ label: "Distance To Mark", value: `${target} ${maxUnit}` });
    }
    return rows;
  }
  const rows: { label: string; value: string }[] = [
    { label: "Topic", value: formatOptionLabel(topic) },
  ];
  if (topic === "lines" && (params.label_start || params.label_end)) {
    rows.push({
      label: "Points",
      value: `${String(params.label_start ?? "A")}-${String(params.label_end ?? "B")}`,
    });
  }
  if (params.drawing_scale_num && params.drawing_scale_den) {
    rows.push({
      label: "Scale",
      value: `${params.drawing_scale_num}:${params.drawing_scale_den}`,
    });
  }
  for (const [key, raw] of Object.entries(params)) {
    if (
      raw === undefined ||
      raw === null ||
      raw === "" ||
      [
        "rf_derivation",
        "parameter_provenance",
        "label_start",
        "label_end",
        "drawing_scale_num",
        "drawing_scale_den",
      ].includes(key)
    ) {
      continue;
    }
    const unit =
      key.endsWith("_deg")
        ? "°"
        : ["length", "major_axis", "minor_axis", "base_width", "height", "radius", "directing_radius", "pitch", "hp_dist", "vp_dist", "true_length", "start_hp_dist", "start_vp_dist", "size", "width", "base_size", "section_height_z", "focus_directrix_dist"].includes(key)
        ? " mm"
        : "";
    const formatted =
      key === "hp_pos" || key === "start_hp_pos"
        ? HP_POS_LABELS[normalizeHpPosValue(raw)] || formatOptionLabel(String(raw))
        : key === "vp_pos" || key === "start_vp_pos"
        ? VP_POS_LABELS[normalizeVpPosValue(raw)] || formatOptionLabel(String(raw))
        : typeof raw === "string"
        ? formatOptionLabel(raw)
        : String(raw);
    rows.push({
      label: formatOptionLabel(key.replace(/_deg$/, "")),
      value: `${formatted}${unit}`,
    });
  }
  return rows;
}

function formatOptionLabel(opt: string): string {
  const acronyms: Record<string, string> = {
    sss: "SSS",
    sas: "SAS",
    l: "L",
    hp: "HP",
    vp: "VP",
    xy: "XY",
    rf: "RF",
  };
  return opt
    .split("_")
    .map((word) => {
      const lower = word.toLowerCase();
      if (acronyms[lower]) return acronyms[lower];
      return lower.charAt(0).toUpperCase() + lower.slice(1);
    })
    .join(" ");
}

const AssistantMessageBody = React.memo(function AssistantMessageBody({
  text,
}: {
  text: string;
}) {
  const blocks = text.split(/```(?:[a-zA-Z]*\n)?([\s\S]*?)```/g);
  return (
    <div className="space-y-2 leading-relaxed text-[#0F172A]">
      {blocks.map((block, bIdx) => {
        if (bIdx % 2 === 1) {
          return (
            <pre
              key={bIdx}
              className="p-2 rounded bg-[#F8FAFC] border border-[#E2E8F0] font-mono text-[10px] leading-snug text-[#0F172A] overflow-x-auto whitespace-pre"
            >
              {block.trimEnd()}
            </pre>
          );
        }
        const lines = block.split(/\r?\n/);
        return (
          <div key={bIdx} className="space-y-1.5">
            {lines.map((line, lIdx) => {
              const trimmed = line.trim();
              if (!trimmed) return null;
              const normalized = trimmed
                .replace(/^#{1,4}\s*/, "")
                .replace(/\*\*/g, "");
              const headingMatch = normalized.match(
                /^(?:[A-G]\.\s*)?(Given Data|Given|Interpretation|Required To Find|Required|Construction Method|Geometrical Interpretation|Concept|Geometrical Calculations|Mathematical Calculations|Calculations|Construction Steps|Construction Procedure|Final Result|Final Answer|Verification|What Happens Here|Why This Step Is Required|Governing Formula|Connection From Previous Step(?:\s*\([^)]+\))?|What This Enables Next(?:\s*\([^)]+\))?|Common Mistake to Avoid|Relevant Calculated Values|Principle|Avoid Common Mistake|Important Tip|First-Angle Vs\.? Third-Angle Projection)(?:\:\s*(.*)|\s*)$/i
              );
              if (headingMatch) {
                const rawLabel = trimmed
                  .replace(/^#{1,4}\s*/, "")
                  .replace(/\*\*/g, "")
                  .split(":")[0]
                  .trim();
                return (
                  <div key={lIdx} className="pt-0.5">
                    <span className="font-semibold text-[#1D4ED8]">
                      {rawLabel}:{" "}
                    </span>
                    {headingMatch[2] && (
                      <span className="text-[#1E293B]">{headingMatch[2]}</span>
                    )}
                  </div>
                );
              }
              return (
                <div key={lIdx} className="text-[#1E293B] whitespace-pre-wrap">
                  {trimmed.replace(/\*\*(.*?)\*\*/g, "$1")}
                </div>
              );
            })}
          </div>
        );
      })}
    </div>
  );
});

function ParamNumber({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
}) {
  const [draft, setDraft] = useState<string>(() =>
    Number.isFinite(value) ? String(value) : ""
  );
  const focusedRef = useRef(false);

  useEffect(() => {
    if (focusedRef.current) return;
    const nextStr = Number.isFinite(value) ? String(value) : "";
    setDraft(nextStr);
  }, [value]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    let raw = e.target.value;
    if (raw === "" || raw === "-" || raw === "." || raw === "-.") {
      setDraft(raw);
      return;
    }
    // Strip redundant leading zeros before digits (e.g. "01" -> "1", "-012" -> "-12") while keeping "0.5" intact
    raw = raw.replace(/^(-?)0+(\d)/, "$1$2");
    if (!/^-?\d*\.?\d*$/.test(raw)) {
      return;
    }
    setDraft(raw);
    const parsed = Number(raw);
    if (Number.isFinite(parsed)) {
      onChange(parsed);
    }
  };

  const handleBlur = () => {
    focusedRef.current = false;
    const trimmed = draft.trim();
    if (trimmed === "" || trimmed === "-" || trimmed === "." || trimmed === "-.") {
      setDraft("0");
      if (value !== 0) {
        onChange(0);
      }
      return;
    }
    const parsed = Number(trimmed);
    if (Number.isFinite(parsed)) {
      setDraft(String(parsed));
      onChange(parsed);
    } else {
      setDraft(Number.isFinite(value) ? String(value) : "0");
    }
  };

  return (
    <div className="min-w-0">
      <label className="text-[10px] font-mono text-[#475569] block mb-1 truncate">
        {label}
      </label>
      <input
        type="text"
        inputMode="decimal"
        value={draft}
        onFocus={() => {
          focusedRef.current = true;
        }}
        onChange={handleChange}
        onBlur={handleBlur}
        className="w-full min-w-0 rounded-md bg-white border border-[#CBD5E1] px-2.5 py-2 sm:py-1.5 text-xs font-mono text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
      />
    </div>
  );
}

function ParamText({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <div className="min-w-0">
      <label className="text-[10px] font-mono text-[#475569] block mb-1 truncate">
        {label}
      </label>
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="w-full min-w-0 rounded-md bg-white border border-[#CBD5E1] px-2.5 py-2 sm:py-1.5 text-xs font-mono text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
      />
    </div>
  );
}

function ParamSelect({
  label,
  value,
  options,
  optionLabels,
  onChange,
}: {
  label: string;
  value: string;
  options: string[];
  optionLabels?: Record<string, string>;
  onChange: (v: string) => void;
}) {
  const safeValue = options.includes(value) ? value : options[0] ?? "";
  return (
    <div className="min-w-0">
      <label className="text-[10px] font-mono text-[#475569] block mb-1 truncate">
        {label}
      </label>
      <select
        value={safeValue}
        onChange={(e) => onChange(e.target.value)}
        className="w-full min-w-0 rounded-md bg-white border border-[#CBD5E1] px-1.5 py-2 sm:py-1.5 text-[11px] font-mono text-[#0F172A] focus:outline-none focus:border-[#2563EB]"
      >
        {options.map((opt) => (
          <option key={opt} value={opt}>
            {optionLabels?.[opt] ?? formatOptionLabel(opt)}
          </option>
        ))}
      </select>
    </div>
  );
}
