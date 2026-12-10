import { ModulePlaceholder } from "@/components/module-placeholder";

export default function AnalyticsPage() {
  return (
    <ModulePlaceholder
      title="Analytics"
      phase="Phase 7"
      description="Real production metrics, approval/QC rates, and manually entered sales & revenue."
      plannedCapabilities={[
        "Assets produced, approval rate, QC failure rate, and uploaded counts from SQLite",
        "Manual sales and revenue entry per marketplace account",
        "Marketplace performance breakdown without simulated or unverified sales data",
      ]}
    />
  );
}

