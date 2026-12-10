import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import {
  buildPlexusMesh,
  getSilhouettePolygons,
  seededRand,
  type SilhouetteKey,
} from "./plexusShapes";

export interface PlexusSilhouetteProps {
  // Silhouette & Layout
  silhouette: SilhouetteKey;
  customPolygon: string;
  scale: number;
  offsetX: number;
  offsetY: number;

  // Color & Appearance
  backgroundColor: string;
  lineColor: string;
  facetColor: string;
  nodeColor: string;
  ambientGlowColor: string;
  facetOpacity: number;
  lineOpacity: number;
  lineThickness: number;
  nodeSize: number;
  glowIntensity: number;

  // Plexus Geometry & Particles
  meshDensity: number;
  particleShards: number;
  displaceAmplitude: number;

  // Motion
  animationSpeed: number;
  loopMode: boolean;
  seed: number;

  // Optional Text Overlay (empty by default for clean stock negative space)
  overlayText: string;
  textColor: string;
  textSize: number;
  textPosition: "behind" | "bottom" | "right";

  // Output metadata
  width?: number;
  height?: number;
  fps?: number;
  durationInFrames?: number;
}

export const defaultPlexusSilhouetteProps: PlexusSilhouetteProps = {
  silhouette: "stag_head",
  customPolygon: "",
  scale: 0.78,
  offsetX: 0,
  offsetY: 0,

  backgroundColor: "#040B1C",
  lineColor: "#7DD3FC",
  facetColor: "#38BDF8",
  nodeColor: "#E0F2FE",
  ambientGlowColor: "#0284C7",
  facetOpacity: 0.16,
  lineOpacity: 0.78,
  lineThickness: 1.25,
  nodeSize: 2.6,
  glowIntensity: 0.65,

  meshDensity: 60,
  particleShards: 18,
  displaceAmplitude: 4.5,

  animationSpeed: 1,
  loopMode: true,
  seed: 2027,

  overlayText: "",
  textColor: "#38BDF8",
  textSize: 180,
  textPosition: "behind",
};

export const PlexusSilhouette: React.FC<PlexusSilhouetteProps> = (rawProps) => {
  const props = { ...defaultPlexusSilhouetteProps, ...rawProps };
  const frame = useCurrentFrame();
  const { width, height, fps, durationInFrames } = useVideoConfig();

  const theta = useMemo(() => {
    if (props.loopMode) {
      const cycles = Math.max(1, Math.round(props.animationSpeed));
      return (2 * Math.PI * frame * cycles) / Math.max(1, durationInFrames);
    }
    return (frame / Math.max(1, fps)) * props.animationSpeed * 1.2;
  }, [frame, durationInFrames, fps, props.animationSpeed, props.loopMode]);

  // Build base triangulated mesh once per silhouette/density/seed
  const mesh = useMemo(() => {
    const polys = getSilhouettePolygons(props.silhouette, props.customPolygon);
    return buildPlexusMesh(polys, props.meshDensity, props.seed);
  }, [props.silhouette, props.customPolygon, props.meshDensity, props.seed]);

  // Map normalized [0..1] silhouette coordinates onto canvas with aspect-preserving square box
  const boxSize = Math.min(width, height) * Math.max(0.25, Math.min(1.4, props.scale));
  const originX = width * 0.5 - boxSize * 0.5 + props.offsetX * width * 0.35;
  const originY = height * 0.5 - boxSize * 0.5 + props.offsetY * height * 0.35;

  // Deterministic breathing/wave displacement of every vertex
  const animatedPoints = useMemo(() => {
    const amp = Math.max(0, Math.min(25, props.displaceAmplitude)) * (width / 1920);
    return mesh.points.map((pt, idx) => {
      const p1 = seededRand(props.seed, idx * 3 + 10) * Math.PI * 2;
      const p2 = seededRand(props.seed, idx * 3 + 11) * Math.PI * 2;
      const dx = Math.cos(theta + p1 + pt.y * 4.5) * amp;
      const dy = Math.sin(theta + p2 + pt.x * 4.5) * amp;
      return {
        x: originX + pt.x * boxSize + dx,
        y: originY + pt.y * boxSize + dy,
      };
    });
  }, [
    boxSize,
    mesh.points,
    originX,
    originY,
    props.displaceAmplitude,
    props.seed,
    theta,
    width,
  ]);

  // Trailing / floating triangular shards (like disintegrating low-poly fragments)
  const shards = useMemo(() => {
    const count = Math.max(0, Math.min(48, Math.round(props.particleShards)));
    const items: Array<{
      polyStr: string;
      pts: Array<{ x: number; y: number }>;
      opacity: number;
    }> = [];

    for (let i = 0; i < count; i++) {
      const baseAngle = seededRand(props.seed, 900 + i * 5) * Math.PI * 2;
      // Bias slightly toward left/trailing side for leaping_deer, radial for others
      const bx =
        props.silhouette === "leaping_deer"
          ? originX + boxSize * (0.04 + seededRand(props.seed, 901 + i * 5) * 0.28)
          : originX + seededRand(props.seed, 901 + i * 5) * boxSize * 1.25 - boxSize * 0.12;
      const by =
        originY +
        (0.12 + seededRand(props.seed, 902 + i * 5) * 0.78) * boxSize;

      const orbitR = (10 + seededRand(props.seed, 903 + i * 5) * 20) * (width / 1920);
      const cx = bx + Math.cos(theta + baseAngle) * orbitR;
      const cy = by + Math.sin(theta + baseAngle) * orbitR * 0.7;

      const size = (10 + seededRand(props.seed, 904 + i * 5) * 24) * (width / 1920);
      const rot = baseAngle + Math.sin(theta + i) * 0.35;

      const triPts = [0, 1, 2].map((k) => {
        const a = rot + (k * Math.PI * 2) / 3 + seededRand(props.seed, 950 + i * 3 + k) * 0.6;
        return {
          x: cx + Math.cos(a) * size,
          y: cy + Math.sin(a) * size,
        };
      });

      const opacity = 0.28 + 0.42 * (0.5 + 0.5 * Math.sin(theta + baseAngle));
      items.push({
        polyStr: triPts.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" "),
        pts: triPts,
        opacity,
      });
    }
    return items;
  }, [
    boxSize,
    originX,
    originY,
    props.particleShards,
    props.seed,
    props.silhouette,
    theta,
    width,
  ]);

  const glowStd = Math.max(0, Math.min(14, props.glowIntensity * 7.0));
  const scaledStroke = Math.max(0.4, props.lineThickness) * (width / 1920);
  const scaledNodeR = Math.max(0.8, props.nodeSize) * (width / 1920);
  const haloCx = ((originX + boxSize * 0.48) / width) * 100 + 2 * Math.cos(theta);
  const haloCy = ((originY + boxSize * 0.42) / height) * 100 + 2 * Math.sin(theta);

  const hasText = Boolean(props.overlayText && props.overlayText.trim().length > 0);
  const textStyle = useMemo((): React.CSSProperties => {
    const scaledSize = Math.max(24, props.textSize) * (width / 1920);
    const base: React.CSSProperties = {
      position: "absolute",
      fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
      fontWeight: 800,
      letterSpacing: "0.14em",
      color: props.textColor,
      fontSize: `${scaledSize}px`,
      lineHeight: 1,
      userSelect: "none",
      whiteSpace: "nowrap",
    };
    if (props.textPosition === "bottom") {
      return {
        ...base,
        left: "50%",
        bottom: `${height * 0.08}px`,
        transform: "translateX(-50%)",
        opacity: 0.9,
      };
    }
    if (props.textPosition === "right") {
      return {
        ...base,
        right: `${width * 0.08}px`,
        top: "50%",
        transform: "translateY(-50%)",
        opacity: 0.9,
      };
    }
    // "behind": centered large atmospheric typography behind the plexus silhouette
    return {
      ...base,
      left: "50%",
      top: "56%",
      transform: "translate(-50%, -50%)",
      opacity: 0.42,
    };
  }, [height, props.textColor, props.textPosition, props.textSize, width]);

  return (
    <AbsoluteFill
      style={{
        backgroundColor: props.backgroundColor,
        backgroundImage:
          props.glowIntensity > 0.05
            ? `radial-gradient(circle at ${haloCx.toFixed(1)}% ${haloCy.toFixed(
                1
              )}%, ${props.ambientGlowColor}44 0%, ${props.ambientGlowColor}14 36%, transparent 72%)`
            : undefined,
      }}
    >
      {/* Optional Typography Behind Silhouette */}
      {hasText && props.textPosition === "behind" ? (
        <div style={textStyle}>{props.overlayText.trim()}</div>
      ) : null}

      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{ display: "block", position: "relative" }}
      >
        <defs>
          {glowStd > 0.15 ? (
            <filter id="plexus-glow" x="-20%" y="-20%" width="140%" height="140%">
              <feGaussianBlur stdDeviation={glowStd} result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          ) : null}
        </defs>

        {/* Trailing / Floating Particle Shards */}
        <g>
          {shards.map((sh, idx) => (
            <g key={`shard-${idx}`} opacity={sh.opacity}>
              <polygon
                points={sh.polyStr}
                fill={props.facetColor}
                fillOpacity={props.facetOpacity * 0.85}
                stroke={props.lineColor}
                strokeOpacity={props.lineOpacity * 0.75}
                strokeWidth={scaledStroke * 0.8}
              />
              {sh.pts.map((p, k) => (
                <circle
                  key={`sp-${k}`}
                  cx={p.x}
                  cy={p.y}
                  r={scaledNodeR * 0.7}
                  fill={props.nodeColor}
                />
              ))}
            </g>
          ))}
        </g>

        {/* Main Plexus Facets */}
        <g>
          {mesh.triangles.map((t, idx) => {
            const pA = animatedPoints[t.a];
            const pB = animatedPoints[t.b];
            const pC = animatedPoints[t.c];
            const shimmer =
              0.55 +
              0.45 *
                Math.sin(theta + seededRand(props.seed, 300 + idx) * Math.PI * 2);
            return (
              <polygon
                key={`tri-${idx}`}
                points={`${pA.x.toFixed(1)},${pA.y.toFixed(1)} ${pB.x.toFixed(
                  1
                )},${pB.y.toFixed(1)} ${pC.x.toFixed(1)},${pC.y.toFixed(1)}`}
                fill={props.facetColor}
                fillOpacity={props.facetOpacity * shimmer}
              />
            );
          })}
        </g>

        {/* Wireframe Edges */}
        <g
          stroke={props.lineColor}
          strokeOpacity={props.lineOpacity}
          strokeWidth={scaledStroke}
          strokeLinecap="round"
          filter={glowStd > 0.15 ? "url(#plexus-glow)" : undefined}
        >
          {mesh.edges.map(([u, v], idx) => {
            const pA = animatedPoints[u];
            const pB = animatedPoints[v];
            return (
              <line
                key={`edge-${idx}`}
                x1={pA.x.toFixed(1)}
                y1={pA.y.toFixed(1)}
                x2={pB.x.toFixed(1)}
                y2={pB.y.toFixed(1)}
              />
            );
          })}
        </g>

        {/* Glowing Vertex Nodes */}
        <g
          fill={props.nodeColor}
          filter={glowStd > 0.15 ? "url(#plexus-glow)" : undefined}
        >
          {animatedPoints.map((pt, idx) => {
            const pulse =
              0.72 +
              0.38 *
                Math.sin(theta + seededRand(props.seed, 600 + idx) * Math.PI * 2);
            return (
              <circle
                key={`node-${idx}`}
                cx={pt.x.toFixed(1)}
                cy={pt.y.toFixed(1)}
                r={(scaledNodeR * pulse).toFixed(2)}
                opacity={0.75 + 0.25 * pulse}
              />
            );
          })}
        </g>
      </svg>

      {/* Optional Typography Foreground (bottom / right) */}
      {hasText && props.textPosition !== "behind" ? (
        <div style={textStyle}>{props.overlayText.trim()}</div>
      ) : null}
    </AbsoluteFill>
  );
};
