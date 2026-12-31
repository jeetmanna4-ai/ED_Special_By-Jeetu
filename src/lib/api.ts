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
    const host = window.location.hostname;
    if (host === "localhost" || host === "127.0.0.1") {
      return "http://localhost:8000";
    }
    // On Vercel or any unified production host, use same-origin `/api/...` routes
    return "";
  }
  return "http://127.0.0.1:8000";
})();

async function fetchWithTimeout(
  url: string,
  options: RequestInit = {},
  timeoutMs = 15000
): Promise<Response> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } catch (err: unknown) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("Request timed out. The server or AI model took too long to respond.");
    }
    if (typeof navigator !== "undefined" && !navigator.onLine) {
      throw new Error("Your device appears to be offline. Please check your network connection.");
    }
    throw new Error(
      `Cannot connect to the Jeetu Drafting Studio backend (${API_BASE}). Please ensure the backend server is running.`
    );
  } finally {
    clearTimeout(timer);
  }
}

async function parseErrorDetail(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json();
    if (typeof data?.detail === "string" && data.detail.trim()) {
      return data.detail;
    }
    return fallback;
  } catch {
    return `${fallback} (HTTP ${res.status})`;
  }
}

export async function solveGeometry(
  topic: EDTopic,
  parameters: Record<string, unknown>,
  questionText?: string
): Promise<GeometrySolution> {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solve`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ topic, parameters, question_text: questionText }),
    },
    15000
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res, "Failed to solve geometry"));
  }
  return res.json();
}

export async function interpretQuestion(
  text?: string,
  file?: File | null,
  teacherMethod?: string
): Promise<InterpretationResult> {
  const formData = new FormData();
  if (text) formData.append("text", text);
  if (file) formData.append("file", file);
  if (teacherMethod) formData.append("teacher_method", teacherMethod);

  const res = await fetchWithTimeout(
    `${API_BASE}/api/interpret`,
    { method: "POST", body: formData },
    45000
  );
  if (!res.ok) {
    throw new Error(await parseErrorDetail(res, "Question interpretation failed"));
  }
  return res.json();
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
  if (!res.ok) throw new Error(await parseErrorDetail(res, "Failed to save solution"));
  return res.json();
}

export async function listSavedSolutions() {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solutions`,
    { credentials: "include" },
    10000
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res, "Failed to list saved solutions"));
  return res.json();
}

export async function deleteSavedSolution(id: number) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/solutions/${encodeURIComponent(String(id))}`,
    { method: "DELETE", credentials: "include" },
    10000
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res, "Failed to delete solution"));
  return res.json();
}

export async function fetchNvidiaStatus() {
  const res = await fetchWithTimeout(`${API_BASE}/api/nvidia/status`, {}, 12000);
  if (!res.ok) throw new Error(await parseErrorDetail(res, "Failed to fetch NVIDIA NIM status"));
  return res.json();
}

export async function chatWithEngineeringModel(payload: {
  message: string;
  topic: string;
  parameters: Record<string, unknown>;
  current_step: number;
  solution_summary: Partial<GeometrySolution>;
}) {
  const res = await fetchWithTimeout(
    `${API_BASE}/api/nvidia/chat`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
    45000
  );
  if (!res.ok) throw new Error(await parseErrorDetail(res, "Failed to get AI tutor response"));
  return res.json() as Promise<{
    reply: string;
    provider: string;
    model: string;
    warnings?: string[];
  }>;
}
