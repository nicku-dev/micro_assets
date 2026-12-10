import { ModulePlaceholder } from "@/components/module-placeholder";

export default function ResearchPage() {
  return (
    <ModulePlaceholder
      title="Idea Research"
      phase="Phase 3"
      description="Manual idea capture and provider-independent AI-assisted research reports."
      plannedCapabilities={[
        "Manual entry: idea, niche, visual references, keywords, and notes",
        "AI-assisted niche, motion concept, keyword, and commercial use-case suggestions",
        "Research source & date recording (never represented as verified sales data)",
      ]}
    />
  );
}
