import { ModulePlaceholder } from "@/components/module-placeholder";

export default function BriefsPage() {
  return (
    <ModulePlaceholder
      title="Creative Briefs"
      phase="Phase 3"
      description="Configure visual style, color palette, motion parameters, resolution, FPS, and loop specs."
      plannedCapabilities={[
        "Concept, visual style, color palette, and motion type configuration",
        "Technical targets: duration, resolution, FPS, aspect ratio, loop requirement, output format",
        "Template assignment linked directly to selected ideas",
      ]}
    />
  );
}
