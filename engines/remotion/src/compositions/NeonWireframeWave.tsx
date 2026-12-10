import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

export interface NeonWireframeWaveProps {
  // Color & Appearance
  backgroundColor: string;
  primaryMeshColor: string;
  secondaryMeshColor: string;
  accentColor: string;
  glowIntensity: number;
  lineOpacity: number;
  lineThickness: number;

  // Wave Geometry
  waveAmplitude: number;
  waveFrequency: number;
  waveDensity: number;
  waveLayers: number;
  horizontalSpread: number;
  verticalPosition: number;

  // Motion
  animationSpeed: number;
  wavePhase: number;
  motionComplexity: number;
  loopMode: boolean;
  seed: number;

  // Output metadata overrides
  width?: number;
  height?: number;
  fps?: number;
  durationInFrames?: number;
}

export const defaultNeonWireframeWaveProps: NeonWireframeWaveProps = {
  backgroundColor: "#050816",
  primaryMeshColor: "#FF2E93",
  secondaryMeshColor: "#8B5CF6",
  accentColor: "#22D3EE",
  glowIntensity: 0.55,
  lineOpacity: 0.78,
  lineThickness: 1.5,

  waveAmplitude: 82,
  waveFrequency: 2.2,
  waveDensity: 26,
  waveLayers: 3,
  horizontalSpread: 1.35,
  verticalPosition: 0.62,

  animationSpeed: 1,
  wavePhase: 0,
  motionComplexity: 2,
  loopMode: true,
  seed: 108,
};

function seededUnit(seed: number, salt: number): number {
  const x = Math.sin(seed * 12.9898 + salt * 78.233) * 43758.5453123;
  return x - Math.floor(x);
}

/**
 * Compute deterministic 3D wave height at normalized mesh coordinates (u, v).
 * When loopMode is true, theta = 2*pi*(frame/durationInFrames)*integerCycles
 * so frame 0 and frame durationInFrames are mathematically identical.
 */
export function computeWaveElevation(
  u: number,
  v: number,
  theta: number,
  layerIndex: number,
  props: {
    waveAmplitude: number;
    waveFrequency: number;
    motionComplexity: number;
    seed: number;
  }
): number {
  const { waveAmplitude, waveFrequency, motionComplexity, seed } = props;
  const phase1 = seededUnit(seed, layerIndex * 11 + 1) * Math.PI * 2;
  const phase2 = seededUnit(seed, layerIndex * 11 + 2) * Math.PI * 2;
  const phase3 = seededUnit(seed, layerIndex * 11 + 3) * Math.PI * 2;

  const freqX = waveFrequency * Math.PI * 1.35;
  const freqZ = waveFrequency * Math.PI * 0.95;

  let y =
    Math.sin(u * freqX + theta + phase1) * 0.52 +
    Math.cos(v * freqZ - theta + phase2) * 0.34;

  if (motionComplexity >= 2) {
    y += Math.sin((u * 0.85 - v * 0.7) * freqX + theta + phase3) * 0.24;
  }
  if (motionComplexity >= 3) {
    y += Math.cos((u * 1.4 + v * 1.1) * freqZ - theta * 2 + phase1) * 0.14;
  }

  // Smooth edge attenuation so mesh never clips abruptly at borders
  const edgeFade = Math.sin(Math.PI * Math.min(1, Math.max(0, (u + 1) * 0.5)));
  return y * waveAmplitude * (0.45 + 0.55 * edgeFade);
}

/**
 * Original Neon Wireframe Wave composition.
 * Deterministic SVG 3D perspective mesh with multi-layer depth, neon magenta/violet/cyan
 * palette, controlled glow, generous negative space, and mathematically periodic looping.
 */
export const NeonWireframeWave: React.FC<NeonWireframeWaveProps> = (rawProps) => {
  const props = { ...defaultNeonWireframeWaveProps, ...rawProps };
  const frame = useCurrentFrame();
  const { width, height, fps, durationInFrames } = useVideoConfig();

  const theta = useMemo(() => {
    if (props.loopMode) {
      const integerCycles = Math.max(1, Math.round(props.animationSpeed));
      return (
        (2 * Math.PI * frame * integerCycles) / Math.max(1, durationInFrames) +
        props.wavePhase
      );
    }
    return (frame / Math.max(1, fps)) * props.animationSpeed * 1.25 + props.wavePhase;
  }, [
    frame,
    durationInFrames,
    fps,
    props.animationSpeed,
    props.loopMode,
    props.wavePhase,
  ]);

  const cols = Math.max(10, Math.min(56, Math.round(props.waveDensity)));
  const rows = Math.max(6, Math.min(28, Math.round(props.waveDensity * 0.52)));
  const layers = Math.max(1, Math.min(5, Math.round(props.waveLayers)));
  const spread = Math.max(0.7, Math.min(2.0, props.horizontalSpread));
  const vPos = Math.max(0.25, Math.min(0.85, props.verticalPosition));
  const glowStd = Math.max(0, Math.min(12, props.glowIntensity * 7.5));
  const baseOpacity = Math.max(0.1, Math.min(1, props.lineOpacity));
  const strokeW = Math.max(0.5, Math.min(4.5, props.lineThickness));

  const layerGeometries = useMemo(() => {
    const fov = width * 0.72;
    const baseHorizonY = height * vPos;
    const worldWidth = width * 0.96 * spread;

    const results: Array<{
      id: number;
      gradId: string;
      opacity: number;
      horizontalPaths: string[];
      verticalPaths: string[];
    }> = [];

    for (let layerIdx = 0; layerIdx < layers; layerIdx++) {
      const depthFrac = layers === 1 ? 0 : layerIdx / (layers - 1);
      const layerYOffset = (layerIdx - (layers - 1) / 2) * (height * 0.045);
      const layerZOffset = layerIdx * 0.22;
      const layerAmp = props.waveAmplitude * (1 - depthFrac * 0.22);

      const grid: Array<Array<{ x: number; y: number }>> = [];

      for (let r = 0; r < rows; r++) {
        const v = r / Math.max(1, rows - 1); // 0 = far, 1 = near
        const z = 1.05 + (1 - v) * 2.15 + layerZOffset;
        const scale = fov / (fov + z * 340);
        const rowPts: Array<{ x: number; y: number }> = [];

        for (let c = 0; c < cols; c++) {
          const u = (c / Math.max(1, cols - 1)) * 2 - 1; // -1..1
          const elev = computeWaveElevation(u, v, theta, layerIdx, {
            waveAmplitude: layerAmp,
            waveFrequency: props.waveFrequency,
            motionComplexity: props.motionComplexity,
            seed: props.seed,
          });

          const worldX = u * worldWidth * 0.52;
          const worldY = (v - 0.5) * height * 0.34 - elev + layerYOffset;

          const sx = width * 0.5 + worldX * scale;
          const sy = baseHorizonY + worldY * scale;
          rowPts.push({ x: sx, y: sy });
        }
        grid.push(rowPts);
      }

      const horizontalPaths: string[] = [];
      for (let r = 0; r < rows; r++) {
        const d = grid[r]
          .map((pt, idx) => `${idx === 0 ? "M" : "L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`)
          .join(" ");
        horizontalPaths.push(d);
      }

      const verticalPaths: string[] = [];
      // Render every column for dense wireframe grid
      for (let c = 0; c < cols; c++) {
        const d = grid
          .map((row, idx) => {
            const pt = row[c];
            return `${idx === 0 ? "M" : "L"}${pt.x.toFixed(1)},${pt.y.toFixed(1)}`;
          })
          .join(" ");
        verticalPaths.push(d);
      }

      results.push({
        id: layerIdx,
        gradId: `nww-grad-${layerIdx}`,
        opacity: baseOpacity * (1 - depthFrac * 0.38),
        horizontalPaths,
        verticalPaths,
      });
    }

    return results;
  }, [
    baseOpacity,
    cols,
    height,
    layers,
    props.motionComplexity,
    props.seed,
    props.waveAmplitude,
    props.waveFrequency,
    rows,
    spread,
    theta,
    vPos,
    width,
  ]);

  const ambientCx = 50 + 8 * Math.cos(theta);
  const ambientCy = Math.round(vPos * 100) + 4 * Math.sin(theta);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: props.backgroundColor,
        backgroundImage: `radial-gradient(ellipse 68% 44% at ${ambientCx.toFixed(
          1
        )}% ${ambientCy.toFixed(1)}%, ${props.secondaryMeshColor}28 0%, ${
          props.primaryMeshColor
        }14 42%, transparent 78%)`,
      }}
    >
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ display: "block" }}
      >
        <defs>
          {glowStd > 0.1 ? (
            <filter id="nww-glow" x="-15%" y="-15%" width="130%" height="130%">
              <feGaussianBlur stdDeviation={glowStd} result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          ) : null}

          {layerGeometries.map((layer) => (
            <linearGradient
              key={layer.gradId}
              id={layer.gradId}
              x1="0%"
              y1="0%"
              x2="100%"
              y2="0%"
            >
              <stop offset="0%" stopColor={props.secondaryMeshColor} stopOpacity="0.35" />
              <stop offset="28%" stopColor={props.primaryMeshColor} stopOpacity="1" />
              <stop offset="68%" stopColor={props.secondaryMeshColor} stopOpacity="0.95" />
              <stop offset="90%" stopColor={props.accentColor} stopOpacity="0.85" />
              <stop offset="100%" stopColor={props.accentColor} stopOpacity="0.25" />
            </linearGradient>
          ))}
        </defs>

        {layerGeometries.map((layer) => (
          <g
            key={layer.id}
            fill="none"
            stroke={`url(#${layer.gradId})`}
            strokeWidth={strokeW * (1 - layer.id * 0.12)}
            strokeLinecap="round"
            strokeLinejoin="round"
            opacity={layer.opacity}
            filter={glowStd > 0.1 && layer.id === 0 ? "url(#nww-glow)" : undefined}
          >
            {layer.verticalPaths.map((d, idx) => (
              <path key={`v-${idx}`} d={d} opacity={0.45} />
            ))}
            {layer.horizontalPaths.map((d, idx) => (
              <path key={`h-${idx}`} d={d} opacity={0.95} />
            ))}
          </g>
        ))}
      </svg>
    </AbsoluteFill>
  );
};

