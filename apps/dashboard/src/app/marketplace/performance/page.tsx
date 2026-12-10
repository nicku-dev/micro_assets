import { Suspense } from "react";
import { MarketplacePerformanceWorkspace } from "@/components/marketplace-performance";

export default function MarketplacePerformancePage() {
  return (
    <Suspense fallback={<div className="h-96 animate-pulse rounded-lg bg-muted" />}>
      <MarketplacePerformanceWorkspace />
    </Suspense>
  );
}

