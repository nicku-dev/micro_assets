import { ModulePlaceholder } from "@/components/module-placeholder";

export default function ReviewPage() {
  return (
    <ModulePlaceholder
      title="Review Center"
      phase="Phase 6"
      description="Human creative director review for rendered asset versions that passed technical QC."
      plannedCapabilities={[
        "Large video preview alongside Creative Brief, Technical QC report, and Metadata draft",
        "Approve, Reject, or Request Revision (notes required for reject/revision)",
        "Strict state machine enforcement and complete version history",
      ]}
    />
  );
}

