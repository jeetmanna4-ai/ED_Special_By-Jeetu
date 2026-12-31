"use client";

import React, { useEffect, useMemo } from "react";
import * as THREE from "three";

interface BoundaryProps {
  fallback?: React.ReactNode;
  children: React.ReactNode;
}

interface BoundaryState {
  hasError: boolean;
}

/**
 * Prevents WebGL/Three.js GPU context errors on constrained mobile or headless browsers
 * from crashing or unmounting the surrounding Drafting Studio workspace.
 */
export class CanvasErrorBoundary extends React.Component<
  BoundaryProps,
  BoundaryState
> {
  constructor(props: BoundaryProps) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(): BoundaryState {
    return { hasError: true };
  }

  render() {
    if (this.state.hasError) {
      return (
        this.props.fallback ?? (
          <div className="w-full h-full flex items-center justify-center bg-white text-xs font-mono text-[#64748B] p-4 text-center">
            3D WebGL preview unavailable on this device. 2D CAD drafting remains active.
          </div>
        )
      );
    }
    return this.props.children;
  }
}

/**
 * Zero-network, zero-Suspense transparent 3D sprite label rendered via local CanvasTexture.
 * Eliminates troika-three-text CDN font fetches that previously triggered React Suspense
 * fallbacks and caused the studio loading screen loop.
 */
export function SpriteLabel3D({
  position,
  text,
  color = "#0F172A",
  fontSize = 2.9,
}: {
  position: [number, number, number];
  text: string;
  color?: string;
  fontSize?: number;
}) {
  const { texture, aspect } = useMemo(() => {
    if (typeof document === "undefined") {
      return { texture: null as THREE.CanvasTexture | null, aspect: 1 };
    }
    const fontPx = 44;
    const fontSpec = `700 ${fontPx}px ui-monospace, 'Cascadia Code', Consolas, monospace`;
    const measureCanvas = document.createElement("canvas");
    const mCtx = measureCanvas.getContext("2d");
    let textW = Math.max(48, text.length * 28);
    if (mCtx) {
      mCtx.font = fontSpec;
      textW = Math.max(36, Math.ceil(mCtx.measureText(text).width));
    }
    const padX = 16;
    const padY = 14;
    const canvasW = Math.min(1024, Math.max(64, textW + padX * 2));
    const canvasH = Math.max(64, fontPx + padY * 2);

    const canvas = document.createElement("canvas");
    canvas.width = canvasW;
    canvas.height = canvasH;
    const ctx = canvas.getContext("2d");
    if (ctx) {
      ctx.clearRect(0, 0, canvasW, canvasH);
      ctx.font = fontSpec;
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(text, canvasW / 2, canvasH / 2);
    }

    const tex = new THREE.CanvasTexture(canvas);
    tex.minFilter = THREE.LinearFilter;
    tex.magFilter = THREE.LinearFilter;
    tex.needsUpdate = true;
    return { texture: tex, aspect: canvasW / canvasH };
  }, [text, color]);

  useEffect(() => {
    return () => {
      texture?.dispose();
    };
  }, [texture]);

  if (!texture) return null;
  const spriteH = fontSize * 1.48;
  const spriteW = spriteH * aspect;

  return (
    <sprite position={position} scale={[spriteW, spriteH, 1]} renderOrder={10}>
      <spriteMaterial
        map={texture}
        transparent
        depthTest={false}
        depthWrite={false}
      />
    </sprite>
  );
}
