import { Suspense } from "react";
import { ProductionQueueWorkspace } from "@/components/production-queue";

export default function ProductionPage() {
  return (
    <Suspense
      fallback={
        <div className="space-y-4">
          <div className="h-8 w-48 animate-pulse rounded bg-muted" />
          <div className="h-64 animate-pulse rounded-lg bg-muted" />
        </div>
      }
    >
      <ProductionQueueWorkspace />
    </Suspense>
  );
}
