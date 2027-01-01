"use client";

import React, { useMemo, useRef, useState, useCallback, useEffect } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls, Line } from "@react-three/drei";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { RotateCcw } from "lucide-react";
import { CanvasErrorBoundary, SpriteLabel3D } from "./Canvas3DSafe";

const DEFAULT_CAM_POS = new THREE.Vector3(4.9, 3.5, 5.8);
const DEFAULT_TARGET = new THREE.Vector3(0, 0, 0);

/**
 * Build both the filled 3D hexagonal prism BufferGeometry and its exact boundary
 * edge segment endpoints from the SAME 12 vertex coordinates, guaranteeing
 * exact 1:1 alignment across all rotations and viewing angles.
 */
function createHexPrismGeometry(radius: number, height: number) {
  const hy = height / 2;
  const bot: [number, number, number][] = [];
  const top: [number, number, number][] = [];

  for (let i = 0; i < 6; i++) {
    const a = (i * Math.PI) / 3;
    const x = radius * Math.cos(a);
    const z = radius * Math.sin(a);
    bot.push([x, -hy, z]);
    top.push([x, hy, z]);
  }

  const positions: number[] = [];
  const pushTri = (
    a: [number, number, number],
    b: [number, number, number],
    c: [number, number, number]
  ) => {
    positions.push(a[0], a[1], a[2], b[0], b[1], b[2], c[0], c[1], c[2]);
  };

  for (let i = 1; i < 5; i++) {
    pushTri(bot[0], bot[i], bot[i + 1]);
    pushTri(top[0], top[i + 1], top[i]);
  }

  for (let i = 0; i < 6; i++) {
    const nxt = (i + 1) % 6;
    pushTri(bot[i], top[i], top[nxt]);
    pushTri(bot[i], top[nxt], bot[nxt]);
  }

  const fillGeometry = new THREE.BufferGeometry();
  fillGeometry.setAttribute(
    "position",
    new THREE.Float32BufferAttribute(positions, 3)
  );
  fillGeometry.computeVertexNormals();

  const edgeSegments: [number, number, number][] = [];
  for (let i = 0; i < 6; i++) {
    const nxt = (i + 1) % 6;
    edgeSegments.push(bot[i], bot[nxt]);
    edgeSegments.push(top[i], top[nxt]);
    edgeSegments.push(bot[i], top[i]);
  }

  return { fillGeometry, edgeSegments };
}

interface HeroSceneProps {
  pointerNorm: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  isDraggingRef: React.MutableRefObject<boolean>;
  resetSignal: number;
  onHoverChange: (label: string | null) => void;
}

function HeroScene({
  pointerNorm,
  isDraggingRef,
  resetSignal,
  onHoverChange,
}: HeroSceneProps) {
  const rigRef = useRef<THREE.Group>(null);
  const controlsRef = useRef<OrbitControlsImpl | null>(null);
  const [hoveredPart, setHoveredPart] = useState<string | null>(null);
  const isResettingRef = useRef(false);
  const lastResetSignalRef = useRef(resetSignal);

  useEffect(() => {
    if (lastResetSignalRef.current !== resetSignal) {
      lastResetSignalRef.current = resetSignal;
      isResettingRef.current = true;
    }
  }, [resetSignal]);

  const { fillGeometry, edgeSegments } = useMemo(
    () => createHexPrismGeometry(0.84, 2.05),
    []
  );

  useEffect(() => {
    return () => {
      fillGeometry.dispose();
    };
  }, [fillGeometry]);

  const vpBorderSegments = useMemo<[number, number, number][]>(
    () => [
      [-2.5, -2.0, 0],
      [2.5, -2.0, 0],
      [2.5, -2.0, 0],
      [2.5, 2.0, 0],
      [2.5, 2.0, 0],
      [-2.5, 2.0, 0],
      [-2.5, 2.0, 0],
      [-2.5, -2.0, 0],
    ],
    []
  );

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const cam = state.camera;

    if (isResettingRef.current && controlsRef.current) {
      cam.position.x = THREE.MathUtils.damp(cam.position.x, DEFAULT_CAM_POS.x, 7, dt);
      cam.position.y = THREE.MathUtils.damp(cam.position.y, DEFAULT_CAM_POS.y, 7, dt);
      cam.position.z = THREE.MathUtils.damp(cam.position.z, DEFAULT_CAM_POS.z, 7, dt);

      controlsRef.current.target.x = THREE.MathUtils.damp(controlsRef.current.target.x, DEFAULT_TARGET.x, 7, dt);
      controlsRef.current.target.y = THREE.MathUtils.damp(controlsRef.current.target.y, DEFAULT_TARGET.y, 7, dt);
      controlsRef.current.target.z = THREE.MathUtils.damp(controlsRef.current.target.z, DEFAULT_TARGET.z, 7, dt);
      controlsRef.current.update();

      if (
        cam.position.distanceTo(DEFAULT_CAM_POS) < 0.02 &&
        controlsRef.current.target.distanceTo(DEFAULT_TARGET) < 0.02
      ) {
        cam.position.copy(DEFAULT_CAM_POS);
        controlsRef.current.target.copy(DEFAULT_TARGET);
        controlsRef.current.update();
        isResettingRef.current = false;
      }
    }

    if (rigRef.current) {
      const targetRotY =
        !isDraggingRef.current && pointerNorm.current.active
          ? pointerNorm.current.x * 0.28
          : 0;
      const targetRotX =
        !isDraggingRef.current && pointerNorm.current.active
          ? -pointerNorm.current.y * 0.16
          : 0;
      rigRef.current.rotation.y = THREE.MathUtils.damp(
        rigRef.current.rotation.y,
        targetRotY,
        6.5,
        dt
      );
      rigRef.current.rotation.x = THREE.MathUtils.damp(
        rigRef.current.rotation.x,
        targetRotX,
        6.5,
        dt
      );
    }
  });

  const handleHover = (part: string | null, label: string | null) => {
    setHoveredPart(part);
    onHoverChange(label);
  };

  const prismHovered = hoveredPart === "prism";
  const hpHovered = hoveredPart === "hp";
  const vpHovered = hoveredPart === "vp";

  return (
    <>
      <OrbitControls
        ref={controlsRef}
        makeDefault
        target={[0, 0, 0]}
        enableDamping
        dampingFactor={0.07}
        rotateSpeed={0.75}
        panSpeed={0.85}
        zoomSpeed={0.85}
        minDistance={3.6}
        maxDistance={13}
        screenSpacePanning
        touches={{
          ONE: THREE.TOUCH.ROTATE,
          TWO: THREE.TOUCH.DOLLY_PAN,
        }}
        onStart={() => {
          isDraggingRef.current = true;
          isResettingRef.current = false;
        }}
        onEnd={() => {
          isDraggingRef.current = false;
        }}
      />

      {/* Centered Assembly */}
      <group ref={rigRef} position={[0, -0.05, 0]}>
        {/* Horizontal Plane (HP) */}
        <group position={[0, -1.2, 0]}>
          <mesh
            rotation={[-Math.PI / 2, 0, 0]}
            renderOrder={-2}
            onPointerOver={(e) => {
              e.stopPropagation();
              handleHover("hp", "Horizontal Plane (HP)");
            }}
            onPointerOut={() => handleHover(null, null)}
          >
            <planeGeometry args={[5.0, 5.0]} />
            <meshStandardMaterial
              color="#10B981"
              transparent
              opacity={hpHovered ? 0.2 : 0.11}
              side={THREE.DoubleSide}
              depthWrite={false}
              roughness={0.85}
            />
          </mesh>
          <gridHelper
            args={[5.0, 12, "#34D399", "#E2E8F0"]}
            position={[0, 0.005, 0]}
          />
        </group>

        {/* Vertical Plane (VP) */}
        <group position={[0, 0.8, -1.7]}>
          <mesh
            renderOrder={-2}
            onPointerOver={(e) => {
              e.stopPropagation();
              handleHover("vp", "Vertical Plane (VP)");
            }}
            onPointerOut={() => handleHover(null, null)}
          >
            <planeGeometry args={[5.0, 4.0]} />
            <meshStandardMaterial
              color="#F43F5E"
              transparent
              opacity={vpHovered ? 0.16 : 0.08}
              side={THREE.DoubleSide}
              depthWrite={false}
              roughness={0.85}
            />
          </mesh>
          <Line
            segments
            points={vpBorderSegments}
            color="#FDA4AF"
            lineWidth={1.1}
          />
        </group>

        {/* XY Reference Line */}
        <Line
          points={[
            [-2.55, -1.19, -1.7],
            [2.55, -1.19, -1.7],
          ]}
          color="#0F172A"
          lineWidth={2.0}
        />

        {/* Centered Hexagonal Prism: Filled mesh & outline share identical vertices */}
        <group position={[0, 0.35, 0.18]} rotation={[0.45, 0.32, 0.25]}>
          <mesh
            geometry={fillGeometry}
            renderOrder={1}
            onPointerOver={(e) => {
              e.stopPropagation();
              handleHover("prism", "Hexagonal Prism · Axis 45°");
            }}
            onPointerOut={() => handleHover(null, null)}
          >
            <meshStandardMaterial
              color={prismHovered ? "#2563EB" : "#38BDF8"}
              transparent
              opacity={prismHovered ? 0.78 : 0.65}
              roughness={0.32}
              metalness={0.12}
              depthWrite={false}
              side={THREE.DoubleSide}
              polygonOffset
              polygonOffsetFactor={1}
              polygonOffsetUnits={1}
            />
          </mesh>

          <Line
            segments
            points={edgeSegments}
            color="#0F172A"
            lineWidth={prismHovered ? 2.2 : 1.65}
          />

          <Line
            points={[
              [0, -1.25, 0],
              [0, 1.25, 0],
            ]}
            color="#D97706"
            lineWidth={1.1}
            dashed
            dashSize={0.16}
            gapSize={0.09}
          />
        </group>

        {/* Orthogonal Projectors */}
        <Line
          points={[
            [0, 0.35, 0.18],
            [0, -1.19, 0.18],
          ]}
          color="#059669"
          lineWidth={1.2}
          dashed
          dashSize={0.14}
          gapSize={0.09}
        />
        <Line
          points={[
            [0, 0.35, 0.18],
            [0, 0.35, -1.7],
          ]}
          color="#DB2777"
          lineWidth={1.2}
          dashed
          dashSize={0.14}
          gapSize={0.09}
        />

        {/* Reference Labels (Zero-Suspense Transparent Sprites) */}
        <SpriteLabel3D position={[2.1, -1.0, 2.1]} text="HP" color="#047857" fontSize={0.22} />
        <SpriteLabel3D position={[2.1, 2.45, -1.62]} text="VP" color="#BE185D" fontSize={0.22} />
        <SpriteLabel3D position={[-2.35, -1.0, -1.62]} text="X" color="#0F172A" fontSize={0.2} />
        <SpriteLabel3D position={[2.35, -1.0, -1.62]} text="Y" color="#0F172A" fontSize={0.2} />
        <SpriteLabel3D position={[0, 1.85, 0.18]} text="Axis θ = 45°" color="#1D4ED8" fontSize={0.21} />
      </group>
    </>
  );
}

export function Hero3DCanvas() {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const pointerNorm = useRef({ x: 0, y: 0, active: false });
  const isDraggingRef = useRef(false);
  const [resetSignal, setResetSignal] = useState(0);
  const [hoverLabel, setHoverLabel] = useState<string | null>(null);

  // Restrict wheel zoom strictly to the 3D workspace (prevent page scroll)
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const onNativeWheel = (e: WheelEvent) => {
      e.preventDefault();
      e.stopPropagation();
    };
    el.addEventListener("wheel", onNativeWheel, { passive: false });
    return () => {
      el.removeEventListener("wheel", onNativeWheel);
    };
  }, []);

  const handlePointerMove = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const ny = ((e.clientY - rect.top) / rect.height) * 2 - 1;
    pointerNorm.current = {
      x: Math.max(-1, Math.min(1, nx)),
      y: Math.max(-1, Math.min(1, ny)),
      active: true,
    };
  }, []);

  const handlePointerLeave = useCallback(() => {
    pointerNorm.current.active = false;
    setHoverLabel(null);
  }, []);

  const handleReset = useCallback(() => {
    setResetSignal((s) => s + 1);
  }, []);

  return (
    <div
      ref={containerRef}
      className={`relative w-full h-[290px] sm:h-[430px] overflow-hidden bg-white touch-none select-none ${
        hoverLabel ? "cursor-pointer" : "cursor-grab active:cursor-grabbing"
      }`}
      onPointerMove={handlePointerMove}
      onPointerLeave={handlePointerLeave}
      onDoubleClick={handleReset}
    >
      <CanvasErrorBoundary>
        <React.Suspense fallback={null}>
          <Canvas
            shadows
            dpr={[1, 1.5]}
            camera={{ position: [4.9, 3.5, 5.8], fov: 40, near: 0.1, far: 100 }}
            gl={{ antialias: true, powerPreference: "default" }}
          >
            <color attach="background" args={["#ffffff"]} />
            <ambientLight intensity={0.78} />
            <hemisphereLight args={["#ffffff", "#e2e8f0", 0.6]} />
            <directionalLight
              position={[6, 9, 6]}
              intensity={1.1}
              castShadow
              shadow-mapSize={[1024, 1024]}
              shadow-bias={-0.0005}
            />
            <directionalLight position={[-5, 3, -4]} intensity={0.38} />
            <directionalLight position={[0, -6, 1]} intensity={0.5} />

            <HeroScene
              pointerNorm={pointerNorm}
              isDraggingRef={isDraggingRef}
              resetSignal={resetSignal}
              onHoverChange={setHoverLabel}
            />
          </Canvas>
        </React.Suspense>
      </CanvasErrorBoundary>

      {/* Top HUD Controls */}
      <div className="absolute top-2.5 sm:top-3 left-2.5 sm:left-3 right-2.5 sm:right-3 flex items-center justify-between gap-2 pointer-events-none">
        {hoverLabel ? (
          <div className="px-2.5 py-1 rounded-md bg-[#EFF6FF] border border-[#93C5FD] text-[10px] font-mono text-[#1D4ED8] shadow-2xs truncate max-w-[calc(100%-3rem)]">
            {hoverLabel}
          </div>
        ) : (
          <div className="px-2.5 py-1 rounded-md bg-white/90 border border-[#E2E8F0] text-[10px] font-mono text-[#475569] shadow-2xs truncate max-w-[calc(100%-3rem)]">
            Interactive 3D Preview
          </div>
        )}
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            handleReset();
          }}
          className="pointer-events-auto shrink-0 p-2 sm:p-1.5 rounded-md bg-white/95 hover:bg-[#EFF6FF] border border-[#E2E8F0] hover:border-[#93C5FD] text-[#0F172A] hover:text-[#2563EB] transition-colors shadow-2xs"
          title="Reset Camera View (Or Double-Click)"
          aria-label="Reset Camera View"
        >
          <RotateCcw className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* Bottom Controls Hint */}
      <div className="absolute bottom-2.5 sm:bottom-3 left-2.5 sm:left-3 right-2.5 sm:right-3 flex justify-center pointer-events-none">
        <div className="px-2.5 sm:px-3 py-1 rounded-full bg-white/95 border border-[#E2E8F0] text-[9px] sm:text-[10px] font-mono text-[#475569] shadow-2xs truncate max-w-full">
          <span className="sm:hidden">Drag To Orbit · Pinch To Zoom · Double-Tap Reset</span>
          <span className="hidden sm:inline">Move Cursor To Tilt · Left-Drag Orbit · Right-Drag Pan · Scroll Zoom · Double-Click Reset</span>
        </div>
      </div>
    </div>
  );
}
