import { ModulePlaceholder } from "@/components/module-placeholder";

export default function MarketplacePage() {
  return (
    <ModulePlaceholder
      title="Marketplace Manager"
      phase="Phase 7"
      description="Manual upload tracking for Adobe Stock and Pond5 (no automated uploads)."
      plannedCapabilities={[
        "Track marketplace accounts, upload dates, external reference IDs, and submission statuses",
        "Record acceptance/rejection outcomes and manual reviewer notes",
        "Restrict upload tracking strictly to approved asset versions",
      ]}
    />
  );
}

