"use client";

import React, { useState, useRef, useEffect, useCallback } from "react";
import {
  Camera,
  RotateCcw,
  RotateCw,
  ZoomIn,
  ZoomOut,
  Check,
  X,
  RefreshCw,
  SwitchCamera,
  Upload,
} from "lucide-react";

export interface CameraCropResult {
  file: File;
  previewUrl: string;
}

interface CameraCaptureCropModalProps {
  open: boolean;
  onClose: () => void;
  onConfirmCrop: (result: CameraCropResult) => void;
}

interface NormalizedCrop {
  x: number;
  y: number;
  w: number;
  h: number;
}

type DragHandle =
  | "move"
  | "nw"
  | "n"
  | "ne"
  | "e"
  | "se"
  | "s"
  | "sw"
  | "w";

const MIN_CROP_SIZE = 0.08;

function clamp(v: number, lo: number, hi: number): number {
  return Math.max(lo, Math.min(hi, v));
}

export function CameraCaptureCropModal({
  open,
  onClose,
  onConfirmCrop,
}: CameraCaptureCropModalProps) {
  const [phase, setPhase] = useState<"camera" | "crop">("camera");
  const [facingMode, setFacingMode] = useState<"environment" | "user">("environment");
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [cameraReady, setCameraReady] = useState(false);

  const [rawImageUrl, setRawImageUrl] = useState<string | null>(null);
  const [rot90Deg, setRot90Deg] = useState<number>(0);
  const [fineRotDeg, setFineRotDeg] = useState<number>(0);
  const [zoom, setZoom] = useState<number>(1);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [crop, setCrop] = useState<NormalizedCrop>({
    x: 0.08,
    y: 0.14,
    w: 0.84,
    h: 0.72,
  });
  const [rotatedImage, setRotatedImage] = useState<{
    dataUrl: string;
    w: number;
    h: number;
  } | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const rotatedCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const previewCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const stageRef = useRef<HTMLDivElement | null>(null);
  const imageBoxRef = useRef<HTMLDivElement | null>(null);
  const fileFallbackRef = useRef<HTMLInputElement | null>(null);

  const dragRef = useRef<{
    handle: DragHandle;
    startX: number;
    startY: number;
    origCrop: NormalizedCrop;
    boxW: number;
    boxH: number;
  } | null>(null);

  const releaseMediaStream = useCallback(() => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => {
        try {
          t.stop();
        } catch {
          // Ignore track stop errors
        }
      });
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
  }, []);

  const stopCameraStream = useCallback(() => {
    releaseMediaStream();
    setCameraReady(false);
  }, [releaseMediaStream]);

  useEffect(() => {
    if (!open || phase !== "camera") {
      releaseMediaStream();
      return;
    }
    let cancelled = false;
    const initCamera = async () => {
      releaseMediaStream();
      setCameraError(null);
      setCameraReady(false);
      if (
        typeof navigator === "undefined" ||
        !navigator.mediaDevices ||
        !navigator.mediaDevices.getUserMedia
      ) {
        if (!cancelled) {
          setCameraError(
            "Live browser camera stream is unavailable here. Use 'Choose Photo & Crop' below to select or take a picture with your device camera."
          );
        }
        return;
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: {
            facingMode: { ideal: facingMode },
            width: { ideal: 1920 },
            height: { ideal: 1080 },
          },
          audio: false,
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        streamRef.current = stream;
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
        if (!cancelled) {
          setCameraReady(true);
        }
      } catch (err: unknown) {
        if (cancelled) return;
        const msg =
          err instanceof Error
            ? err.message
            : "Camera permission was denied or no camera device was found.";
        setCameraError(
          `Could not open camera (${msg}). Allow camera permission or pick a photo directly below.`
        );
      }
    };
    void initCamera();
    return () => {
      cancelled = true;
      releaseMediaStream();
    };
  }, [open, phase, facingMode, releaseMediaStream]);

  // Bake rotated photo onto offscreen canvas whenever rawImageUrl or rotation changes
  useEffect(() => {
    if (!rawImageUrl || phase !== "crop") return;
    let cancelled = false;
    const img = new Image();
    img.onload = () => {
      if (cancelled) return;
      const totalRad = ((rot90Deg + fineRotDeg) * Math.PI) / 180;
      const cosA = Math.abs(Math.cos(totalRad));
      const sinA = Math.abs(Math.sin(totalRad));
      const outW = Math.max(1, Math.round(img.naturalWidth * cosA + img.naturalHeight * sinA));
      const outH = Math.max(1, Math.round(img.naturalWidth * sinA + img.naturalHeight * cosA));

      const off = rotatedCanvasRef.current || document.createElement("canvas");
      off.width = outW;
      off.height = outH;
      const ctx = off.getContext("2d");
      if (ctx) {
        ctx.fillStyle = "#FFFFFF";
        ctx.fillRect(0, 0, outW, outH);
        ctx.save();
        ctx.translate(outW / 2, outH / 2);
        ctx.rotate(totalRad);
        ctx.drawImage(img, -img.naturalWidth / 2, -img.naturalHeight / 2);
        ctx.restore();
      }
      rotatedCanvasRef.current = off;
      setRotatedImage({
        dataUrl: off.toDataURL("image/png"),
        w: outW,
        h: outH,
      });
    };
    img.src = rawImageUrl;
    return () => {
      cancelled = true;
    };
  }, [rawImageUrl, rot90Deg, fineRotDeg, phase]);

  // Update live canvas preview of the selected crop region without extra React state churn
  useEffect(() => {
    if (phase !== "crop" || !rotatedCanvasRef.current || !rotatedImage || !previewCanvasRef.current) {
      return;
    }
    const src = rotatedCanvasRef.current;
    const sx = Math.round(crop.x * src.width);
    const sy = Math.round(crop.y * src.height);
    const sw = Math.max(8, Math.round(crop.w * src.width));
    const sh = Math.max(8, Math.round(crop.h * src.height));

    const prevCanvas = previewCanvasRef.current;
    const maxPreviewW = 220;
    const maxPreviewH = 180;
    const scale = Math.min(1, maxPreviewW / sw, maxPreviewH / sh);
    prevCanvas.width = Math.max(16, Math.round(sw * scale));
    prevCanvas.height = Math.max(16, Math.round(sh * scale));
    const ctx = prevCanvas.getContext("2d");
    if (ctx) {
      ctx.fillStyle = "#FFFFFF";
      ctx.fillRect(0, 0, prevCanvas.width, prevCanvas.height);
      ctx.drawImage(src, sx, sy, sw, sh, 0, 0, prevCanvas.width, prevCanvas.height);
    }
  }, [crop, rotatedImage, phase]);

  const handleCapturePhoto = () => {
    const vid = videoRef.current;
    if (!vid || !vid.videoWidth || !vid.videoHeight) return;
    const snap = document.createElement("canvas");
    snap.width = vid.videoWidth;
    snap.height = vid.videoHeight;
    const ctx = snap.getContext("2d");
    if (!ctx) return;
    ctx.drawImage(vid, 0, 0, snap.width, snap.height);
    const url = snap.toDataURL("image/png");
    setRawImageUrl(url);
    setRot90Deg(0);
    setFineRotDeg(0);
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setCrop({ x: 0.08, y: 0.14, w: 0.84, h: 0.72 });
    setPhase("crop");
  };

  const handlePickedPhoto = (picked: File | null) => {
    if (!picked) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        setRawImageUrl(reader.result);
        setRot90Deg(0);
        setFineRotDeg(0);
        setZoom(1);
        setPan({ x: 0, y: 0 });
        setCrop({ x: 0.08, y: 0.14, w: 0.84, h: 0.72 });
        setPhase("crop");
      }
    };
    reader.readAsDataURL(picked);
  };

  const handleRetake = () => {
    setRawImageUrl(null);
    setRotatedImage(null);
    setRot90Deg(0);
    setFineRotDeg(0);
    setZoom(1);
    setPan({ x: 0, y: 0 });
    setPhase("camera");
  };

  const handleConfirmCrop = async () => {
    const src = rotatedCanvasRef.current;
    if (!src) return;
    const sx = Math.max(0, Math.round(crop.x * src.width));
    const sy = Math.max(0, Math.round(crop.y * src.height));
    const sw = Math.max(16, Math.min(src.width - sx, Math.round(crop.w * src.width)));
    const sh = Math.max(16, Math.min(src.height - sy, Math.round(crop.h * src.height)));

    const outCanvas = document.createElement("canvas");
    outCanvas.width = sw;
    outCanvas.height = sh;
    const ctx = outCanvas.getContext("2d");
    if (!ctx) return;
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, sw, sh);
    ctx.drawImage(src, sx, sy, sw, sh, 0, 0, sw, sh);

    const blob = await new Promise<Blob | null>((resolve) =>
      outCanvas.toBlob((b) => resolve(b), "image/png", 0.96)
    );
    if (!blob) return;
    const croppedFile = new File([blob], `camera_question_${Date.now()}.png`, {
      type: "image/png",
    });
    const previewUrl = outCanvas.toDataURL("image/png");
    stopCameraStream();
    onConfirmCrop({ file: croppedFile, previewUrl });
  };

  const startHandleDrag = (handle: DragHandle, e: React.PointerEvent) => {
    e.stopPropagation();
    e.preventDefault();
    const boxEl = imageBoxRef.current;
    if (!boxEl) return;
    const rect = boxEl.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    dragRef.current = {
      handle,
      startX: e.clientX,
      startY: e.clientY,
      origCrop: { ...crop },
      boxW: rect.width,
      boxH: rect.height,
    };
  };

  const handlePointerMoveDrag = (e: React.PointerEvent) => {
    const st = dragRef.current;
    if (!st) return;
    const dx = (e.clientX - st.startX) / st.boxW;
    const dy = (e.clientY - st.startY) / st.boxH;
    const o = st.origCrop;

    if (st.handle === "move") {
      setCrop({
        x: clamp(o.x + dx, 0, 1 - o.w),
        y: clamp(o.y + dy, 0, 1 - o.h),
        w: o.w,
        h: o.h,
      });
      return;
    }

    let left = o.x;
    let top = o.y;
    let right = o.x + o.w;
    let bottom = o.y + o.h;

    if (st.handle.includes("w")) {
      left = clamp(o.x + dx, 0, right - MIN_CROP_SIZE);
    }
    if (st.handle.includes("e")) {
      right = clamp(o.x + o.w + dx, left + MIN_CROP_SIZE, 1);
    }
    if (st.handle.includes("n")) {
      top = clamp(o.y + dy, 0, bottom - MIN_CROP_SIZE);
    }
    if (st.handle.includes("s")) {
      bottom = clamp(o.y + o.h + dy, top + MIN_CROP_SIZE, 1);
    }

    setCrop({
      x: left,
      y: top,
      w: Math.max(MIN_CROP_SIZE, right - left),
      h: Math.max(MIN_CROP_SIZE, bottom - top),
    });
  };

  const stopHandleDrag = () => {
    dragRef.current = null;
  };

  if (!open) return null;

  const bakedDataUrl = phase === "crop" && rotatedImage ? rotatedImage.dataUrl : rawImageUrl;
  const rotatedDims = rotatedImage ? { w: rotatedImage.w, h: rotatedImage.h } : null;

  return (
    <div
      className="fixed inset-0 z-50 bg-[#0F172A]/75 backdrop-blur-xs flex items-center justify-center p-2 sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-label="Camera Capture & Question Cropper"
    >
      <div className="w-full max-w-4xl max-h-[94dvh] flex flex-col rounded-xl bg-white border border-[#CBD5E1] shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="px-4 py-3 border-b border-[#E2E8F0] bg-[#F8FAFC] flex items-center justify-between gap-3 shrink-0">
          <div className="flex items-center gap-2 min-w-0">
            <Camera className="w-4 h-4 text-[#059669] shrink-0" />
            <div className="min-w-0">
              <h2 className="text-sm font-bold text-[#0F172A] truncate">
                {phase === "camera"
                  ? "Capture High-Resolution Question Photo"
                  : "Crop & Align Question Area"}
              </h2>
              <p className="text-[11px] text-[#64748B] truncate">
                {phase === "camera"
                  ? "Frame the engineering drawing problem clearly, then capture."
                  : "Drag borders/corners to resize, move box, rotate, or zoom to isolate one exact question."}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => {
              stopCameraStream();
              onClose();
            }}
            className="p-1.5 rounded-md border border-[#E2E8F0] bg-white hover:bg-[#F1F5F9] text-[#475569] hover:text-[#0F172A]"
            aria-label="Close Camera Modal"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Body */}
        {phase === "camera" ? (
          <div className="flex-1 overflow-y-auto p-3 sm:p-5 flex flex-col items-center gap-4 bg-[#0F172A]">
            <div className="relative w-full max-w-2xl aspect-[4/3] sm:aspect-video rounded-lg overflow-hidden bg-black border border-[#334155] flex items-center justify-center">
              <video
                ref={videoRef}
                autoPlay
                playsInline
                muted
                className="w-full h-full object-contain"
              />
              {!cameraReady && !cameraError && (
                <div className="absolute inset-0 flex items-center justify-center text-xs font-mono text-white/80 bg-black/60">
                  Initializing Camera Stream...
                </div>
              )}
              {cameraError && (
                <div className="absolute inset-0 flex flex-col items-center justify-center p-5 text-center gap-3 bg-[#0F172A]/95 text-white">
                  <p className="text-xs sm:text-sm text-[#FCA5A5] max-w-md leading-relaxed">
                    {cameraError}
                  </p>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-center gap-2.5 w-full">
              <button
                type="button"
                onClick={() =>
                  setFacingMode((m) => (m === "environment" ? "user" : "environment"))
                }
                className="px-3.5 py-2.5 rounded-md bg-white/10 hover:bg-white/20 text-white border border-white/20 text-xs font-medium inline-flex items-center gap-1.5"
              >
                <SwitchCamera className="w-4 h-4" />
                <span>Switch Camera</span>
              </button>

              <button
                type="button"
                disabled={!cameraReady}
                onClick={handleCapturePhoto}
                className="px-6 py-2.5 rounded-md bg-[#059669] hover:bg-[#047857] disabled:opacity-45 text-white text-xs sm:text-sm font-semibold inline-flex items-center gap-2 shadow-sm"
              >
                <Camera className="w-4 h-4" />
                <span>Capture Photograph</span>
              </button>

              <button
                type="button"
                onClick={() => fileFallbackRef.current?.click()}
                className="px-3.5 py-2.5 rounded-md bg-white/10 hover:bg-white/20 text-white border border-white/20 text-xs font-medium inline-flex items-center gap-1.5"
              >
                <Upload className="w-4 h-4" />
                <span>Choose Photo &amp; Crop</span>
              </button>
              <input
                ref={fileFallbackRef}
                type="file"
                accept="image/*"
                capture="environment"
                className="hidden"
                onChange={(e) => {
                  const f = e.target.files?.[0] || null;
                  handlePickedPhoto(f);
                  e.target.value = "";
                }}
              />
            </div>
          </div>
        ) : (
          <div className="flex-1 overflow-y-auto p-3 sm:p-4 grid lg:grid-cols-[1fr_240px] gap-4 bg-white">
            {/* Interactive Crop Canvas Area */}
            <div className="flex flex-col gap-2.5 min-w-0">
              {/* Rotation & Zoom Toolbar */}
              <div className="flex flex-wrap items-center justify-between gap-2 p-2 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0] text-xs">
                <div className="flex items-center gap-1.5 flex-wrap">
                  <button
                    type="button"
                    onClick={() => setRot90Deg((r) => (r - 90) % 360)}
                    className="px-2.5 py-1.5 rounded bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] text-[#0F172A] inline-flex items-center gap-1"
                    title="Rotate 90° Counter-Clockwise"
                  >
                    <RotateCcw className="w-3.5 h-3.5" />
                    <span>-90°</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setRot90Deg((r) => (r + 90) % 360)}
                    className="px-2.5 py-1.5 rounded bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] text-[#0F172A] inline-flex items-center gap-1"
                    title="Rotate 90° Clockwise"
                  >
                    <RotateCw className="w-3.5 h-3.5" />
                    <span>+90°</span>
                  </button>
                  <label className="flex items-center gap-1.5 text-[11px] font-mono text-[#475569] ml-1">
                    <span>Tilt: {fineRotDeg}°</span>
                    <input
                      type="range"
                      min={-45}
                      max={45}
                      step={1}
                      value={fineRotDeg}
                      onChange={(e) => setFineRotDeg(Number(e.target.value))}
                      className="w-20 accent-[#2563EB]"
                    />
                  </label>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setZoom((z) => clamp(Number((z - 0.25).toFixed(2)), 1, 3.5))}
                    className="p-1.5 rounded bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1]"
                    aria-label="Zoom Out"
                  >
                    <ZoomOut className="w-3.5 h-3.5" />
                  </button>
                  <span className="text-[11px] font-mono w-11 text-center text-[#0F172A]">
                    {Math.round(zoom * 100)}%
                  </span>
                  <button
                    type="button"
                    onClick={() => setZoom((z) => clamp(Number((z + 0.25).toFixed(2)), 1, 3.5))}
                    className="p-1.5 rounded bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1]"
                    aria-label="Zoom In"
                  >
                    <ZoomIn className="w-3.5 h-3.5" />
                  </button>
                  {zoom > 1 && (
                    <button
                      type="button"
                      onClick={() => {
                        setZoom(1);
                        setPan({ x: 0, y: 0 });
                      }}
                      className="px-2 py-1 rounded bg-white border border-[#CBD5E1] text-[10px] font-mono text-[#2563EB]"
                    >
                      1:1
                    </button>
                  )}
                </div>
              </div>

              {/* Crop Viewport Stage */}
              <div
                ref={stageRef}
                onWheel={(e) => {
                  e.preventDefault();
                  const delta = e.deltaY < 0 ? 0.15 : -0.15;
                  setZoom((z) => clamp(Number((z + delta).toFixed(2)), 1, 3.5));
                }}
                onPointerMove={handlePointerMoveDrag}
                onPointerUp={stopHandleDrag}
                onPointerCancel={stopHandleDrag}
                className="relative w-full min-h-[280px] sm:min-h-[360px] max-h-[54vh] bg-[#0F172A] rounded-lg border border-[#CBD5E1] overflow-auto flex items-center justify-center p-4 touch-none select-none"
              >
                {bakedDataUrl && rotatedDims && (
                  <div
                    ref={imageBoxRef}
                    style={{
                      aspectRatio: `${rotatedDims.w} / ${rotatedDims.h}`,
                      width: `${Math.round(zoom * 100)}%`,
                      maxWidth: zoom === 1 ? "100%" : undefined,
                      maxHeight: zoom === 1 ? "48vh" : undefined,
                      transform: `translate(${pan.x}px, ${pan.y}px)`,
                    }}
                    className="relative shrink-0 shadow-md"
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img
                      src={bakedDataUrl}
                      alt="Captured Question To Crop"
                      draggable={false}
                      className="w-full h-full object-contain pointer-events-none select-none"
                    />

                    {/* Dimmed Mask Outside Selected Crop Box */}
                    <div
                      className="absolute inset-0 pointer-events-none"
                      style={{
                        background: "rgba(15, 23, 42, 0.52)",
                        clipPath: `polygon(0% 0%, 100% 0%, 100% 100%, 0% 100%, 0% ${crop.y * 100}%, ${crop.x * 100}% ${crop.y * 100}%, ${crop.x * 100}% ${(crop.y + crop.h) * 100}%, ${(crop.x + crop.w) * 100}% ${(crop.y + crop.h) * 100}%, ${(crop.x + crop.w) * 100}% ${crop.y * 100}%, 0% ${crop.y * 100}%)`,
                      }}
                    />

                    {/* Draggable + Resizable Selection Box */}
                    <div
                      data-testid="camera-crop-box"
                      onPointerDown={(e) => startHandleDrag("move", e)}
                      style={{
                        left: `${crop.x * 100}%`,
                        top: `${crop.y * 100}%`,
                        width: `${crop.w * 100}%`,
                        height: `${crop.h * 100}%`,
                      }}
                      className="absolute border-2 border-[#38BDF8] shadow-[0_0_0_1px_rgba(15,23,42,0.5)] cursor-move"
                    >
                      {/* Rule-of-thirds visual guides */}
                      <div className="absolute inset-x-0 top-1/3 border-t border-white/35 pointer-events-none" />
                      <div className="absolute inset-x-0 top-2/3 border-t border-white/35 pointer-events-none" />
                      <div className="absolute inset-y-0 left-1/3 border-l border-white/35 pointer-events-none" />
                      <div className="absolute inset-y-0 left-2/3 border-l border-white/35 pointer-events-none" />

                      {/* 8 Resize Handles */}
                      {(
                        [
                          ["nw", "-top-1.5 -left-1.5 cursor-nwse-resize"],
                          ["n", "-top-1.5 left-1/2 -translate-x-1/2 cursor-ns-resize"],
                          ["ne", "-top-1.5 -right-1.5 cursor-nesw-resize"],
                          ["e", "top-1/2 -right-1.5 -translate-y-1/2 cursor-ew-resize"],
                          ["se", "-bottom-1.5 -right-1.5 cursor-nwse-resize"],
                          ["s", "-bottom-1.5 left-1/2 -translate-x-1/2 cursor-ns-resize"],
                          ["sw", "-bottom-1.5 -left-1.5 cursor-nesw-resize"],
                          ["w", "top-1/2 -left-1.5 -translate-y-1/2 cursor-ew-resize"],
                        ] as [DragHandle, string][]
                      ).map(([hName, posClass]) => (
                        <div
                          key={hName}
                          onPointerDown={(e) => startHandleDrag(hName, e)}
                          className={`absolute w-3.5 h-3.5 rounded-xs bg-white border-2 border-[#2563EB] shadow-sm ${posClass}`}
                        />
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {zoom > 1 && (
                <div className="flex items-center justify-between gap-2 text-[11px] font-mono text-[#475569] px-1">
                  <span>Quick Pan Offset:</span>
                  <div className="flex items-center gap-2">
                    <label className="flex items-center gap-1">
                      X
                      <input
                        type="range"
                        min={-160}
                        max={160}
                        value={pan.x}
                        onChange={(e) => setPan((p) => ({ ...p, x: Number(e.target.value) }))}
                        className="w-20 accent-[#2563EB]"
                      />
                    </label>
                    <label className="flex items-center gap-1">
                      Y
                      <input
                        type="range"
                        min={-160}
                        max={160}
                        value={pan.y}
                        onChange={(e) => setPan((p) => ({ ...p, y: Number(e.target.value) }))}
                        className="w-20 accent-[#2563EB]"
                      />
                    </label>
                  </div>
                </div>
              )}
            </div>

            {/* Live Selected Area Preview + Actions */}
            <div className="flex flex-col justify-between gap-3 p-3 rounded-lg bg-[#F8FAFC] border border-[#E2E8F0]">
              <div className="space-y-2">
                <div className="text-[11px] font-mono uppercase tracking-wider text-[#475569]">
                  Selected Question Preview
                </div>
                <div className="w-full min-h-[140px] max-h-[210px] rounded-md bg-white border border-[#CBD5E1] p-2 flex items-center justify-center overflow-hidden">
                  {rotatedImage ? (
                    <canvas
                      ref={previewCanvasRef}
                      aria-label="Selected Crop Preview"
                      className="max-w-full max-h-[185px] object-contain"
                    />
                  ) : (
                    <span className="text-xs text-[#94A3B8] font-mono">
                      Preparing preview...
                    </span>
                  )}
                </div>
                <div className="text-[10.5px] text-[#64748B] leading-snug">
                  Only the highlighted region above will be sent to OCR &amp; AI for extraction and drawing generation.
                </div>
              </div>

              <div className="space-y-2 pt-2 border-t border-[#E2E8F0]">
                <button
                  type="button"
                  onClick={handleConfirmCrop}
                  className="w-full py-2.5 px-3 rounded-md bg-[#059669] hover:bg-[#047857] text-white text-xs font-semibold flex items-center justify-center gap-1.5 shadow-2xs"
                >
                  <Check className="w-4 h-4" />
                  <span>CONFIRM CROP</span>
                </button>
                <button
                  type="button"
                  onClick={handleRetake}
                  className="w-full py-2 px-3 rounded-md bg-white hover:bg-[#EFF6FF] border border-[#CBD5E1] text-[#0F172A] text-xs font-medium flex items-center justify-center gap-1.5"
                >
                  <RefreshCw className="w-3.5 h-3.5" />
                  <span>RETAKE PHOTOGRAPH</span>
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
