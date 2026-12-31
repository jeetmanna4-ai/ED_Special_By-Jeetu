"use client";

import React from "react";
import { useSearchParams } from "next/navigation";
import { StudioWorkspace } from "@/components/StudioWorkspace";
import { EDTopic } from "@/types/geometry";

export function StudioClient() {
  const sp = useSearchParams();
  const topicParam = sp.get("topic");
  const topic = (topicParam as EDTopic) || "points";
  const rawParams = sp.get("params");
  const q = sp.get("q") || "";
  const memoryId = sp.get("memoryId") || undefined;
  const rawView = sp.get("view");
  const initialViewMode: "2d" | "3d" | "split" =
    rawView === "3d" ? "3d" : rawView === "split" ? "split" : "2d";

  const hasExplicitParams = Boolean(topicParam || rawParams || q);

  let parsedParams: Record<string, unknown> | undefined = undefined;
  if (rawParams) {
    try {
      parsedParams = JSON.parse(rawParams);
    } catch {
      parsedParams = undefined;
    }
  }

  const instanceKey = `${memoryId || ""}:${topic}:${rawParams || ""}:${q}:${initialViewMode}`;

  return (
    <StudioWorkspace
      key={instanceKey}
      initialTopic={topic}
      initialParams={parsedParams}
      initialQuestion={q}
      initialViewMode={initialViewMode}
      memoryId={memoryId}
      hasExplicitParams={hasExplicitParams}
    />
  );
}
