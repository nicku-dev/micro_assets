"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  BarChart3,
  CheckCircle2,
  Clock,
  Download,
  RefreshCw,
  Send,
  TrendingUp,
  XCircle,
} from "lucide-react";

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
  fetchMarketplaceAnalyticsOverview,
  fetchMarketplaceComparison,
  type MarketplaceAnalyticsOverview,
  type MarketplaceComparisonItem,
} from "@/lib/api";

function formatRevenueMap(rev: Record<string, string>): string {
  const entries = Object.entries(rev);
  if (entries.length === 0) return "0.00";
  return entries.map(([curr, amt]) => `${curr} ${amt}`).join(" · ");
}

export function MarketplaceOverviewWorkspace() {
  const [overview, setOverview] = useState<MarketplaceAnalyticsOverview | null>(null);
  const [comparisons, setComparisons] = useState<MarketplaceComparisonItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, cmp] = await Promise.all([
        fetchMarketplaceAnalyticsOverview(),
        fetchMarketplaceComparison(),
      ]);
      setOverview(ov);
      setComparisons(cmp.items);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load marketplace overview."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadData();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadData]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Marketplace Operations
          </h2>
          <p className="text-sm text-muted-foreground">
            Manual submission &amp; performance tracking for Adobe Stock and Pond5.
            No automated uploads or scraping.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => void loadData()}
            disabled={loading}
            className="gap-1.5"
          >
            <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Link
            href="/marketplace/submissions"
            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Send className="h-4 w-4" />
            Manage Submissions
          </Link>
        </div>
      </div>

      {/* Manual Data Disclaimer */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-muted/40 px-4 py-2.5 text-xs">
        <span className="text-muted-foreground">
          {overview?.data_disclaimer ??
            "All marketplace statuses, downloads, and revenue figures are manually entered local records and not verified by Adobe Stock or Pond5."}
        </span>
        <Badge variant="outline">Manual Data Only</Badge>
      </div>

      {error ? (
        <Card className="border-destructive/50">
          <CardContent className="flex flex-wrap items-center justify-between gap-3 py-4 text-sm text-destructive">
            <span className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4" />
              {error}
            </span>
            <Button size="sm" variant="outline" onClick={() => void loadData()}>
              Retry
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {/* Top KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">Total Submissions</CardDescription>
            <Send className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-12 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {overview?.total_submissions ?? 0}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">In Review</CardDescription>
            <Clock className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-12 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {(overview?.submitted_submissions ?? 0) +
                  (overview?.in_review_submissions ?? 0)}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">Accepted</CardDescription>
            <CheckCircle2 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-12 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {overview?.accepted_submissions ?? 0}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">Rejected</CardDescription>
            <XCircle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-12 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {overview?.rejected_submissions ?? 0}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">Total Downloads</CardDescription>
            <Download className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-12 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-2xl font-semibold tabular-nums">
                {overview?.total_downloads ?? 0}
              </p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardDescription className="text-xs">Manual Revenue</CardDescription>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="h-8 w-20 animate-pulse rounded bg-muted" />
            ) : (
              <p className="text-lg font-semibold tabular-nums">
                {overview ? formatRevenueMap(overview.revenue_by_currency) : "0.00"}
              </p>
            )}
            <p className="mt-0.5 text-[11px] text-muted-foreground">
              Separated by currency
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Adobe Stock vs Pond5 Comparison */}
      <div className="grid gap-6 md:grid-cols-2">
        {comparisons.map((mp) => (
          <Card key={mp.marketplace}>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle className="text-base">
                  {mp.marketplace === "ADOBE_STOCK" ? "Adobe Stock" : "Pond5"}
                </CardTitle>
                <CardDescription>
                  Independent submission &amp; manual performance summary
                </CardDescription>
              </div>
              <Badge variant="outline">{mp.marketplace}</Badge>
            </CardHeader>
            <CardContent className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">Submissions</p>
                <p className="text-lg font-semibold tabular-nums">
                  {mp.total_submissions}
                </p>
              </div>
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">In Review</p>
                <p className="text-lg font-semibold tabular-nums">
                  {mp.in_review_submissions}
                </p>
              </div>
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">Accepted / Rejected</p>
                <p className="text-lg font-semibold tabular-nums">
                  {mp.accepted_submissions} / {mp.rejected_submissions}
                </p>
              </div>
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">Acceptance Rate</p>
                <p className="text-lg font-semibold tabular-nums">
                  {mp.acceptance_rate_percent !== null
                    ? `${mp.acceptance_rate_percent}%`
                    : "—"}
                </p>
              </div>
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">Downloads</p>
                <p className="text-lg font-semibold tabular-nums">
                  {mp.total_downloads}
                </p>
              </div>
              <div className="rounded-md border p-2.5">
                <p className="text-xs text-muted-foreground">Revenue (Manual)</p>
                <p className="text-sm font-semibold tabular-nums">
                  {formatRevenueMap(mp.revenue_by_currency)}
                </p>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Quick Navigation Cards */}
      <div className="grid gap-4 md:grid-cols-3">
        <Link href="/marketplace/submissions" className="block">
          <Card className="h-full transition-colors hover:border-primary/50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Send className="h-4 w-4" />
                Submission Manager
              </CardTitle>
              <CardDescription>
                Create submissions from approved versions, mark submitted, record
                acceptances or categorized rejections.
              </CardDescription>
            </CardHeader>
          </Card>
        </Link>
        <Link href="/marketplace/performance" className="block">
          <Card className="h-full transition-colors hover:border-primary/50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <TrendingUp className="h-4 w-4" />
                Performance Tracker
              </CardTitle>
              <CardDescription>
                Manually log downloads, revenue, and currency by reporting period
                without overwriting historical records.
              </CardDescription>
            </CardHeader>
          </Card>
        </Link>
        <Link href="/marketplace/analytics" className="block">
          <Card className="h-full transition-colors hover:border-primary/50">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <BarChart3 className="h-4 w-4" />
                Marketplace Analytics
              </CardTitle>
              <CardDescription>
                Compare Adobe Stock vs Pond5, inspect period trends, top categories,
                and rejection distributions.
              </CardDescription>
            </CardHeader>
          </Card>
        </Link>
      </div>
    </div>
  );
}

