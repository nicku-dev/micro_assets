import { ModulePlaceholder } from "@/components/module-placeholder";

export default function AssetsPage() {
  return (
    <ModulePlaceholder
      title="Asset Library"
      phase="Phase 7"
      description="Browse versioned source files, renders, previews, approved exports, QC reports, and metadata."
      plannedCapabilities={[
        "Search, filter by workflow state, and paginate across all assets",
        "Inspect per-version disk files, QC reports, metadata drafts, and review history",
        "Export approved versions for manual marketplace upload",
      ]}
    />
  );
}

