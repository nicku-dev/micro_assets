"use client";

import { useCallback, useEffect, useState } from "react";
import { AlertCircle, BarChart3, RefreshCw } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  fetchCategoryAnalytics,
  fetchMarketplaceAnalyticsOverview,
  fetchMarketplaceComparison,
  fetchRejectionAnalytics,
  type CategoryPerformanceItem,
  type MarketplaceAnalyticsOverview,
  type MarketplaceComparisonItem,
  type RejectionAnalyticsResponse,
} from "@/lib/api";

function formatRev(rev: Record<string, string>): string {
  const entries = Object.entries(rev);
  if (entries.length === 0) return "0.00";
  return entries.map(([c, v]) => `${c} ${v}`).join(" · ");
}

export function MarketplaceAnalyticsWorkspace() {
  const [overview, setOverview] = useState<MarketplaceAnalyticsOverview | null>(null);
  const [marketplaces, setMarketplaces] = useState<MarketplaceComparisonItem[]>([]);
  const [categories, setCategories] = useState<CategoryPerformanceItem[]>([]);
  const [rejections, setRejections] = useState<RejectionAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, mp, cat, rej] = await Promise.all([
        fetchMarketplaceAnalyticsOverview(),
        fetchMarketplaceComparison(),
        fetchCategoryAnalytics(),
        fetchRejectionAnalytics(),
      ]);
      setOverview(ov);
      setMarketplaces(mp.items);
      setCategories(cat.items);
      setRejections(rej);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadAll();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadAll]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Marketplace Analytics
          </h2>
          <p className="text-sm text-muted-foreground">
            Computed directly from local SQLite submission and manual performance
            records. Currencies are never merged without conversion.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void loadAll()}
          disabled={loading}
          className="gap-1.5"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-muted/40 px-4 py-2.5 text-xs">
        <span className="text-muted-foreground">
          {overview?.data_disclaimer ??
            "All metrics are derived from manual local entries and are not verified by external marketplaces."}
        </span>
        <Badge variant="outline">Manual Records</Badge>
      </div>

      {error ? (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-48 animate-pulse rounded-lg bg-muted" />
          <div className="h-48 animate-pulse rounded-lg bg-muted" />
        </div>
      ) : (
        <>
          {/* Rates & Totals */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="text-xs">Acceptance Rate</CardDescription>
                <CardTitle className="text-2xl tabular-nums">
                  {overview?.acceptance_rate_percent !== null &&
                  overview?.acceptance_rate_percent !== undefined
                    ? `${overview.acceptance_rate_percent}%`
                    : "—"}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                {overview?.accepted_submissions ?? 0} accepted of{" "}
                {(overview?.accepted_submissions ?? 0) +
                  (overview?.rejected_submissions ?? 0)}{" "}
                decided
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="text-xs">Rejection Rate</CardDescription>
                <CardTitle className="text-2xl tabular-nums">
                  {overview?.rejection_rate_percent !== null &&
                  overview?.rejection_rate_percent !== undefined
                    ? `${overview.rejection_rate_percent}%`
                    : "—"}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                {overview?.rejected_submissions ?? 0} rejected
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="text-xs">Total Downloads</CardDescription>
                <CardTitle className="text-2xl tabular-nums">
                  {overview?.total_downloads ?? 0}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Across all manual periods
              </CardContent>
            </Card>
            <Card>
              <CardHeader className="pb-2">
                <CardDescription className="text-xs">
                  Revenue by Currency
                </CardDescription>
                <CardTitle className="text-lg font-mono">
                  {overview ? formatRev(overview.revenue_by_currency) : "0.00"}
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground">
                Separate totals per ISO currency
              </CardContent>
            </Card>
          </div>

          {/* Trends by Period & Marketplace Comparison */}
          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <BarChart3 className="h-4 w-4" />
                  Downloads &amp; Revenue Over Time
                </CardTitle>
                <CardDescription>Grouped by reporting period</CardDescription>
              </CardHeader>
              <CardContent>
                {overview && overview.trends_by_period.length > 0 ? (
                  <div className="space-y-2 text-sm">
                    {overview.trends_by_period.map((pt) => (
                      <div
                        key={pt.reporting_period}
                        className="flex flex-wrap items-center justify-between gap-2 rounded border px-3 py-2"
                      >
                        <span className="font-mono font-medium">
                          {pt.reporting_period}
                        </span>
                        <div className="flex items-center gap-3 font-mono text-xs">
                          <span>{pt.downloads} downloads</span>
                          <Badge variant="secondary">
                            {formatRev(pt.revenue_by_currency)}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No reporting periods recorded yet.
                  </p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  Adobe Stock vs Pond5 Comparison
                </CardTitle>
                <CardDescription>Side-by-side manual performance</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {marketplaces.map((mp) => (
                  <div key={mp.marketplace} className="rounded border p-3 space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">
                        {mp.marketplace === "ADOBE_STOCK" ? "Adobe Stock" : "Pond5"}
                      </span>
                      <Badge variant="outline" className="font-mono text-xs">
                        {formatRev(mp.revenue_by_currency)}
                      </Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Submissions: {mp.total_submissions} · Accepted:{" "}
                      {mp.accepted_submissions} ({mp.acceptance_rate_percent ?? "—"}%) ·
                      Rejected: {mp.rejected_submissions} · Downloads:{" "}
                      {mp.total_downloads}
                    </p>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>

          {/* Categories, Top Assets, Rejection Distribution */}
          <div className="grid gap-6 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Top Asset Categories</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {categories.length === 0 ? (
                  <p className="text-muted-foreground">No category data yet.</p>
                ) : (
                  categories.map((c) => (
                    <div
                      key={c.category}
                      className="flex items-center justify-between rounded border px-2.5 py-2"
                    >
                      <div>
                        <p className="font-medium">{c.category}</p>
                        <p className="text-muted-foreground">
                          {c.accepted_submissions}/{c.submissions} accepted
                        </p>
                      </div>
                      <div className="text-right font-mono">
                        <p>{c.downloads} dl</p>
                        <p className="text-muted-foreground">
                          {formatRev(c.revenue_by_currency)}
                        </p>
                      </div>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Most Downloaded Assets</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {overview && overview.top_assets.length > 0 ? (
                  overview.top_assets.map((a) => (
                    <div
                      key={a.asset_id}
                      className="flex items-center justify-between rounded border px-2.5 py-2"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium">{a.asset_title}</p>
                        <p className="text-muted-foreground">{a.asset_category}</p>
                      </div>
                      <div className="shrink-0 text-right font-mono">
                        <p>{a.downloads} dl</p>
                        <p className="text-muted-foreground">
                          {formatRev(a.revenue_by_currency)}
                        </p>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-muted-foreground">No downloads logged yet.</p>
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  Rejection Category Distribution
                </CardTitle>
                <CardDescription>
                  Total rejections: {rejections?.total_rejections ?? 0}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-2.5 text-xs">
                {rejections && rejections.by_category.length > 0 ? (
                  rejections.by_category.map((r) => (
                    <div key={r.category} className="space-y-1">
                      <div className="flex justify-between font-mono">
                        <span>{r.category}</span>
                        <span>
                          {r.count} ({r.percentage}%)
                        </span>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                        <div
                          className="h-full bg-destructive"
                          style={{ width: `${Math.min(100, r.percentage)}%` }}
                        />
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-muted-foreground">No rejections recorded.</p>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}

