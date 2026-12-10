import { ModulePlaceholder } from "@/components/module-placeholder";

export default function TemplatesPage() {
  return (
    <ModulePlaceholder
      title="Template Library"
      phase="Phase 4"
      description="Manage reusable Remotion and procedural motion templates."
      plannedCapabilities={[
        "First original Remotion abstract gradient motion template",
        "Editable default parameters and schema inspection",
        "Template activation status and engine metadata",
      ]}
    />
  );
}

