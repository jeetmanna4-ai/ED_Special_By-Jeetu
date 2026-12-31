import { EDTopic } from "@/types/geometry";

export type StudioViewMode = "2d" | "3d" | "split";
export type StudioView2D =
  | "combined"
  | "front"
  | "top"
  | "side"
  | "true_shape"
  | "development";
export type StudioCameraMode = "perspective" | "orthographic";

export interface MemoryChatMessage {
  role: "user" | "assistant";
  text: string;
  meta?: string;
}

export interface MemoryWorkEntry {
  id: string;
  kind: "studio" | "upload_draft";
  title: string;
  topic: EDTopic;
  questionText: string;
  parameters: Record<string, unknown>;
  viewMode: StudioViewMode;
  view2D: StudioView2D;
  cameraMode: StudioCameraMode;
  currentStep: number;
  chatMessages: MemoryChatMessage[];
  savedToLibrary: boolean;
  createdAt: string;
  updatedAt: string;
}

export interface UploadDraft {
  text: string;
  teacherMethod: string;
  updatedAt: string;
}

const ENTRIES_KEY = "jds_memory_entries_v1";
const ACTIVE_SESSION_KEY = "jds_active_session_id_v1";
const UPLOAD_DRAFT_KEY = "jds_upload_draft_v1";
const MAX_MEMORY_ENTRIES = 40;

function hasStorage(): boolean {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

function stripUnsafeKeys(obj: unknown): Record<string, unknown> {
  if (!obj || typeof obj !== "object" || Array.isArray(obj)) return {};
  const clean: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(obj as Record<string, unknown>)) {
    if (k === "__proto__" || k === "constructor" || k === "prototype") continue;
    clean[k] = v;
  }
  return clean;
}

export function listMemoryEntries(): MemoryWorkEntry[] {
  if (!hasStorage()) return [];
  try {
    const raw = window.localStorage.getItem(ENTRIES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return (parsed as MemoryWorkEntry[])
      .map((entry) => ({
        ...entry,
        parameters: stripUnsafeKeys(entry?.parameters),
      }))
      .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime());
  } catch {
    return [];
  }
}

function writeMemoryEntries(entries: MemoryWorkEntry[]): void {
  if (!hasStorage()) return;
  try {
    const trimmed = [...entries]
      .sort(
        (a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime()
      )
      .slice(0, MAX_MEMORY_ENTRIES);
    window.localStorage.setItem(ENTRIES_KEY, JSON.stringify(trimmed));
  } catch {
    // Ignore storage quota errors cleanly
  }
}

export function getMemoryEntry(id: string): MemoryWorkEntry | null {
  if (!id) return null;
  return listMemoryEntries().find((e) => e.id === id) || null;
}

export function getActiveMemorySessionId(): string | null {
  if (!hasStorage()) return null;
  try {
    return window.localStorage.getItem(ACTIVE_SESSION_KEY);
  } catch {
    return null;
  }
}

export function setActiveMemorySessionId(id: string | null): void {
  if (!hasStorage()) return;
  try {
    if (id) window.localStorage.setItem(ACTIVE_SESSION_KEY, id);
    else window.localStorage.removeItem(ACTIVE_SESSION_KEY);
  } catch {
    // Ignore storage errors
  }
}

export function getActiveMemorySession(): MemoryWorkEntry | null {
  const activeId = getActiveMemorySessionId();
  if (activeId) {
    const found = getMemoryEntry(activeId);
    if (found && found.kind === "studio") return found;
  }
  const entries = listMemoryEntries();
  return entries.find((e) => e.kind === "studio") || null;
}

export function upsertMemoryEntry(
  input: Omit<MemoryWorkEntry, "createdAt" | "updatedAt">
): MemoryWorkEntry {
  const now = new Date().toISOString();
  const entries = listMemoryEntries();
  const existingIdx = entries.findIndex((e) => e.id === input.id);
  const createdAt = existingIdx >= 0 ? entries[existingIdx].createdAt : now;
  const next: MemoryWorkEntry = {
    ...input,
    parameters: stripUnsafeKeys(input.parameters),
    createdAt,
    updatedAt: now,
  };
  const updated =
    existingIdx >= 0
      ? entries.map((e, i) => (i === existingIdx ? next : e))
      : [next, ...entries];
  writeMemoryEntries(updated);
  if (input.kind === "studio") {
    setActiveMemorySessionId(input.id);
  }
  return next;
}

export function markMemoryEntrySaved(id: string): void {
  const entries = listMemoryEntries();
  const idx = entries.findIndex((e) => e.id === id);
  if (idx < 0) return;
  entries[idx] = {
    ...entries[idx],
    savedToLibrary: true,
    updatedAt: new Date().toISOString(),
  };
  writeMemoryEntries(entries);
}

export function deleteMemoryEntry(id: string): void {
  const entries = listMemoryEntries().filter((e) => e.id !== id);
  writeMemoryEntries(entries);
  if (getActiveMemorySessionId() === id) {
    const nextStudio = entries.find((e) => e.kind === "studio");
    setActiveMemorySessionId(nextStudio ? nextStudio.id : null);
  }
}

export function clearAllMemoryEntries(): void {
  if (!hasStorage()) return;
  try {
    window.localStorage.removeItem(ENTRIES_KEY);
    window.localStorage.removeItem(ACTIVE_SESSION_KEY);
    window.localStorage.removeItem(UPLOAD_DRAFT_KEY);
  } catch {
    // Ignore storage errors
  }
}

export function saveUploadDraft(text: string, teacherMethod: string): void {
  if (!hasStorage()) return;
  try {
    const trimmed = text.trim();
    if (!trimmed && !teacherMethod.trim()) {
      window.localStorage.removeItem(UPLOAD_DRAFT_KEY);
      return;
    }
    const payload: UploadDraft = {
      text,
      teacherMethod,
      updatedAt: new Date().toISOString(),
    };
    window.localStorage.setItem(UPLOAD_DRAFT_KEY, JSON.stringify(payload));
  } catch {
    // Ignore storage errors
  }
}

export function loadUploadDraft(): UploadDraft | null {
  if (!hasStorage()) return null;
  try {
    const raw = window.localStorage.getItem(UPLOAD_DRAFT_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as UploadDraft;
  } catch {
    return null;
  }
}

export function clearUploadDraft(): void {
  if (!hasStorage()) return;
  try {
    window.localStorage.removeItem(UPLOAD_DRAFT_KEY);
  } catch {
    // Ignore storage errors
  }
}
