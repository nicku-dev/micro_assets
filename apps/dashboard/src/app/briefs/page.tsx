import { Suspense } from "react";
import { CreativeBriefsWorkspace } from "@/components/creative-briefs";

export default function BriefsPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <div className="h-8 w-48 animate-pulse rounded bg-muted" />
          <div className="h-64 animate-pulse rounded-lg bg-muted" />
        </div>
      }
    >
      <CreativeBriefsWorkspace />
    </Suspense>
  );
}
