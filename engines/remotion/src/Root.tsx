import React from "react";
import { Composition } from "remotion";
import {
  AbstractGradient,
  defaultAbstractGradientProps,
  type AbstractGradientProps,
} from "./compositions/AbstractGradient";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="AbstractGradient"
      component={AbstractGradient as unknown as React.FC<Record<string, unknown>>}
      durationInFrames={300}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={defaultAbstractGradientProps as unknown as Record<string, unknown>}
      calculateMetadata={({ props }) => {
        const p = props as unknown as Partial<AbstractGradientProps>;
        return {
          width: typeof p.width === "number" && p.width >= 320 ? p.width : 1920,
          height: typeof p.height === "number" && p.height >= 240 ? p.height : 1080,
          fps: typeof p.fps === "number" && p.fps >= 12 ? p.fps : 30,
          durationInFrames:
            typeof p.durationInFrames === "number" && p.durationInFrames >= 1
              ? p.durationInFrames
              : 300,
        };
      }}
    />
  );
};

