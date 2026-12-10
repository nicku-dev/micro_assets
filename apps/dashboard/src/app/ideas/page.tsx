import { ModulePlaceholder } from "@/components/module-placeholder";

export default function IdeasPage() {
  return (
    <ModulePlaceholder
      title="Idea Library"
      phase="Phase 3"
      description="Filter, prioritize, and select researched motion concepts for production."
      plannedCapabilities={[
        "Search, status filter, category, niche, priority, and pagination",
        "Keyword association and research note inspection",
        "Selection decision workflow transitioning ideas toward Creative Briefs",
      ]}
    />
  );
}
