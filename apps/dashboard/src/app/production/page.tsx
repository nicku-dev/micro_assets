import { ModulePlaceholder } from "@/components/module-placeholder";

export default function ProductionPage() {
  return (
    <ModulePlaceholder
      title="Production Queue"
      phase="Phase 4"
      description="Create, monitor, cancel, and retry persistent database-backed render jobs."
      plannedCapabilities={[
        "Create production jobs from creative briefs and templates",
        "Live render progress tracking from Python background worker",
        "Cancel running jobs, retry failed jobs, and inspect preserved render logs",
      ]}
    />
  );
}

