import React from "react";
import { Composition } from "remotion";
import {
  AbstractGradient,
  defaultAbstractGradientProps,
  type AbstractGradientProps,
} from "./compositions/AbstractGradient";
import {
  NeonWireframeWave,
  defaultNeonWireframeWaveProps,
  type NeonWireframeWaveProps,
} from "./compositions/NeonWireframeWave";
import {
  PlexusSilhouette,
  defaultPlexusSilhouetteProps,
  type PlexusSilhouetteProps,
} from "./compositions/PlexusSilhouette";

function resolveMetadata(props: Record<string, unknown>) {
  const width =
    typeof props.width === "number" && props.width >= 320 ? props.width : 1920;
  const height =
    typeof props.height === "number" && props.height >= 240 ? props.height : 1080;
  const fps = typeof props.fps === "number" && props.fps >= 12 ? props.fps : 30;
  const durationInFrames =
    typeof props.durationInFrames === "number" && props.durationInFrames >= 1
      ? props.durationInFrames
      : 300;
  return { width, height, fps, durationInFrames };
}

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="AbstractGradient"
        component={AbstractGradient as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultAbstractGradientProps as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) =>
          resolveMetadata(props as unknown as Partial<AbstractGradientProps> as Record<string, unknown>)
        }
      />
      <Composition
        id="NeonWireframeWave"
        component={NeonWireframeWave as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultNeonWireframeWaveProps as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) =>
          resolveMetadata(props as unknown as Partial<NeonWireframeWaveProps> as Record<string, unknown>)
        }
      />
      <Composition
        id="PlexusSilhouette"
        component={PlexusSilhouette as unknown as React.FC<Record<string, unknown>>}
        durationInFrames={300}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultPlexusSilhouetteProps as unknown as Record<string, unknown>}
        calculateMetadata={({ props }) =>
          resolveMetadata(props as unknown as Partial<PlexusSilhouetteProps> as Record<string, unknown>)
        }
      />
    </>
  );
};
