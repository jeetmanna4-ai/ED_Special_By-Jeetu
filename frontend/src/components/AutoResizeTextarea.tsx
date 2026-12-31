"use client";

import React, { useLayoutEffect, useEffect, useRef, useCallback } from "react";

interface AutoResizeTextareaProps
  extends React.TextareaHTMLAttributes<HTMLTextAreaElement> {
  minHeightPx?: number;
}

/**
 * Automatically expands height to fit its full content without internal scrolling.
 */
export function AutoResizeTextarea({
  minHeightPx = 76,
  value,
  className = "",
  ...rest
}: AutoResizeTextareaProps) {
  const ref = useRef<HTMLTextAreaElement | null>(null);

  const syncHeight = useCallback(() => {
    const el = ref.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.max(minHeightPx, el.scrollHeight)}px`;
  }, [minHeightPx]);

  useLayoutEffect(() => {
    syncHeight();
  }, [value, syncHeight]);

  useEffect(() => {
    window.addEventListener("resize", syncHeight);
    return () => window.removeEventListener("resize", syncHeight);
  }, [syncHeight]);

  return (
    <textarea
      ref={ref}
      value={value}
      rows={1}
      className={`overflow-hidden resize-none ${className}`}
      {...rest}
    />
  );
}
