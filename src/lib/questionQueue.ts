import { EDTopic, GeometrySolution } from "@/types/geometry";
import type { StudioView2D } from "./memoryStorage";

export interface QuestionQueueItem {
  id: string;
  index: number;
  questionNumber: string;
  questionText: string;
  sourceKind: string;
  sourceFilename?: string | null;
  topic: EDTopic | null;
  parameters: Record<string, unknown>;
  missingFields: string[];
  interpretNotice: string | null;
  clarificationNeeded: boolean;
  clarificationQuestion: string | null;
  solution: GeometrySolution | null;
  view2D?: StudioView2D;
  currentStep?: number;
  chatMessages?: { role: "user" | "assistant"; text: string; meta?: string }[];
  error?: string | null;
}

export interface QuestionQueueSession {
  queueId: string;
  sourceKind: string;
  warnings: string[];
  activeIndex: number;
  items: QuestionQueueItem[];
  updatedAt: string;
}

const QUEUE_STORAGE_PREFIX = "jds_question_queue_v1:";

export function saveQuestionQueueSession(session: QuestionQueueSession): void {
  if (typeof window === "undefined") return;
  try {
    // Store queue cleanly in sessionStorage (keeping solution JSON up to per-item sizes cleanly)
    window.sessionStorage.setItem(
      `${QUEUE_STORAGE_PREFIX}${session.queueId}`,
      JSON.stringify(session)
    );
  } catch {
    // If large solution payloads exceed sessionStorage quota, keep metadata + Question 1 only
    try {
      const compact: QuestionQueueSession = {
        ...session,
        items: session.items.map((it, idx) =>
          idx === session.activeIndex ? it : { ...it, solution: null }
        ),
      };
      window.sessionStorage.setItem(
        `${QUEUE_STORAGE_PREFIX}${session.queueId}`,
        JSON.stringify(compact)
      );
    } catch {
      // Ignore storage quota restrictions cleanly
    }
  }
}

export function loadQuestionQueueSession(queueId: string): QuestionQueueSession | null {
  if (typeof window === "undefined" || !queueId) return null;
  try {
    const raw = window.sessionStorage.getItem(`${QUEUE_STORAGE_PREFIX}${queueId}`);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as QuestionQueueSession;
    if (!parsed || !Array.isArray(parsed.items) || parsed.items.length === 0) {
      return null;
    }
    return parsed;
  } catch {
    return null;
  }
}

export function buildQuestionQueueFromBatch(
  batch: {
    source_kind: string;
    warnings?: string[];
    items: {
      index: number;
      question_number: string;
      question_text: string;
      source_kind: string;
      source_filename?: string | null;
      interpretation: {
        topic?: EDTopic | null;
        detected_construction?: string | null;
        parameters: Record<string, unknown>;
        confidence: number;
        confidence_tier?: string;
        clarification_needed: boolean;
        clarification_question?: string | null;
        missing_fields: string[];
      };
      solution?: GeometrySolution | null;
    }[];
  },
  queueId?: string
): QuestionQueueSession {
  const qid =
    queueId || `queue_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  const mapped: QuestionQueueItem[] = batch.items.map((it, idx) => {
    const interp = it.interpretation;
    const topicVal = (interp.topic || null) as EDTopic | null;
    const confPct = Math.round((interp.confidence || 0) * 100);
    const tierTag = interp.confidence_tier
      ? ` · ${interp.confidence_tier.toUpperCase()}`
      : "";
    const label = interp.detected_construction || topicVal || "Construction";
    const notice = topicVal
      ? interp.clarification_needed
        ? `Detected ${label} — Clarification Needed`
        : `Detected ${label} (${confPct}%${tierTag})`
      : null;

    return {
      id: `${qid}_item_${idx + 1}`,
      index: idx + 1,
      questionNumber: it.question_number || String(idx + 1),
      questionText: it.question_text,
      sourceKind: it.source_kind || batch.source_kind,
      sourceFilename: it.source_filename || null,
      topic: topicVal,
      parameters: interp.parameters || {},
      missingFields: interp.missing_fields || [],
      interpretNotice: notice,
      clarificationNeeded: Boolean(interp.clarification_needed),
      clarificationQuestion: interp.clarification_question || null,
      solution: it.solution || null,
      error: interp.clarification_needed
        ? interp.clarification_question || "Question requires clarification."
        : null,
    };
  });

  return {
    queueId: qid,
    sourceKind: batch.source_kind,
    warnings: batch.warnings || [],
    activeIndex: 0,
    items: mapped,
    updatedAt: new Date().toISOString(),
  };
}
