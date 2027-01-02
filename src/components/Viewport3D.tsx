"use client";

import React, {
  useMemo,
  useRef,
  useState,
  useCallback,
  useEffect,
  forwardRef,
  useImperativeHandle,
} from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import {
  OrbitControls,
  Line,
  PerspectiveCamera,
  OrthographicCamera,
} from "@react-three/drei";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { RotateCcw, MousePointer, X } from "lucide-react";
import { CanvasErrorBoundary, SpriteLabel3D } from "./Canvas3DSafe";
import { AnimationController } from "@/lib/constructionTimeline";
import {
  assignPointColours,
  sanitizeDimensionLabel,
  TangentNormalKind,
} from "@/lib/pointColors";
import {
  GeometrySolution,
  Point3D,
  ViewportVisibility,
  GeometryPolygon,
  GeometrySolid,
} from "@/types/geometry";

/**
 * Convert ED coordinates [X, Y(VP), Z(HP)] -> Three.js [X, Z(up), Y(front)]
 */
function edToThree(p: Point3D): [number, number, number] {
  return [p[0], p[2], p[1]];
}

/**
 * Exact earcut triangulation of any convex or concave planar 3D face polygon.
 */
function appendTriangulatedFace(
  pts: THREE.Vector3[],
  positions: number[]
): void {
  const n = pts.length;
  if (n < 3) return;
  if (n === 3) {
    positions.push(
      pts[0].x, pts[0].y, pts[0].z,
      pts[1].x, pts[1].y, pts[1].z,
      pts[2].x, pts[2].y, pts[2].z
    );
    return;
  }

  const normal = new THREE.Vector3(0, 0, 0);
  for (let i = 0; i < n; i++) {
    const a = pts[i];
    const b = pts[(i + 1) % n];
    normal.x += (a.y - b.y) * (a.z + b.z);
    normal.y += (a.z - b.z) * (a.x + b.x);
    normal.z += (a.x - b.x) * (a.y + b.y);
  }
  if (normal.lengthSq() < 1e-10) return;
  normal.normalize();

  const refVec =
    Math.abs(normal.x) < 0.9
      ? new THREE.Vector3(1, 0, 0)
      : new THREE.Vector3(0, 1, 0);
  const uAxis = new THREE.Vector3().crossVectors(refVec, normal).normalize();
  const vAxis = new THREE.Vector3().crossVectors(normal, uAxis).normalize();

  const origin = pts[0];
  const contour: THREE.Vector2[] = pts.map((p) => {
    const d = p.clone().sub(origin);
    return new THREE.Vector2(d.dot(uAxis), d.dot(vAxis));
  });

  const tris = THREE.ShapeUtils.triangulateShape(contour, []);
  const e1 = new THREE.Vector3();
  const e2 = new THREE.Vector3();
  const triNormal = new THREE.Vector3();

  for (const [i0, i1, i2] of tris) {
    const p0 = pts[i0];
    let p1 = pts[i1];
    let p2 = pts[i2];
    e1.subVectors(p1, p0);
    e2.subVectors(p2, p0);
    triNormal.crossVectors(e1, e2);
    if (triNormal.dot(normal) < 0) {
      const tmp = p1;
      p1 = p2;
      p2 = tmp;
    }
    positions.push(
      p0.x, p0.y, p0.z,
      p1.x, p1.y, p1.z,
      p2.x, p2.y, p2.z
    );
  }
}

function resolveColorOnWhite(rawColor?: string, fallback = "#1D4ED8"): string {
  if (!rawColor) return fallback;
  const low = rawColor.toLowerCase();
  const map: Record<string, string> = {
    "#f8fafc": "#0F172A",
    "#e2e8f0": "#0F172A",
    "#cbd5e1": "#1E293B",
    "#94a3b8": "#64748B",
    "#64748b": "#475569",
    "#475569": "#334155",
    "#fbbf24": "#D97706",
    "#fcd34d": "#B45309",
    "#fb923c": "#EA580C",
    "#38bdf8": "#0284C7",
    "#0ea5e9": "#0284C7",
    "#f472b6": "#DB2777",
    "#34d399": "#059669",
    "#10b981": "#059669",
    "#a78bfa": "#7C3AED",
    "#f43f5e": "#E11D48",
  };
  return map[low] || rawColor;
}

function Label3D({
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
  return (
    <SpriteLabel3D
      position={position}
      text={text}
      color={resolveColorOnWhite(color, "#0F172A")}
      fontSize={fontSize}
    />
  );
}

const PolygonMesh = React.memo(function PolygonMesh({
  poly,
  onHover,
}: {
  poly: GeometryPolygon;
  onHover: (info: string | null) => void;
}) {
  const [hovered, setHovered] = useState(false);

  const { geom, hasFaces, outlineSegments } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const positions: number[] = [];
    const segs: [number, number, number][] = [];

    if (poly.vertices.length >= 3) {
      const pts = poly.vertices.map((v) => new THREE.Vector3(...edToThree(v)));
      appendTriangulatedFace(pts, positions);
    }
    if (positions.length > 0) {
      g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      g.computeVertexNormals();
    }

    if (poly.vertices.length >= 2) {
      const mapped = poly.vertices.map((v) => edToThree(v));
      for (let i = 0; i < mapped.length; i++) {
        segs.push(mapped[i], mapped[(i + 1) % mapped.length]);
      }
    }

    return { geom: g, hasFaces: positions.length > 0, outlineSegments: segs };
  }, [poly]);

  useEffect(() => {
    return () => {
      geom.dispose();
    };
  }, [geom]);

  const isCuttingPlane = poly.id === "cutting_plane";
  const isSectionFace = poly.id === "section_face" || poly.hatched;

  const faceColor = isCuttingPlane
    ? "#F43F5E"
    : isSectionFace
    ? "#F59E0B"
    : resolveColorOnWhite(poly.color, "#0EA5E9");

  const faceOpacity = isCuttingPlane
    ? hovered
      ? 0.28
      : 0.16
    : isSectionFace
    ? hovered
      ? 0.78
      : 0.62
    : Math.min(0.75, Math.max(0.45, poly.opacity + (hovered ? 0.22 : 0.16)));

  return (
    <group>
      {hasFaces && !poly.wireframe && (
        <mesh
          geometry={geom}
          renderOrder={1}
          onPointerOver={(e) => {
            e.stopPropagation();
            setHovered(true);
            onHover(
              poly.label ||
                (isSectionFace
                  ? "Section Cut Face"
                  : isCuttingPlane
                  ? "Cutting Plane"
                  : "Plane Surface")
            );
          }}
          onPointerOut={() => {
            setHovered(false);
            onHover(null);
          }}
        >
          <meshStandardMaterial
            color={faceColor}
            transparent
            opacity={faceOpacity}
            side={THREE.DoubleSide}
            roughness={0.55}
            depthWrite={false}
            polygonOffset
            polygonOffsetFactor={1}
            polygonOffsetUnits={1}
          />
        </mesh>
      )}
      {outlineSegments.length >= 2 && (
        <Line
          segments
          points={outlineSegments}
          color={isCuttingPlane ? "#E11D48" : isSectionFace ? "#B45309" : faceColor}
          lineWidth={hovered ? 2.5 : 1.75}
          dashed={isCuttingPlane}
          dashSize={4}
          gapSize={2.5}
        />
      )}
    </group>
  );
});

const SolidMesh = React.memo(function SolidMesh({
  solid,
  showHiddenEdges,
  onHover,
}: {
  solid: GeometrySolid;
  showHiddenEdges: boolean;
  onHover: (info: string | null) => void;
}) {
  const [hovered, setHovered] = useState(false);

  const { geom, hasFaces, visibleSegments, hiddenSegments } = useMemo(() => {
    const g = new THREE.BufferGeometry();
    const positions: number[] = [];

    for (const face of solid.faces) {
      if (face.length < 3) continue;
      const pts = face
        .map((idx) => solid.vertices[idx])
        .filter((v): v is Point3D => Boolean(v))
        .map((v) => new THREE.Vector3(...edToThree(v)));
      appendTriangulatedFace(pts, positions);
    }

    if (positions.length > 0) {
      g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
      g.computeVertexNormals();
    }

    const seen = new Set<string>();
    const vis: [number, number, number][] = [];
    const hid: [number, number, number][] = [];

    for (const e of solid.edges) {
      const a = e[0];
      const b = e[1];
      const va = solid.vertices[a];
      const vb = solid.vertices[b];
      if (!va || !vb) continue;
      const key = `${Math.min(a, b)}_${Math.max(a, b)}`;
      if (seen.has(key)) continue;
      seen.add(key);
      vis.push(edToThree(va), edToThree(vb));
    }

    for (const e of solid.hidden_edges) {
      const a = e[0];
      const b = e[1];
      const va = solid.vertices[a];
      const vb = solid.vertices[b];
      if (!va || !vb) continue;
      const key = `${Math.min(a, b)}_${Math.max(a, b)}`;
      if (seen.has(key)) continue;
      seen.add(key);
      hid.push(edToThree(va), edToThree(vb));
    }

    return {
      geom: g,
      hasFaces: positions.length > 0,
      visibleSegments: vis,
      hiddenSegments: hid,
    };
  }, [solid]);

  useEffect(() => {
    return () => {
      geom.dispose();
    };
  }, [geom]);

  const solidTitle = solid.solid_type.replace(/_/g, " ");
  const solidColor = hovered ? "#2563EB" : resolveColorOnWhite(solid.color, "#0EA5E9");

  return (
    <group>
      {hasFaces && (
        <mesh
          geometry={geom}
          renderOrder={1}
          onPointerOver={(e) => {
            e.stopPropagation();
            setHovered(true);
            onHover(`Solid: ${solidTitle}`);
          }}
          onPointerOut={() => {
            setHovered(false);
            onHover(null);
          }}
        >
          <meshStandardMaterial
            color={solidColor}
            transparent
            opacity={Math.min(0.86, Math.max(0.62, solid.opacity + (hovered ? 0.34 : 0.27)))}
            side={THREE.DoubleSide}
            depthWrite={false}
            roughness={0.38}
            metalness={0.12}
            polygonOffset
            polygonOffsetFactor={1}
            polygonOffsetUnits={1}
          />
        </mesh>
      )}
      {visibleSegments.length >= 2 && (
        <Line
          segments
          points={visibleSegments}
          color="#0F172A"
          lineWidth={hovered ? 2.4 : 1.75}
        />
      )}
      {showHiddenEdges && hiddenSegments.length >= 2 && (
        <Line
          segments
          points={hiddenSegments}
          color="#64748B"
          lineWidth={1.15}
          dashed
          dashSize={3}
          gapSize={2}
        />
      )}
    </group>
  );
});

const AnimatedStepLine3D = React.memo(function AnimatedStepLine3D({
  points,
  color,
  lineWidth,
  dashed,
  dashSize,
  gapSize,
  isCurrentStep,
  playbackSpeed,
}: {
  points: [[number, number, number], [number, number, number]];
  color: string;
  lineWidth: number;
  dashed: boolean;
  dashSize: number;
  gapSize: number;
  isCurrentStep: boolean;
  playbackSpeed: number;
}) {
  const [flashRed, setFlashRed] = useState(isCurrentStep);

  useEffect(() => {
    const startTimer = setTimeout(() => setFlashRed(isCurrentStep), 0);
    if (!isCurrentStep) {
      return () => clearTimeout(startTimer);
    }
    const ms = Math.round(900 / Math.max(1, playbackSpeed || 1));
    const endTimer = setTimeout(() => setFlashRed(false), ms);
    return () => {
      clearTimeout(startTimer);
      clearTimeout(endTimer);
    };
  }, [isCurrentStep, playbackSpeed]);

  return (
    <Line
      points={points}
      color={flashRed ? "#DC2626" : color}
      lineWidth={lineWidth}
      dashed={dashed}
      dashSize={dashSize}
      gapSize={gapSize}
    />
  );
});

type RollingAnimMeta =
  | {
      kind: "cycloid";
      radius: number;
      point_offset: number;
      x_shift: number;
      circ: number;
      turns: number;
      dir_sign: number;
      phi0: number;
      surface_angle_deg?: number;
      piv_x?: number;
      piv_y?: number;
    }
  | {
      kind: "epi_hypo";
      is_epi: boolean;
      R: number;
      r: number;
      d_pt: number;
      turns: number;
      dir_sign: number;
      phase_rad: number;
      theta_rad: number;
      rot_angle: number;
    };

const RollingCurveWheel3D = React.memo(function RollingCurveWheel3D({
  anim,
  currentStep,
  totalFrames,
  isPlaying,
  playbackSpeed,
  rollingEnabled,
  telemetryRef,
  centerHex = "#EA580C",
  tracingHex = "#059669",
}: {
  anim: RollingAnimMeta;
  currentStep: number;
  totalFrames: number;
  isPlaying: boolean;
  playbackSpeed: number;
  rollingEnabled: boolean;
  telemetryRef: React.RefObject<HTMLDivElement | null>;
  centerHex?: string;
  tracingHex?: string;
}) {
  const wheelGroupRef = useRef<THREE.Group | null>(null);
  const wheelSpinGroupRef = useRef<THREE.Group | null>(null);
  const contactPinRef = useRef<THREE.Mesh | null>(null);
  const phaseRef = useRef<number>(currentStep <= 1 ? 0 : Math.min(1, (currentStep - 1) / Math.max(1, totalFrames - 1)));
    const prevStepRef = useRef<number>(currentStep);
    const prevPlayingRef = useRef<boolean>(isPlaying);
    const prevRollBtnRef = useRef<boolean>(rollingEnabled);

  const r = anim.kind === "cycloid" ? anim.radius : anim.r;
  const dPt = anim.kind === "cycloid" ? anim.point_offset : anim.d_pt;
  const wheelDepth = Math.max(3.6, Math.min(8.0, r * 0.24));

  const spokeAngles = useMemo(() => {
    const arr: number[] = [];
    for (let k = 0; k < 12; k++) {
      arr.push((2 * Math.PI * k) / 12);
    }
    return arr;
  }, []);

  const evalPosition = useCallback(
    (uRaw: number) => {
      const u = Math.max(0, Math.min(1, uRaw));
      let cx = 0;
      let cy = 0;
      let spokeAng = 0;
      let nx = 0;
      let ny = -r;
      let pxW = 0;
      let pyW = 0;

      if (anim.kind === "cycloid") {
        const t = 2 * Math.PI * anim.turns * u;
        const cxRaw = anim.x_shift + anim.dir_sign * anim.radius * t;
        const cyRaw = 0;
        const nxRaw = cxRaw;
        const nyRaw = -anim.radius;
        const spRaw = anim.phi0 - anim.dir_sign * t;
        const pxRaw = cxRaw + anim.point_offset * Math.cos(spRaw);
        const pyRaw = anim.point_offset * Math.sin(spRaw);
        const angRad = THREE.MathUtils.degToRad(anim.surface_angle_deg || 0);
        if (Math.abs(angRad) > 1e-4) {
          const pivX = anim.piv_x ?? anim.x_shift;
          const pivY = anim.piv_y ?? -anim.radius;
          const ca = Math.cos(angRad);
          const sa = Math.sin(angRad);
          cx = pivX + (cxRaw - pivX) * ca - (cyRaw - pivY) * sa;
          cy = pivY + (cxRaw - pivX) * sa + (cyRaw - pivY) * ca;
          nx = pivX + (nxRaw - pivX) * ca - (nyRaw - pivY) * sa;
          ny = pivY + (nxRaw - pivX) * sa + (nyRaw - pivY) * ca;
          pxW = pivX + (pxRaw - pivX) * ca - (pyRaw - pivY) * sa;
          pyW = pivY + (pxRaw - pivX) * sa + (pyRaw - pivY) * ca;
          spokeAng = spRaw + angRad;
        } else {
          cx = cxRaw;
          cy = cyRaw;
          nx = nxRaw;
          ny = nyRaw;
          pxW = pxRaw;
          pyW = pyRaw;
          spokeAng = spRaw;
        }
      } else {
        const phi = anim.theta_rad * u;
        const angC = anim.rot_angle - anim.dir_sign * phi;
        const rCenter = anim.is_epi ? anim.R + anim.r : Math.abs(anim.R - anim.r);
        cx = rCenter * Math.cos(angC);
        cy = rCenter * Math.sin(angC);
        const x0 = anim.is_epi
          ? (anim.R + anim.r) * Math.cos(phi) -
            anim.d_pt * Math.cos(((anim.R + anim.r) / anim.r) * phi + anim.phase_rad)
          : (anim.R - anim.r) * Math.cos(phi) +
            anim.d_pt * Math.cos(((anim.R - anim.r) / anim.r) * phi - anim.phase_rad);
        const y0 = anim.is_epi
          ? (anim.R + anim.r) * Math.sin(phi) -
            anim.d_pt * Math.sin(((anim.R + anim.r) / anim.r) * phi + anim.phase_rad)
          : (anim.R - anim.r) * Math.sin(phi) -
            anim.d_pt * Math.sin(((anim.R - anim.r) / anim.r) * phi - anim.phase_rad);
        const ly = anim.dir_sign > 0 ? -y0 : y0;
        const cosR = Math.cos(anim.rot_angle);
        const sinR = Math.sin(anim.rot_angle);
        pxW = x0 * cosR - ly * sinR;
        pyW = x0 * sinR + ly * cosR;
        spokeAng = Math.atan2(pyW - cy, pxW - cx);
        nx = anim.R * Math.cos(angC);
        ny = anim.R * Math.sin(angC);
      }
      return { cx, cy, spokeAng, nx, ny, pxW, pyW };
    },
    [anim, r]
  );

  // Real-time progressive trajectory Line object (no per-frame React state updates)
  const trajLineObj = useMemo(() => {
    const geom = new THREE.BufferGeometry();
    const maxPts = 160;
    const arr = new Float32Array(maxPts * 3);
    for (let i = 0; i < maxPts; i++) {
      const { pxW, pyW } = evalPosition(i / (maxPts - 1));
      arr[i * 3] = pxW;
      arr[i * 3 + 1] = pyW;
      arr[i * 3 + 2] = 0.6;
    }
    geom.setAttribute("position", new THREE.BufferAttribute(arr, 3));
    geom.setDrawRange(0, 2);
    const mat = new THREE.LineBasicMaterial({ color: "#059669", linewidth: 2 });
    return new THREE.Line(geom, mat);
  }, [evalPosition]);

  useEffect(() => {
    return () => {
      trajLineObj.geometry.dispose();
      (trajLineObj.material as THREE.Material).dispose();
    };
  }, [trajLineObj]);

  const initPosPose = useMemo(() => evalPosition(0), [evalPosition]);
  const finalPosPose = useMemo(() => evalPosition(1), [evalPosition]);

  useFrame((_, delta) => {
    const dt = Math.min(delta, 0.05);
    const safeSpeed = Math.max(1, playbackSpeed || 1);
    prevPlayingRef.current = isPlaying;
    prevRollBtnRef.current = rollingEnabled;

    if (rollingEnabled || isPlaying) {
      // Continuous, unbroken 1x loop playback on the 3D sheet
      phaseRef.current = (phaseRef.current + dt * 0.16 * safeSpeed) % 1;
    } else if (prevStepRef.current !== currentStep) {
      phaseRef.current = Math.max(0, Math.min(1, (currentStep - 1) / Math.max(1, totalFrames - 1)));
    }
    prevStepRef.current = currentStep;

    const u = Math.max(0, Math.min(1, phaseRef.current));
    const { cx, cy, spokeAng, nx, ny, pxW, pyW } = evalPosition(u);

    if (wheelGroupRef.current) {
      wheelGroupRef.current.position.set(cx, cy, 0);
    }
    if (wheelSpinGroupRef.current) {
      wheelSpinGroupRef.current.rotation.z = spokeAng;
    }
    if (contactPinRef.current) {
      contactPinRef.current.position.set(nx, ny, wheelDepth * 0.52);
    }

    const drawCount = Math.max(2, Math.min(160, Math.round(u * 159) + 1));
    trajLineObj.geometry.setDrawRange(0, drawCount);

    if (telemetryRef.current) {
      if (anim.kind === "cycloid") {
        const revDeg = 360 * anim.turns * u;
        const distNow = anim.circ * u;
        const trackH = Math.hypot(pxW - nx, pyW - ny);
        const incTxt = Math.abs(anim.surface_angle_deg || 0) > 1e-2 ? `Track ${anim.surface_angle_deg?.toFixed(0)}° | ` : "";
        telemetryRef.current.textContent =
          `${incTxt}θ=${revDeg.toFixed(1)}° | s=${distNow.toFixed(2)}/${anim.circ.toFixed(2)} mm | C⟂=${r.toFixed(1)} mm | h_P=${trackH.toFixed(1)} mm`;
      } else {
        const revDeg = 360 * anim.turns * u;
        telemetryRef.current.textContent =
          `θ_roll=${revDeg.toFixed(1)}° | r=${anim.r.toFixed(1)} mm | R=${anim.R.toFixed(1)} mm`;
      }
    }
  });

  return (
    <group>
      {/* Initial Position Ring (C0) & Final Position Ring (C_end) */}
      <mesh position={[initPosPose.cx, initPosPose.cy, 0]}>
        <torusGeometry args={[r, Math.max(0.32, wheelDepth * 0.08), 8, 40]} />
        <meshStandardMaterial color="#94A3B8" transparent opacity={0.45} />
      </mesh>
      <mesh position={[finalPosPose.cx, finalPosPose.cy, 0]}>
        <torusGeometry args={[r, Math.max(0.32, wheelDepth * 0.08), 8, 40]} />
        <meshStandardMaterial color="#CBD5E1" transparent opacity={0.45} />
      </mesh>

      {/* Real-time Cycloidal Trajectory */}
      <primitive object={trajLineObj} />

      {/* Rotating Genuine 3D Solid Circular Disc */}
      <group ref={wheelGroupRef}>
        <group ref={wheelSpinGroupRef}>
          <mesh rotation={[Math.PI / 2, 0, 0]} castShadow renderOrder={2}>
            <cylinderGeometry args={[r, r, wheelDepth, 48]} />
            <meshStandardMaterial
              color="#0EA5E9"
              transparent
              opacity={0.42}
              roughness={0.35}
              metalness={0.18}
              depthWrite={false}
            />
          </mesh>
          {/* Central rotational axle shaft perpendicular to disc plane */}
          <mesh rotation={[Math.PI / 2, 0, 0]}>
            <cylinderGeometry args={[Math.max(1.2, r * 0.06), Math.max(1.2, r * 0.06), wheelDepth * 2.1, 16]} />
            <meshStandardMaterial color="#334155" roughness={0.4} metalness={0.5} />
          </mesh>
          {/* 12 radial spoke markings fixed rigidly to the rotating 3D disc */}
          {spokeAngles.map((ang, k) => (
            <group key={`sp_${k}`} rotation={[0, 0, ang]}>
              <mesh position={[r * 0.5, 0, wheelDepth * 0.52]}>
                <boxGeometry
                  args={[
                    r,
                    k === 0 ? Math.max(0.85, wheelDepth * 0.24) : Math.max(0.32, wheelDepth * 0.09),
                    Math.max(0.28, wheelDepth * 0.08),
                  ]}
                />
                <meshStandardMaterial color={k === 0 ? "#D97706" : "#64748B"} roughness={0.38} />
              </mesh>
            </group>
          ))}
          <mesh position={[0, 0, wheelDepth * 0.45]}>
            <torusGeometry args={[r, Math.max(0.5, wheelDepth * 0.14), 12, 48]} />
            <meshStandardMaterial color="#DC2626" roughness={0.4} />
          </mesh>
          {Math.abs(dPt - r) > 0.3 && (
            <mesh>
              <torusGeometry args={[dPt, Math.max(0.35, wheelDepth * 0.1), 8, 40]} />
              <meshStandardMaterial color="#2563EB" roughness={0.45} />
            </mesh>
          )}
          <mesh position={[0, 0, wheelDepth * 0.56]}>
            <sphereGeometry args={[Math.max(1.4, wheelDepth * 0.34), 16, 16]} />
            <meshStandardMaterial color={centerHex} roughness={0.3} />
          </mesh>
          {/* Tracing Point P attached to disc circumference */}
          <mesh position={[dPt, 0, wheelDepth * 0.58]}>
            <sphereGeometry args={[Math.max(1.8, wheelDepth * 0.42), 20, 20]} />
            <meshStandardMaterial color={tracingHex} roughness={0.22} />
          </mesh>
        </group>
      </group>
      <mesh ref={contactPinRef}>
        <sphereGeometry args={[Math.max(1.1, wheelDepth * 0.28), 14, 14]} />
        <meshStandardMaterial color="#7C3AED" roughness={0.3} />
      </mesh>
    </group>
  );
});

type PresetAngle = "iso" | "front" | "top" | "side";

interface CameraRigProps {
  center: [number, number, number];
  fitRadius: number;
  planarFrontIso?: boolean;
  cameraMode: "perspective" | "orthographic";
  controlsRef: React.MutableRefObject<OrbitControlsImpl | null>;
  pointerNorm: React.MutableRefObject<{ x: number; y: number; active: boolean }>;
  isDraggingRef: React.MutableRefObject<boolean>;
  cursorTiltEnabled: boolean;
  fitRequest: { preset: PresetAngle; seq: number };
  rigRef: React.RefObject<THREE.Group | null>;
}

/**
 * Computes exact distance & orthographic zoom from live canvas aspect ratio
 * so the complete 3D object + planes fit inside the workspace without cropping.
 */
function computeFitDistance(fitRadius: number, aspect: number, fovDeg = 40): number {
  const halfFovRad = THREE.MathUtils.degToRad(fovDeg * 0.5);
  const tanHalf = Math.tan(halfFovRad);
  const safeAspect = Math.max(0.45, aspect);
  const fitFactor = 1.18;
  const dv = (fitRadius * fitFactor) / tanHalf;
  const dh = (fitRadius * fitFactor) / (tanHalf * Math.min(1, safeAspect));
  return Math.max(dv, dh);
}

function getPresetOffset(preset: PresetAngle, dist: number, planarFrontIso = false): THREE.Vector3 {
  if (preset === "front") return new THREE.Vector3(0, 0, dist);
  if (preset === "top") return new THREE.Vector3(0, dist, 0.01);
  if (preset === "side") return new THREE.Vector3(dist, 0, 0);
  if (planarFrontIso) {
    // Showcase 2D-in-VP planar curves/conics/scales upright with clear HP table surface depth
    return new THREE.Vector3(dist * 0.28, dist * 0.22, dist * 0.94);
  }
  // Balanced isometric diagonal
  return new THREE.Vector3(dist * 0.62, dist * 0.48, dist * 0.68);
}

function CameraAndRigController({
  center,
  fitRadius,
  planarFrontIso = false,
  cameraMode,
  controlsRef,
  pointerNorm,
  isDraggingRef,
  cursorTiltEnabled,
  fitRequest,
  rigRef,
}: CameraRigProps) {
  const { size } = useThree();
  const isTransitioningRef = useRef(false);
  const pendingSnapRef = useRef(false);
  const lastSeqRef = useRef<number>(-1);
  const targetPosRef = useRef(new THREE.Vector3());
  const targetLookRef = useRef(new THREE.Vector3(...center));
  const targetZoomRef = useRef(1);

  const aspect = size.width / Math.max(1, size.height);
  const fitDist = useMemo(() => computeFitDistance(fitRadius, aspect, 40), [fitRadius, aspect]);
  const computedOrthoZoom = useMemo(() => {
    const minDim = Math.max(180, Math.min(size.width, size.height));
    return Math.max(0.6, Math.min(6, minDim / (2.35 * fitRadius)));
  }, [size.width, size.height, fitRadius]);

  // Trigger smooth fit whenever fitRequest, cameraMode, or container dimensions reset
  useEffect(() => {
    const c = new THREE.Vector3(...center);
    const offset = getPresetOffset(fitRequest.preset, fitDist, planarFrontIso);
    targetPosRef.current.copy(c).add(offset);
    targetLookRef.current.copy(c);
    targetZoomRef.current = computedOrthoZoom;

    if (lastSeqRef.current === -1) {
      // Snap cleanly on initial mount / mode switch inside useFrame so nothing starts oversized
      lastSeqRef.current = fitRequest.seq;
      pendingSnapRef.current = true;
      isTransitioningRef.current = false;
    } else if (fitRequest.seq !== lastSeqRef.current) {
      lastSeqRef.current = fitRequest.seq;
      pendingSnapRef.current = false;
      isTransitioningRef.current = true;
    }
  }, [fitRequest, center, fitDist, computedOrthoZoom, planarFrontIso]);

  useFrame((state, delta) => {
    const dt = Math.min(delta, 0.05);
    const cam = state.camera;

    if (pendingSnapRef.current) {
      cam.position.copy(targetPosRef.current);
      if (cameraMode === "orthographic" && "zoom" in cam) {
        const ortho = cam as THREE.OrthographicCamera;
        ortho.zoom = targetZoomRef.current;
        ortho.updateProjectionMatrix();
      }
      if (controlsRef.current) {
        controlsRef.current.target.copy(targetLookRef.current);
        controlsRef.current.update();
      }
      pendingSnapRef.current = false;
    }

    if (isTransitioningRef.current && controlsRef.current) {
      cam.position.x = THREE.MathUtils.damp(cam.position.x, targetPosRef.current.x, 7.5, dt);
      cam.position.y = THREE.MathUtils.damp(cam.position.y, targetPosRef.current.y, 7.5, dt);
      cam.position.z = THREE.MathUtils.damp(cam.position.z, targetPosRef.current.z, 7.5, dt);

      controlsRef.current.target.x = THREE.MathUtils.damp(controlsRef.current.target.x, targetLookRef.current.x, 7.5, dt);
      controlsRef.current.target.y = THREE.MathUtils.damp(controlsRef.current.target.y, targetLookRef.current.y, 7.5, dt);
      controlsRef.current.target.z = THREE.MathUtils.damp(controlsRef.current.target.z, targetLookRef.current.z, 7.5, dt);

      if (cameraMode === "orthographic" && "zoom" in cam) {
        const ortho = cam as THREE.OrthographicCamera;
        ortho.zoom = THREE.MathUtils.damp(ortho.zoom, targetZoomRef.current, 7.5, dt);
        ortho.updateProjectionMatrix();
      }

      controlsRef.current.update();

      if (
        cam.position.distanceTo(targetPosRef.current) < 0.2 &&
        controlsRef.current.target.distanceTo(targetLookRef.current) < 0.2
      ) {
        cam.position.copy(targetPosRef.current);
        controlsRef.current.target.copy(targetLookRef.current);
        controlsRef.current.update();
        isTransitioningRef.current = false;
      }
    }

    if (rigRef.current) {
      const wantY =
        cursorTiltEnabled && !isDraggingRef.current && pointerNorm.current.active
          ? pointerNorm.current.x * 0.14
          : 0;
      const wantX =
        cursorTiltEnabled && !isDraggingRef.current && pointerNorm.current.active
          ? -pointerNorm.current.y * 0.08
          : 0;
      rigRef.current.rotation.y = THREE.MathUtils.damp(rigRef.current.rotation.y, wantY, 6.5, dt);
      rigRef.current.rotation.x = THREE.MathUtils.damp(rigRef.current.rotation.x, wantX, 6.5, dt);
    }
  });

  return (
    <OrbitControls
      ref={controlsRef}
      makeDefault
      target={center}
      enableDamping
      dampingFactor={0.07}
      rotateSpeed={0.75}
      panSpeed={0.85}
      zoomSpeed={0.9}
      screenSpacePanning
      minDistance={fitDist * 0.22}
      maxDistance={fitDist * 4.5}
      touches={{
        ONE: THREE.TOUCH.ROTATE,
        TWO: THREE.TOUCH.DOLLY_PAN,
      }}
      onStart={() => {
        isDraggingRef.current = true;
        isTransitioningRef.current = false;
      }}
      onEnd={() => {
        isDraggingRef.current = false;
      }}
    />
  );
}

export interface Viewport3DHandle {
  resetCamera: () => void;
  capturePng: () => string | null;
}

interface Selected3DPointState {
  id: string;
  label: string;
  pos3d: Point3D;
  posThree: [number, number, number];
  hex: string;
  pointDisplay: string;
  tnKind: TangentNormalKind;
  description: string;
}

function SelectedPointScreenTracker({
  targetPosThree,
  rigRef,
  containerRef,
  cardRef,
}: {
  targetPosThree: [number, number, number] | null;
  rigRef: React.RefObject<THREE.Group | null>;
  containerRef: React.RefObject<HTMLDivElement | null>;
  cardRef: React.RefObject<HTMLDivElement | null>;
}) {
  const { camera, size } = useThree();
  const vec = useMemo(() => new THREE.Vector3(), []);

  useFrame(() => {
    const cardEl = cardRef.current;
    const contEl = containerRef.current;
    if (!targetPosThree || !cardEl || !contEl) return;

    vec.set(targetPosThree[0], targetPosThree[1], targetPosThree[2]);
    // Transform through current rig pivot matrix when present so cursor-tilt shifts track seamlessly
    if (rigRef.current) {
      rigRef.current.updateWorldMatrix(true, false);
      const rigParent = rigRef.current.parent;
      if (rigParent) {
        vec.sub(rigParent.position);
        vec.applyMatrix4(rigRef.current.matrixWorld);
      }
    }
    vec.project(camera);

    const sx = (vec.x * 0.5 + 0.5) * size.width;
    const sy = (-vec.y * 0.5 + 0.5) * size.height;
    const cardW = cardEl.offsetWidth || 236;
    const cardH = cardEl.offsetHeight || 96;
    const pad = 10;

    // Place card close to selected point, flipping side smoothly when near right/bottom edge
    let left = sx + 16;
    if (left + cardW > size.width - pad) {
      left = sx - cardW - 16;
    }
    left = Math.max(pad, Math.min(size.width - cardW - pad, left));

    let top = sy - cardH * 0.5;
    if (top < 42) top = Math.min(size.height - cardH - 46, sy + 18);
    top = Math.max(42, Math.min(size.height - cardH - 44, top));

    cardEl.style.transform = `translate3d(${Math.round(left)}px, ${Math.round(top)}px, 0)`;
    cardEl.style.opacity = vec.z > 1 ? "0.25" : "1";
  });

  return null;
}

interface Viewport3DProps {
  solution: GeometrySolution | null;
  currentStep: number;
  isPlaying?: boolean;
  playbackSpeed?: number;
  visibility: ViewportVisibility;
  cameraMode: "perspective" | "orthographic";
  fitTrigger?: string;
  showAllPointLabels?: boolean;
}

export const Viewport3D = React.memo(
  forwardRef<Viewport3DHandle, Viewport3DProps>(function Viewport3D(
    {
      solution,
      currentStep,
      isPlaying = false,
      playbackSpeed = 1,
      visibility,
      cameraMode,
      fitTrigger,
      showAllPointLabels = false,
    },
    ref
  ) {
    const containerRef = useRef<HTMLDivElement | null>(null);
    const controlsRef = useRef<OrbitControlsImpl | null>(null);
    const glRef = useRef<THREE.WebGLRenderer | null>(null);
    const rigRef = useRef<THREE.Group | null>(null);
    const pointerNorm = useRef({ x: 0, y: 0, active: false });
    const isDraggingRef = useRef(false);
    const rollingTelemetryRef = useRef<HTMLDivElement | null>(null);
    const selectedCardRef = useRef<HTMLDivElement | null>(null);

    const [cursorTiltEnabled, setCursorTiltEnabled] = useState(true);
    const [rollingEnabled, setRollingEnabled] = useState(true);
    const [hoverInfo, setHoverInfo] = useState<string | null>(null);
    const [hoveredPointId, setHoveredPointId] = useState<string | null>(null);
    const [selectedPoint, setSelectedPoint] = useState<Selected3DPointState | null>(null);
    const [fitRequest, setFitRequest] = useState<{ preset: PresetAngle; seq: number }>({
      preset: "iso",
      seq: 0,
    });

    const bounds = solution?.bounds_mm ?? 110;

    // Compute exact bounding sphere & center over solution geometry + proportional HP/VP planes
    const { center, fitRadius, planeSize, minThreeY } = useMemo(() => {
      const box = new THREE.Box3();
      let hasGeom = false;
      const expandPt = (p: Point3D) => {
        const [x, y, z] = edToThree(p);
        box.expandByPoint(new THREE.Vector3(x, y, z));
        hasGeom = true;
      };

      if (solution) {
        solution.solids.forEach((s) => s.vertices.forEach(expandPt));
        solution.polygons.forEach((poly) => poly.vertices.forEach(expandPt));
        solution.lines.forEach((l) => {
          expandPt(l.start);
          expandPt(l.end);
        });
        solution.points.forEach((pt) => expandPt(pt.position));
      }

      const cVec = new THREE.Vector3(0, 0, 0);
      let geomRadius = bounds * 0.55;
      let lowestY = 0;
      if (hasGeom && !box.isEmpty()) {
        box.getCenter(cVec);
        const sphere = new THREE.Sphere();
        box.getBoundingSphere(sphere);
        geomRadius = Math.max(bounds * 0.42, sphere.radius);
        lowestY = box.min.y;
      }

      const pSize = Math.max(bounds * 1.45, geomRadius * 2.15);
      const effectiveFitRadius = Math.max(geomRadius * 1.12, pSize * 0.58);

      return {
        center: [cVec.x, cVec.y, cVec.z] as [number, number, number],
        fitRadius: effectiveFitRadius,
        planeSize: pSize,
        minThreeY: lowestY,
      };
    }, [solution, bounds]);

    // Auto re-fit and clear stale point selection when mode/solution/camera changes
    useEffect(() => {
      queueMicrotask(() => {
        setSelectedPoint(null);
        setHoveredPointId(null);
        setHoverInfo(null);
        setFitRequest((prev) => ({ preset: "iso", seq: prev.seq + 1 }));
      });
    }, [solution, cameraMode, fitTrigger]);

    // Native non-passive wheel listener: keep wheel zoom strictly inside 3D workspace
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

    const triggerCameraView = useCallback((preset: PresetAngle) => {
      setFitRequest((prev) => ({ preset, seq: prev.seq + 1 }));
    }, []);

    useImperativeHandle(
      ref,
      () => ({
        resetCamera: () => triggerCameraView("iso"),
        capturePng: () => {
          if (!glRef.current) return null;
          return glRef.current.domElement.toDataURL("image/png");
        },
      }),
      [triggerCameraView]
    );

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
      setHoverInfo(null);
    }, []);

    const vpBorderSegments = useMemo<[number, number, number][]>(() => {
      const h = planeSize * 0.5;
      return [
        [-h, -h, 0], [h, -h, 0],
        [h, -h, 0], [h, h, 0],
        [h, h, 0], [-h, h, 0],
        [-h, h, 0], [-h, -h, 0],
      ];
    }, [planeSize]);

    const rollingAnimMeta = useMemo<RollingAnimMeta | null>(() => {
      const raw = solution?.explanation?.animation_3d as Record<string, unknown> | undefined;
      if (!raw || typeof raw !== "object") return null;
      if (raw.kind === "cycloid" || raw.kind === "epi_hypo") {
        return raw as unknown as RollingAnimMeta;
      }
      return null;
    }, [solution]);

    const animState3D = useMemo(
      () => AnimationController.computeFrameState(solution, currentStep),
      [solution, currentStep]
    );
    const pointColorRegistry = useMemo(
      () => assignPointColours(solution),
      [solution]
    );
    const visible3DPointsWithColors = useMemo(() => {
      if (!solution) return [];
      return solution.points
        .filter((pt) => animState3D.visiblePointIds.has(pt.id))
        .map((pt) => ({
          pt,
          assigned: pointColorRegistry.getFor3DPoint(pt.label, pt.position, pt.id),
        }));
    }, [solution, animState3D.visiblePointIds, pointColorRegistry]);

    const labelScale = Math.max(2.4, Math.min(3.6, bounds * 0.026));
    const isPlanarVpTopic = Boolean(
      solution && ["curves", "conics", "scales", "intro"].includes(solution.topic)
    );
    const hpPlaneY = isPlanarVpTopic ? Math.min(-0.15, minThreeY - 0.15) : -0.15;
    const initialDist = computeFitDistance(fitRadius, 1.2, 40);
    const initialOffset = getPresetOffset("iso", initialDist, isPlanarVpTopic);
    const initialCamPos: [number, number, number] = [
      center[0] + initialOffset.x,
      center[1] + initialOffset.y,
      center[2] + initialOffset.z,
    ];

    return (
      <div
        ref={containerRef}
        className={`relative w-full h-full bg-white touch-none select-none ${
          hoverInfo ? "cursor-pointer" : "cursor-grab active:cursor-grabbing"
        }`}
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
        onDoubleClick={() => triggerCameraView("iso")}
      >
        <CanvasErrorBoundary>
          <React.Suspense fallback={null}>
            <Canvas
              shadows
              dpr={[1, 1.5]}
              gl={{
                preserveDrawingBuffer: true,
                antialias: true,
                powerPreference: "default",
              }}
              onPointerMissed={() => setSelectedPoint(null)}
              onCreated={({ gl }) => {
                glRef.current = gl;
              }}
            >
          <color attach="background" args={["#ffffff"]} />
          <ambientLight intensity={0.78} />
          <hemisphereLight args={["#ffffff", "#e2e8f0", 0.62]} />
          <directionalLight
            position={[bounds * 1.4, bounds * 2.1, bounds * 1.4]}
            intensity={1.15}
            castShadow
            shadow-mapSize={[1024, 1024]}
            shadow-bias={-0.0004}
          />
          <directionalLight
            position={[-bounds * 1.2, bounds * 0.5, -bounds * 1.0]}
            intensity={0.42}
          />
          <directionalLight
            position={[0, -bounds * 1.6, bounds * 0.35]}
            intensity={0.58}
          />

          {cameraMode === "perspective" ? (
            <PerspectiveCamera
              makeDefault
              position={initialCamPos}
              fov={40}
              near={0.5}
              far={6000}
            />
          ) : (
            <OrthographicCamera
              makeDefault
              position={initialCamPos}
              zoom={1.8}
              near={-2000}
              far={6000}
            />
          )}

          <CameraAndRigController
            center={center}
            fitRadius={fitRadius}
            planarFrontIso={isPlanarVpTopic}
            cameraMode={cameraMode}
            controlsRef={controlsRef}
            pointerNorm={pointerNorm}
            isDraggingRef={isDraggingRef}
            cursorTiltEnabled={cursorTiltEnabled}
            fitRequest={fitRequest}
            rigRef={rigRef}
          />

          <group position={center}>
            <group ref={rigRef}>
              <group position={[-center[0], -center[1], -center[2]]}>
                <mesh
                  rotation={[-Math.PI / 2, 0, 0]}
                  position={[0, hpPlaneY - 0.03, 0]}
                  renderOrder={-3}
                  receiveShadow
                >
                  <planeGeometry args={[planeSize * 1.1, planeSize * 1.1]} />
                  <shadowMaterial transparent opacity={0.07} depthWrite={false} />
                </mesh>

                {/* Step 2+: Horizontal Plane (HP / Table Surface) */}
                {visibility.hp && currentStep >= 2 && (
                  <group>
                    <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, hpPlaneY, 0]} renderOrder={-2}>
                      <planeGeometry args={[planeSize, planeSize]} />
                      <meshStandardMaterial
                        color="#10B981"
                        transparent
                        opacity={0.1}
                        side={THREE.DoubleSide}
                        depthWrite={false}
                      />
                    </mesh>
                    <gridHelper
                      args={[planeSize, Math.min(32, Math.max(16, Math.round(planeSize / 16) * 2)), "#34D399", "#E2E8F0"]}
                      position={[0, hpPlaneY + 0.03, 0]}
                    />
                    {visibility.labels && (
                      <Label3D
                        position={[planeSize * 0.44, hpPlaneY + 2.5, planeSize * 0.44]}
                        text="HP"
                        color="#0F172A"
                        fontSize={labelScale * 1.15}
                      />
                    )}
                  </group>
                )}

                {/* Step 2+: Vertical Plane (VP) */}
                {visibility.vp && currentStep >= 2 && (
                  <group>
                    <mesh position={[0, 0, -0.15]} renderOrder={-2}>
                      <planeGeometry args={[planeSize, planeSize]} />
                      <meshStandardMaterial
                        color="#F43F5E"
                        transparent
                        opacity={0.07}
                        side={THREE.DoubleSide}
                        depthWrite={false}
                      />
                    </mesh>
                    <Line
                      segments
                      points={vpBorderSegments}
                      color="#FDA4AF"
                      lineWidth={1.0}
                    />
                    {visibility.labels && (
                      <Label3D
                        position={[planeSize * 0.44, planeSize * 0.44, 1.5]}
                        text="VP"
                        color="#0F172A"
                        fontSize={labelScale * 1.15}
                      />
                    )}
                  </group>
                )}

                {/* Step 1+: XY Reference Line (Label-Free) */}
                {visibility.xy && currentStep >= 1 && (
                  <group>
                    <Line
                      points={[
                        [-planeSize * 0.5, 0, 0],
                        [planeSize * 0.5, 0, 0],
                      ]}
                      color="#0F172A"
                      lineWidth={2.0}
                    />
                  </group>
                )}

                {/* Coordinate Axes */}
                {visibility.axes && (
                  <group>
                    <Line points={[[0, 0, 0], [35, 0, 0]]} color="#EF4444" lineWidth={1.8} />
                    <Line points={[[0, 0, 0], [0, 35, 0]]} color="#10B981" lineWidth={1.8} />
                    <Line points={[[0, 0, 0], [0, 0, 35]]} color="#2563EB" lineWidth={1.8} />
                  </group>
                )}

                {/* Solution Geometry Elements */}
                {solution && (
                  <group>
                    {rollingAnimMeta && (
                      <RollingCurveWheel3D
                        anim={rollingAnimMeta}
                        currentStep={currentStep}
                        totalFrames={animState3D.totalFrames}
                        isPlaying={isPlaying}
                        playbackSpeed={playbackSpeed}
                        rollingEnabled={rollingEnabled}
                        telemetryRef={rollingTelemetryRef}
                        centerHex={pointColorRegistry.getFor3DPoint("C0").hex}
                        tracingHex={pointColorRegistry.getFor3DPoint("P0").hex}
                      />
                    )}
                    {solution.solids
                      .filter((s) => animState3D.visibleSolidIds.has(s.id))
                      .map((s) => (
                        <SolidMesh
                          key={s.id}
                          solid={s}
                          showHiddenEdges={visibility.hiddenEdges}
                          onHover={setHoverInfo}
                        />
                      ))}

                    {solution.polygons
                      .filter((p) => {
                        if (!animState3D.visiblePolygonIds.has(p.id)) return false;
                        if (rollingAnimMeta && p.id === "rolling_wheel_disk") return false;
                        return true;
                      })
                      .map((p) => (
                        <PolygonMesh
                          key={p.id}
                          poly={p}
                          onHover={setHoverInfo}
                        />
                      ))}

                    {solution.lines
                      .filter((l) => {
                        if (!animState3D.visibleLineIds.has(l.id)) return false;
                        if (l.line_type === "projector" && !visibility.projectors) return false;
                        return true;
                      })
                      .map((l) => {
                        const isDashed =
                          l.line_type === "dashed" ||
                          l.line_type === "projector" ||
                          l.line_type === "dash_dot";
                        const col = resolveColorOnWhite(l.color, "#0F172A");
                        const lw =
                          l.line_type === "projector" || l.line_type === "construction"
                            ? 1.05
                            : Math.max(1.5, l.thickness * 0.85);
                        const animateThisLine =
                          (isPlaying || currentStep < animState3D.totalFrames) &&
                          animState3D.activeLineIds.has(l.id);
                        return (
                          <AnimatedStepLine3D
                            key={l.id}
                            points={[edToThree(l.start), edToThree(l.end)]}
                            color={col}
                            lineWidth={lw}
                            dashed={isDashed}
                            dashSize={l.line_type === "projector" ? 2.5 : 4}
                            gapSize={l.line_type === "projector" ? 2 : 2.5}
                            isCurrentStep={animateThisLine}
                            playbackSpeed={playbackSpeed}
                          />
                        );
                      })}

                    {visible3DPointsWithColors.map(({ pt, assigned }) => {
                        const pos = edToThree(pt.position);
                        const isPtHovered = hoveredPointId === pt.id;
                        const isPtSelected = selectedPoint?.id === pt.id;
                        const ptRadius = Math.min(pt.radius * 0.92, bounds * 0.022);
                        const hitRadius = Math.max(ptRadius * 2.1, bounds * 0.045);
                        const isMandatoryTN =
                          (assigned.tnKind === "tangent" && (pt.label === "T" || pt.label === "T\u2082")) ||
                          (assigned.tnKind === "normal" &&
                            (pt.label === "M" || pt.label === "P" || pt.label === "N"));
                        const showLabel3D = Boolean(showAllPointLabels || isMandatoryTN);
                        return (
                          <group key={pt.id} position={pos}>
                            {showLabel3D && (
                              <Label3D
                                position={[0, ptRadius + labelScale * 0.72, 0]}
                                text={pt.label}
                                color="#0F172A"
                                fontSize={labelScale * (isMandatoryTN ? 0.95 : 0.8)}
                              />
                            )}
                            <mesh
                              onPointerOver={(e) => {
                                e.stopPropagation();
                                setHoveredPointId(pt.id);
                                setHoverInfo(`${assigned.pointDisplay} (Click To Inspect)`);
                              }}
                              onPointerOut={() => {
                                setHoveredPointId(null);
                                setHoverInfo(null);
                              }}
                              onClick={(e) => {
                                e.stopPropagation();
                                if (e.delta > 6) return;
                                setSelectedPoint((prev) =>
                                  prev?.id === pt.id
                                    ? null
                                    : {
                                        id: pt.id,
                                        label: pt.label,
                                        pos3d: pt.position,
                                        posThree: pos,
                                        hex: assigned.hex,
                                        pointDisplay: assigned.pointDisplay,
                                        tnKind: assigned.tnKind,
                                        description: assigned.description,
                                      }
                                );
                              }}
                            >
                              <sphereGeometry
                                args={[
                                  isPtSelected
                                    ? ptRadius * 1.48
                                    : isPtHovered
                                    ? ptRadius * 1.35
                                    : ptRadius,
                                  20,
                                  20,
                                ]}
                              />
                              <meshStandardMaterial
                                color={assigned.hex}
                                roughness={0.25}
                                emissive={isPtSelected ? assigned.hex : "#000000"}
                                emissiveIntensity={isPtSelected ? 0.35 : 0}
                              />
                            </mesh>
                            {/* Generous invisible hit target for easy touch/click selection without enlarging visual point */}
                            <mesh
                              onPointerOver={(e) => {
                                e.stopPropagation();
                                setHoveredPointId(pt.id);
                                setHoverInfo(`${assigned.pointDisplay} (Click To Inspect)`);
                              }}
                              onPointerOut={() => {
                                setHoveredPointId(null);
                                setHoverInfo(null);
                              }}
                              onClick={(e) => {
                                e.stopPropagation();
                                if (e.delta > 6) return;
                                setSelectedPoint((prev) =>
                                  prev?.id === pt.id
                                    ? null
                                    : {
                                        id: pt.id,
                                        label: pt.label,
                                        pos3d: pt.position,
                                        posThree: pos,
                                        hex: assigned.hex,
                                        pointDisplay: assigned.pointDisplay,
                                        tnKind: assigned.tnKind,
                                        description: assigned.description,
                                      }
                                );
                              }}
                            >
                              <sphereGeometry args={[hitRadius, 12, 12]} />
                              <meshBasicMaterial transparent opacity={0} depthWrite={false} />
                            </mesh>
                          </group>
                        );
                      })}

                    {selectedPoint && (
                      <SelectedPointScreenTracker
                        targetPosThree={selectedPoint.posThree}
                        rigRef={rigRef}
                        containerRef={containerRef}
                        cardRef={selectedCardRef}
                      />
                    )}

                    {visibility.dimensions &&
                      solution.dimensions
                        .filter((d) => animState3D.visibleDimensionIds.has(d.id))
                        .map((d) => {
                          const p1 = edToThree(d.start);
                          const p2 = edToThree(d.end);
                          const off = edToThree(d.offset_dir);
                          const sOff: [number, number, number] = [
                            p1[0] + off[0] * d.offset_dist,
                            p1[1] + off[1] * d.offset_dist,
                            p1[2] + off[2] * d.offset_dist,
                          ];
                          const eOff: [number, number, number] = [
                            p2[0] + off[0] * d.offset_dist,
                            p2[1] + off[1] * d.offset_dist,
                            p2[2] + off[2] * d.offset_dist,
                          ];
                          const mid: [number, number, number] = [
                            (sOff[0] + eOff[0]) / 2,
                            (sOff[1] + eOff[1]) / 2,
                            (sOff[2] + eOff[2]) / 2,
                          ];
                          return (
                            <group key={d.id}>
                              <Line
                                points={[p1, sOff]}
                                color="#D97706"
                                lineWidth={0.95}
                                dashed
                                dashSize={2}
                                gapSize={2}
                              />
                              <Line
                                points={[p2, eOff]}
                                color="#D97706"
                                lineWidth={0.95}
                                dashed
                                dashSize={2}
                                gapSize={2}
                              />
                              <Line points={[sOff, eOff]} color="#B45309" lineWidth={1.4} />
                              <Label3D position={mid} text={sanitizeDimensionLabel(d.label)} color="#0F172A" fontSize={labelScale * 0.95} />
                            </group>
                          );
                        })}
                  </group>
                )}
              </group>
            </group>
          </group>
        </Canvas>
          </React.Suspense>
        </CanvasErrorBoundary>

        {/* Top-Left Camera Controls & Hover Feedback (No Color Names) */}
        <div
          className="absolute top-2 left-2 flex flex-col items-start gap-1.5 max-w-[calc(100%-1rem)]"
          onPointerDown={(e) => e.stopPropagation()}
        >
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={() => setCursorTiltEnabled((v) => !v)}
              className={`min-h-[28px] px-2 py-1 rounded-md border text-[10px] font-mono flex items-center gap-1 transition-colors shadow-2xs ${
                cursorTiltEnabled
                  ? "bg-[#2563EB] text-white border-[#2563EB]"
                  : "bg-white/95 text-[#475569] border-[#E2E8F0] hover:text-[#1D4ED8]"
              }`}
              title="Toggle Smooth Mouse-Cursor Angle Response"
            >
              <MousePointer className="w-3 h-3" />
              <span className="hidden sm:inline">Cursor Tilt</span>
            </button>
            <button
              type="button"
              onClick={() => triggerCameraView("iso")}
              className="min-h-[28px] min-w-[28px] inline-flex items-center justify-center p-1.5 rounded-md bg-white/95 hover:bg-[#EFF6FF] border border-[#E2E8F0] hover:border-[#93C5FD] text-[#0F172A] hover:text-[#2563EB] shadow-2xs transition-colors"
              title="Reset Camera View (Or Double-Click)"
              aria-label="Reset Camera View"
            >
              <RotateCcw className="w-3.5 h-3.5" />
            </button>
          </div>
          {hoverInfo && !selectedPoint && (
            <div className="max-w-full truncate px-2.5 py-1 rounded-md bg-[#EFF6FF] border border-[#93C5FD] text-[10.5px] sm:text-[11px] font-mono text-[#1D4ED8] shadow-sm pointer-events-none">
              {hoverInfo}
            </div>
          )}
        </div>

        {/* Interactive Point Identification Popover (Hidden By Default; Swatch Only — Zero Written Color Name) */}
        {selectedPoint && (
          <div
            ref={selectedCardRef}
            role="dialog"
            aria-label="Selected 3D Point Identification"
            data-testid="selected-3d-point-card"
            onPointerDown={(e) => e.stopPropagation()}
            onClick={(e) => e.stopPropagation()}
            style={{ top: 0, left: 0 }}
            className="absolute z-20 w-[238px] sm:w-[264px] max-w-[calc(100%-20px)] rounded-lg bg-white/95 backdrop-blur-sm border-2 border-[#0F172A] p-2.5 shadow-lg text-[#0F172A] transition-opacity duration-150"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5 min-w-0">
                <span
                  aria-label="Point color swatch"
                  data-testid="selected-3d-point-swatch"
                  className="inline-block w-6 h-6 rounded-full border-2 border-[#0F172A] shadow-2xs shrink-0"
                  style={{ backgroundColor: selectedPoint.hex }}
                />
                <div className="min-w-0">
                  <div className="text-xs font-mono font-bold tracking-tight text-[#0F172A] break-words">
                    {selectedPoint.pointDisplay}
                  </div>
                  <div className="text-[10px] font-mono text-[#475569]">
                    ({selectedPoint.pos3d[0].toFixed(1)}, {selectedPoint.pos3d[1].toFixed(1)}, {selectedPoint.pos3d[2].toFixed(1)}) mm
                  </div>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setSelectedPoint(null)}
                aria-label="Deselect point"
                className="p-1 rounded hover:bg-[#F1F5F9] text-[#475569] hover:text-[#0F172A] shrink-0"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            </div>
            <p className="mt-1.5 pt-1.5 border-t border-[#E2E8F0] text-[11px] leading-snug text-[#334155]">
              {selectedPoint.description}
            </p>
          </div>
        )}

        {/* Bottom-Left Camera Angle Presets */}
        <div
          className="absolute bottom-2 left-2 max-w-[calc(100%-1rem)] flex flex-wrap items-center gap-0.5 bg-white/95 border border-[#E2E8F0] rounded-md p-0.5 sm:p-1 text-[10px] font-mono text-[#0F172A] shadow-sm"
          onPointerDown={(e) => e.stopPropagation()}
        >
          {(
            [
              ["iso", "Iso"],
              ["front", "Front"],
              ["top", "Top"],
              ["side", "Side"],
            ] as [PresetAngle, string][]
          ).map(([preset, lbl]) => (
            <button
              key={preset}
              type="button"
              onClick={() => triggerCameraView(preset)}
              className="min-h-[26px] px-2 py-1 rounded hover:bg-[#EFF6FF] hover:text-[#1D4ED8] transition-colors"
            >
              {lbl}
            </button>
          ))}
          {rollingAnimMeta && (
            <button
              type="button"
              onClick={() => setRollingEnabled((v) => !v)}
              className={`min-h-[26px] px-2 py-1 rounded border transition-colors ${
                rollingEnabled
                  ? "bg-[#EFF6FF] border-[#93C5FD] text-[#1D4ED8]"
                  : "border-transparent text-[#475569] hover:text-[#0F172A]"
              }`}
              title="Continuous 3D Loop Playback (1x Speed)"
            >
              {rollingEnabled ? "3D Loop" : "Paused"}
            </button>
          )}
        </div>

        {/* Live 3D Rolling Telemetry HUD (θ, s, Centre Height, Tracing Point Height) */}
        {rollingAnimMeta && (
          <div
            ref={rollingTelemetryRef}
            className="hidden sm:block absolute bottom-2 right-2 px-2 py-1 rounded-md bg-white/95 border border-[#E2E8F0] text-[9.5px] font-mono text-[#0F172A] shadow-sm pointer-events-none"
          >
            Initializing 3D no-slip kinematics...
          </div>
        )}
      </div>
    );
  })
);
