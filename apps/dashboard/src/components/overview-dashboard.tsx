"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clapperboard,
  Clock,
  Lightbulb,
  Loader2,
  RefreshCw,
  Sparkles,
  Upload,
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
  API_BASE_URL,
  fetchDashboardOverview,
  fetchHealth,
  type DashboardOverviewResponse,
  type HealthResponse,
} from "@/lib/api";

export function OverviewDashboard() {
  const [overview, setOverview] = useState<DashboardOverviewResponse | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [overviewData, healthData] = await Promise.all([
        fetchDashboardOverview(15),
        fetchHealth(),
      ]);
      setOverview(overviewData);
      setHealth(healthData);
    } catch (err) {
      setOverview(null);
      setHealth(null);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to the local Microstock Engine API."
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

  const stats = overview?.stats;

  const kpiCards = [
    {
      title: "Total Ideas",
      value: stats?.total_ideas ?? 0,
      description: "All ideas recorded in SQLite",
      icon: Lightbulb,
      href: "/ideas",
    },
    {
      title: "Selected Ideas",
      value: stats?.selected_ideas ?? 0,
      description: "Approved for creative briefs",
      icon: Sparkles,
      href: "/ideas",
    },
    {
      title: "Production Jobs",
      value: stats?.production_jobs ?? 0,
      description: "Total queued & historical jobs",
      icon: Clapperboard,
      href: "/production",
    },
    {
      title: "Currently Rendering",
      value: stats?.jobs_rendering ?? 0,
      description: "Active jobs in progress",
      icon: Loader2,
      href: "/production",
    },
    {
      title: "QC Failures",
      value: stats?.qc_failures ?? 0,
      description: "Failed technical FFprobe checks",
      icon: AlertTriangle,
      href: "/review",
    },
    {
      title: "Waiting for Review",
      value: stats?.assets_waiting_review ?? 0,
      description: "Passed QC, awaiting decision",
      icon: Clock,
      href: "/review",
    },
    {
      title: "Approved Assets",
      value: stats?.approved_assets ?? 0,
      description: "Human-approved asset versions",
      icon: CheckCircle2,
      href: "/assets",
    },
    {
      title: "Ready to Upload",
      value: stats?.ready_to_upload_assets ?? 0,
      description: "Prepared for manual submission",
      icon: Upload,
      href: "/marketplace",
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Production Overview
          </h2>
          <p className="text-sm text-muted-foreground">
            Live statistics directly from local SQLite database. Manual review
            and marketplace upload remain required.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void loadData()}
          disabled={loading}
          className="gap-2"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          {loading ? "Refreshing..." : "Refresh"}
        </Button>
      </div>

      {/* Error State */}
      {error ? (
        <Card className="border-destructive/50">
          <CardHeader>
            <CardTitle className="text-base text-destructive">
              Unable to load live dashboard data
            </CardTitle>
            <CardDescription>
              API endpoint: <code className="font-mono">{API_BASE_URL}</code>
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-sm text-muted-foreground">
            <p>{error}</p>
            <p>
              Ensure the FastAPI backend is running via{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">
                F5 → Microstock Engine: Full-Stack (API + Dashboard)
              </code>{" "}
              or{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">
                uvicorn app.main:app --app-dir apps/api --reload
              </code>
              .
            </p>
            <Button size="sm" onClick={() => void loadData()}>
              Retry Connection
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {/* KPI Grid */}
      <section aria-label="Database statistics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpiCards.map((card) => {
          const Icon = card.icon;
          return (
            <Link key={card.title} href={card.href} className="group block">
              <Card className="h-full transition-colors group-hover:border-primary/50">
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardDescription className="text-xs font-medium">
                    {card.title}
                  </CardDescription>
                  <Icon className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  {loading ? (
                    <div className="h-8 w-16 animate-pulse rounded bg-muted" />
                  ) : (
                    <div className="text-3xl font-semibold tabular-nums">
                      {error ? "—" : card.value}
                    </div>
                  )}
                  <p className="mt-1 text-xs text-muted-foreground">
                    {card.description}
                  </p>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </section>

      {/* Bottom Split: Recent Activities + System Health */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="flex items-center gap-2 text-base">
                <Activity className="h-4 w-4" />
                Recent Activities
              </CardTitle>
              <CardDescription>
                Latest audit events recorded in{" "}
                <code className="font-mono text-xs">activity_logs</code>.
              </CardDescription>
            </div>
            {overview ? (
              <Badge variant="outline" className="text-xs">
                {overview.recent_activities.length} events
              </Badge>
            ) : null}
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="space-y-3">
                {[1, 2, 3].map((row) => (
                  <div
                    key={row}
                    className="h-12 w-full animate-pulse rounded-md bg-muted"
                  />
                ))}
              </div>
            ) : error ? (
              <p className="text-sm text-muted-foreground">
                Activity feed unavailable while the backend API is offline.
              </p>
            ) : overview && overview.recent_activities.length > 0 ? (
              <ul className="divide-y">
                {overview.recent_activities.map((item) => (
                  <li
                    key={item.id}
                    className="flex flex-wrap items-start justify-between gap-2 py-3 first:pt-0 last:pb-0"
                  >
                    <div className="min-w-0 space-y-1">
                      <p className="text-sm font-medium leading-snug">
                        {item.summary}
                      </p>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                        <Badge variant="secondary" className="text-[10px]">
                          {item.entity_type}
                        </Badge>
                        <span>{item.action}</span>
                        <span>·</span>
                        <span>by {item.actor}</span>
                      </div>
                    </div>
                    <time className="shrink-0 text-xs text-muted-foreground">
                      {new Date(item.created_at).toLocaleString()}
                    </time>
                  </li>
                ))}
              </ul>
            ) : (
              <div className="flex flex-col items-center justify-center rounded-lg border border-dashed py-10 text-center">
                <Activity className="mb-2 h-6 w-6 text-muted-foreground" />
                <p className="text-sm font-medium">No activity recorded yet</p>
                <p className="mt-1 max-w-sm text-xs text-muted-foreground">
                  Once you add ideas, create briefs, render assets, or log
                  reviews, every action will appear here automatically.
                </p>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">System &amp; Toolchain</CardTitle>
            <CardDescription>
              Live local diagnostics from <code className="font-mono text-xs">/api/health</code>.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            {loading ? (
              <div className="space-y-2">
                <div className="h-6 w-full animate-pulse rounded bg-muted" />
                <div className="h-6 w-3/4 animate-pulse rounded bg-muted" />
              </div>
            ) : health ? (
              <>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">API Status</span>
                  <Badge variant={health.status === "healthy" ? "default" : "destructive"}>
                    {health.status}
                  </Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Database</span>
                  <Badge
                    variant={
                      health.database.status === "connected"
                        ? "default"
                        : "destructive"
                    }
                  >
                    {health.database.status} ({health.database.table_count} tables)
                  </Badge>
                </div>
                <div className="space-y-2 border-t pt-3">
                  <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    Local Binaries
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(health.tools).map(([tool, ready]) => (
                      <Badge
                        key={tool}
                        variant={ready ? "secondary" : "destructive"}
                        className="font-mono text-xs"
                      >
                        {tool}: {ready ? "ok" : "missing"}
                      </Badge>
                    ))}
                  </div>
                </div>
                <p className="border-t pt-3 text-xs text-muted-foreground">
                  Last synced: {new Date(health.timestamp).toLocaleTimeString()}
                </p>
              </>
            ) : (
              <p className="text-xs text-muted-foreground">
                Start the backend API to inspect database and binary availability.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

