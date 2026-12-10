import React from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";

export interface AbstractGradientProps {
  colors: string[];
  speed: number;
  seed: number;
  softness: number;
  width?: number;
  height?: number;
  fps?: number;
  durationInFrames?: number;
}

export const defaultAbstractGradientProps: AbstractGradientProps = {
  colors: ["#0F172A", "#14B8A6", "#6366F1", "#38BDF8"],
  speed: 1,
  seed: 42,
  softness: 68,
};

function seededOffset(seed: number, index: number): number {
  const x = Math.sin(seed * 12.9898 + index * 78.233) * 43758.5453;
  return (x - Math.floor(x)) * Math.PI * 2;
}

/**
 * Original seamless-loop abstract gradient motion template.
 * Uses integer harmonic angular phases theta = 2*pi*(frame/durationInFrames)*cycles
 * so frame N wraps smoothly into frame 0 with no jump or duplicate frame.
 */
export const AbstractGradient: React.FC<AbstractGradientProps> = ({
  colors = defaultAbstractGradientProps.colors,
  speed = defaultAbstractGradientProps.speed,
  seed = defaultAbstractGradientProps.seed,
  softness = defaultAbstractGradientProps.softness,
}) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();

  const cycles = Math.max(1, Math.round(speed));
  const theta = (2 * Math.PI * frame * cycles) / Math.max(1, durationInFrames);

  const safeColors =
    colors && colors.length >= 2 ? colors : defaultAbstractGradientProps.colors;
  const baseBg = safeColors[0];
  const accentColors = safeColors.slice(1);

  const lobes = accentColors.map((color, idx) => {
    const phaseA = seededOffset(seed, idx * 2 + 1);
    const phaseB = seededOffset(seed, idx * 2 + 2);
    const freqX = idx % 2 === 0 ? 1 : 2;
    const freqY = idx % 2 === 0 ? 2 : 1;

    const cx = 50 + 28 * Math.cos(theta * freqX + phaseA);
    const cy = 50 + 24 * Math.sin(theta * freqY + phaseB);
    const radius = Math.max(35, Math.min(90, softness + 8 * Math.sin(theta + phaseA)));

    return `radial-gradient(circle at ${cx.toFixed(2)}% ${cy.toFixed(
      2
    )}%, ${color}CC 0%, ${color}33 ${(radius * 0.55).toFixed(1)}%, transparent ${radius.toFixed(
      1
    )}%)`;
  });

  const subtleSweepAngle = 120 + 25 * Math.sin(theta + seededOffset(seed, 99));
  const sweepLayer = `linear-gradient(${subtleSweepAngle.toFixed(
    1
  )}deg, ${baseBg}EE 0%, ${safeColors[safeColors.length - 1]}22 50%, ${baseBg}EE 100%)`;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: baseBg,
        backgroundImage: [...lobes, sweepLayer].join(", "),
      }}
    />
  );
};

