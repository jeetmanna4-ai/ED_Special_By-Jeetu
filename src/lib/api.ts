import { EDTopic, GeometrySolution, InterpretationResult } from "@/types/geometry";

const API_BASE = (() => {
  const raw = (process.env.NEXT_PUBLIC_API_URL || "").trim();
  if (raw) {
    try {
      const parsed = new URL(raw);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") {
        return parsed.origin;
      }
    } catch {
      // Ignore malformed custom URL
    }
  }
  if (typeof window !== "undefined") {
    // Use same-origin `/api/...` routes in the browser:
    // - Next.js dev rewrites proxy `/api/*` -> `http://127.0.0.1:8000/api/*` (works on localhost AND LAN mobile IPs)
    // - Vercel production routes `/api/*` directly to the unified serverless FastAPI app.
    return "";
  }
  return "http://127.0.0.1:8000";
})();

export type ApiErrorCategory =
  | "offline"
  | "connectivity"
  | "timeout"
  | "auth"
  | "rate_limit"
  | "calculation"
  | "unsupported"
  | "invalid_ai"
  | "backend"
  | "cancelled";

export class ApiRequestError extends Error {
  category: ApiErrorCategory;
  status?: number;
  retryable: boolean;

  constructor(
    message: string,
    category: ApiErrorCategory,
    status?: number,
    retryable = true
  ) {
    super(message);
    this.name = "ApiRequestError";
    this.category = category;
    this.status = status;
    this.retryable = retryable;
  }
}

export const AI_CONNECTIVITY_MESSAGE =
  "AI IS NOT RESPONDING\nA connectivity problem prevented the question from being analysed.\nPlease check your internet connection and try again.";

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs = 15000,
  externalSignal?: AbortSignal
): Promise<Response> {
  if (externalSignal?.aborted) {
    throw new ApiRequestError("Request cancelled by user.", "cancelled", undefined, false);
  }
  if (typeof navigator !== "undefined" && !navigator.onLine) {
    throw new ApiRequestError(AI_CONNECTIVITY_MESSAGE, "offline", undefined, true);
  }
  const controller = new AbortController();
  let abortedByCaller = false;
  const onExternalAbort = () => {
    abortedByCaller = true;
    controller.abort("cancelled");
  };
  if (externalSignal) {
    externalSignal.addEventListener("abort", onExternalAbort, { once: true });
  }
  const timer = setTimeout(() => controller.abort("timeout"), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err: unknown) {
    if (abortedByCaller || externalSignal?.aborted) {
      throw new ApiRequestError("Request cancelled by user.", "cancelled", undefined, false);
    }
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiRequestError(
        "AI IS NOT RESPONDING\nRequest timed out while waiting for the analysis service.\nPlease check your connection and try again.",
        "timeout",
        408,
        true
      );
    }
    if (typeof navigator !== "undefined" && !navigator.onLine) {
      throw new ApiRequestError(AI_CONNECTIVITY_MESSAGE, "offline", undefined, true);
    }
    throw new ApiRequestError(AI_CONNECTIVITY_MESSAGE, "connectivity", undefined, true);
  } finally {
    clearTimeout(timer);
    if (externalSignal) {
      externalSignal.removeEventListener("abort", onExternalAbort);
    }
  }
}

async function buildHttpError(res: Response, fallback: string): Promise<ApiRequestError> {
  let detail = "";
  try {
    const data = await res.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      detail = data.detail.trim();
    }
  } catch {
    detail = "";
  }
  const st = res.status;
  if (st === 401 || st === 403) {
    return new ApiRequestError(
      detail || `API Authentication Error (${st}): Credentials or permission check failed.`,
      "auth",
      st,
      false
    );
  }
  if (st === 429) {
    return new ApiRequestError(
      detail || "Rate Limit Reached (429): Too many requests. Please wait briefly and try again.",
      "rate_limit",
      st,
      true
    );
  }
  if (st === 408 || st === 504) {
    return new ApiRequestError(
      detail || "AI IS NOT RESPONDING\nThe server timed out while processing your question.\nPlease try again.",
      "timeout",
      st,
      true
    );
  }
  if (st === 400 || st === 422) {
    const isUnsupported = /unsupported/i.test(detail);
    return new ApiRequestError(
      detail || fallback,
      isUnsupported ? "unsupported" : "calculation",
      st,
      false
    );
  }
  if (st === 502 || st === 503) {
    return new ApiRequestError(
      AI_CONNECTIVITY_MESSAGE,
      "connectivity",
      st,
      true
    );
  }
  return new ApiRequestError(
    detail || `${fallback} (HTTP ${st})`,
    "backend",
    st,
    true
  );
}

export async function solveGeometry(
  topic: EDTopic,
  parameters: Record<string, unknown>,
  questionText?: string,
  signal?: AbortSignal
): Promise<GeometrySolution> {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solve`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, parameters, question_text: questionText }),
    },
    15000,
    signal
  );
  if (!res.ok) {
    throw await buildHttpError(res, "Failed to calculate geometry");
  }
  try {
    return await res.json();
  } catch {
    throw new ApiRequestError("Invalid AI/Geometry JSON response received.", "invalid_ai", res.status, true);
  }
}

export async function interpretQuestion(
  text?: string,
  file?: File | null,
  teacherMethod?: string,
  signal?: AbortSignal
): Promise<InterpretationResult> {
  const formData = new FormData();
  if (text) formData.append("text", text);
  if (file) formData.append("file", file);
  if (teacherMethod) formData.append("teacher_method", teacherMethod);

  const res = await fetchWithTimeout(
    `${API_BASE}/api/interpret`,
    { method: "POST", body: formData },
    45000,
    signal
  );
  if (!res.ok) {
    throw await buildHttpError(res, "Question interpretation failed");
  }
  try {
    return await res.json();
  } catch {
    throw new ApiRequestError("Invalid AI response payload returned from interpretation service.", "invalid_ai", res.status, true);
  }
}

export async function saveSolution(payload: {
  title: string;
  topic: string;
  question_text?: string;
  parameters: Record<string, unknown>;
  solution_data: GeometrySolution;
}) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solutions`,
    {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    12000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to save solution");
  return res.json();
}

export async function listSavedSolutions() {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solutions`,
    { credentials: "include" },
    10000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to list saved solutions");
  return res.json();
}

export async function deleteSavedSolution(id: number) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solutions/${encodeURIComponent(String(id))}`,
    { method: "DELETE", credentials: "include" },
    10000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to delete solution");
  return res.json();
}

export async function chatWithEngineeringModel(
  payload: {
    message: string;
    topic: string;
    parameters: Record<string, unknown>;
    current_step: number;
    solution_summary: Partial<GeometrySolution>;
  },
  signal?: AbortSignal
) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/nvidia/chat`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    45000,
    signal
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to get AI tutor response");
  return res.json() as Promise<{
    reply: string;
    provider: string;
    model: string;
    suggested_parameters?: Record<string, unknown> | null;
    suggested_topic?: string | null;
    mutation_summary?: string[];
    warnings?: string[];
  }>;
}

export async function fetchPlaylistInventory(params?: {
  topic?: string;
  status?: string;
  search?: string;
  limit?: number;
  offset?: number;
}) {
  const qs = new URLSearchParams();
  if (params?.topic && params.topic !== "all") qs.set("topic", params.topic);
  if (params?.status && params.status !== "all") qs.set("status", params.status);
  if (params?.search?.trim()) qs.set("search", params.search.trim());
  if (params?.limit) qs.set("limit", String(params.limit));
  if (params?.offset) qs.set("offset", String(params.offset));
  const res = await fetchWithTimeout(
    `${API_BASE}/api/knowledge/playlist?${qs.toString()}`,
    {},
    12000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to load playlist inventory");
  return res.json() as Promise<{
    playlist_id: string;
    playlist_title: string;
    channel: string;
    playlist_url: string;
    total_videos: number;
    reported_playlist_count: number;
    filtered_count: number;
    status_breakdown: Record<string, number>;
    topic_breakdown: Record<string, number>;
    access_honesty_policy: string;
    unavailable_note: string;
    videos: import("@/types/geometry").PlaylistVideoItem[];
  }>;
}

export async function fetchCourseMethods(params?: {
  topic?: string;
  status?: string;
}) {
  const qs = new URLSearchParams();
  if (params?.topic && params.topic !== "all") qs.set("topic", params.topic);
  if (params?.status && params.status !== "all") qs.set("status", params.status);
  const res = await fetchWithTimeout(
    `${API_BASE}/api/knowledge/course-methods?${qs.toString()}`,
    {},
    10000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to load course methods");
  return res.json();
}

export async function contributeVideoStudyNotes(payload: {
  video_id: string;
  user_transcript?: string;
  notes_text?: string;
  artifact_summary?: string;
  visual_studied?: boolean;
}) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/knowledge/contribute-video-notes`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    12000
  );
  if (!res.ok) throw await buildHttpError(res, "Failed to save video study contribution");
  return res.json();
}
