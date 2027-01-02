"use client";

import React from "react";
import { useSearchParams } from "next/navigation";
import { StudioWorkspace } from "@/components/StudioWorkspace";
import { EDTopic } from "@/types/geometry";

const VALID_TOPICS = new Set<EDTopic>([
  "intro",
  "scales",
  "conics",
  "curves",
  "points",
  "lines",
  "planes",
  "solids",
  "sections",
  "development",
  "isometric_orthographic",
  "oblique_auxiliary",
  "intersections",
  "mechanisms_gears",
]);

function sanitizePlainParams(raw: unknown): Record<string, unknown> | undefined {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) {
    return undefined;
  }
  const clean: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(raw as Record<string, unknown>)) {
    if (k === "__proto__" || k === "constructor" || k === "prototype") continue;
    clean[k] = v;
  }
  return clean;
}

export function StudioClient() {
  const sp = useSearchParams();
  const topicParam = sp.get("topic");
  const topic: EDTopic =
    topicParam && VALID_TOPICS.has(topicParam as EDTopic)
      ? (topicParam as EDTopic)
      : "points";
  const rawParams = sp.get("params");
  const rawMissing = sp.get("missing");
  const q = (sp.get("q") || "").slice(0, 4000);
  const memoryId = (sp.get("memoryId") || "").slice(0, 128) || undefined;
  const queueId = (sp.get("queueId") || "").slice(0, 128) || undefined;
  const rawView = sp.get("view");
  const initialViewMode: "2d" | "3d" | "split" =
    rawView === "2d" ? "2d" : rawView === "3d" ? "3d" : "split";

  const hasExplicitParams = Boolean(topicParam || rawParams || q || queueId);

  let parsedParams: Record<string, unknown> | undefined = undefined;
  if (rawParams && rawParams.length <= 16000) {
    try {
      parsedParams = sanitizePlainParams(JSON.parse(rawParams));
    } catch {
      parsedParams = undefined;
    }
  }

  let parsedMissing: string[] | undefined = undefined;
  if (rawMissing && rawMissing.length <= 4000) {
    try {
      const m = JSON.parse(rawMissing);
      if (Array.isArray(m)) {
        parsedMissing = m.filter((x): x is string => typeof x === "string").slice(0, 12);
      }
    } catch {
      parsedMissing = undefined;
    }
  }

  const instanceKey = `${queueId || ""}:${memoryId || ""}:${topic}:${rawParams || ""}:${q}:${initialViewMode}`;

  return (
    <StudioWorkspace
      key={instanceKey}
      initialTopic={topic}
      initialParams={parsedParams}
      initialMissingFields={parsedMissing}
      initialQuestion={q}
      initialViewMode={initialViewMode}
      memoryId={memoryId}
      initialQueueId={queueId}
      hasExplicitParams={hasExplicitParams}
    />
  );
}
