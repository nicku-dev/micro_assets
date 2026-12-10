"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  Play,
  RefreshCw,
  RotateCcw,
  ScrollText,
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
  cancelProductionJob,
  createProductionJob,
  fetchBriefs,
  fetchJobLogs,
  fetchProductionJobs,
  fetchTemplates,
  retryProductionJob,
  type CreativeBriefItem,
  type JobLogResponse,
  type ProductionJobItem,
  type TemplateItem,
} from "@/lib/api";

export function ProductionQueueWorkspace() {
  const searchParams = useSearchParams();
  const initialTemplateId = searchParams.get("templateId") ?? "";

  const [briefs, setBriefs] = useState<CreativeBriefItem[]>([]);
  const [templates, setTemplates] = useState<TemplateItem[]>([]);
  const [jobs, setJobs] = useState<ProductionJobItem[]>([]);
  const [statusFilter, setStatusFilter] = useState("");

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Job Form
  const [briefId, setBriefId] = useState("");
  const [templateId, setTemplateId] = useState(initialTemplateId);
  const [engine, setEngine] = useState<"remotion" | "python_procedural">("remotion");
  const [width, setWidth] = useState(1920);
  const [height, setHeight] = useState(1080);
  const [fps, setFps] = useState(30);
  const [durationSeconds, setDurationSeconds] = useState(10);
  const [speed, setSpeed] = useState(1);
  const [seed, setSeed] = useState(42);
  const [colorsText, setColorsText] = useState("#0F172A, #14B8A6, #6366F1, #38BDF8");

  // Log Viewer
  const [activeLog, setActiveLog] = useState<JobLogResponse | null>(null);
  const [loadingLog, setLoadingLog] = useState(false);

  const loadJobs = useCallback(async () => {
    try {
      const jobData = await fetchProductionJobs({
        status: statusFilter || undefined,
        page: 1,
        page_size: 30,
      });
      setJobs(jobData.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to refresh jobs.");
    }
  }, [statusFilter]);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [briefData, tplData, jobData] = await Promise.all([
        fetchBriefs({ page: 1, page_size: 100 }),
        fetchTemplates({ active_only: true }),
        fetchProductionJobs({ status: statusFilter || undefined, page: 1, page_size: 30 }),
      ]);
      setBriefs(briefData.items);
      setTemplates(tplData);
      setJobs(jobData.items);
      if (!briefId && briefData.items.length > 0) {
        const first = briefData.items[0];
        setBriefId(first.id);
        setWidth(first.width);
        setHeight(first.height);
        setFps(first.fps);
        setDurationSeconds(first.duration_seconds);
        if (first.color_palette.length > 0) {
          setColorsText(first.color_palette.join(", "));
        }
      }
      if (!templateId && tplData.length > 0) {
        setTemplateId(tplData[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load production workspace.");
    } finally {
      setLoading(false);
    }
  }, [briefId, statusFilter, templateId]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadInitial();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadInitial]);

  // Auto-poll every 3s while any job is queued or running
  useEffect(() => {
    const hasActive = jobs.some(
      (j) => j.status === "queued" || j.status === "running"
    );
    if (!hasActive) return;
    const timer = window.setInterval(() => {
      void loadJobs();
    }, 3000);
    return () => window.clearInterval(timer);
  }, [jobs, loadJobs]);

  const handleBriefChange = (nextBriefId: string) => {
    setBriefId(nextBriefId);
    const selected = briefs.find((b) => b.id === nextBriefId);
    if (selected) {
      setWidth(selected.width);
      setHeight(selected.height);
      setFps(selected.fps);
      setDurationSeconds(selected.duration_seconds);
      if (selected.color_palette.length > 0) {
        setColorsText(selected.color_palette.join(", "));
      }
    }
  };

  const handleStartJob = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!briefId || !templateId) {
      setError("Please select both a Creative Brief and a Template.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await createProductionJob({
        brief_id: briefId,
        template_id: templateId,
        engine,
        width: Number(width),
        height: Number(height),
        fps: Number(fps),
        duration_seconds: Number(durationSeconds),
        colors: colorsText
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        speed: Number(speed),
        seed: Number(seed),
        auto_start: true,
      });
      setJobs((prev) => [created, ...prev]);
      setSuccessMsg(
        `Queued render job for "${created.asset_title ?? "asset"}" v${created.version_number ?? 1}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start render job.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = async (jobId: string) => {
    setError(null);
    try {
      const updated = await cancelProductionJob(jobId);
      setJobs((prev) => prev.map((j) => (j.id === jobId ? updated : j)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to cancel job.");
    }
  };

  const handleRetry = async (jobId: string) => {
    setError(null);
    try {
      const retried = await retryProductionJob(jobId);
      setJobs((prev) => [retried, ...prev]);
      setSuccessMsg(`Queued retry as v${retried.version_number ?? "?"}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to retry job.");
    }
  };

  const handleViewLogs = async (jobId: string) => {
    setLoadingLog(true);
    setError(null);
    try {
      const logData = await fetchJobLogs(jobId);
      setActiveLog(logData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load job logs.");
    } finally {
      setLoadingLog(false);
    }
  };

  const statusBadgeVariant = (s: string) => {
    if (s === "succeeded") return "default" as const;
    if (s === "failed" || s === "cancelled") return "destructive" as const;
    return "secondary" as const;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Production Queue</h2>
          <p className="text-sm text-muted-foreground">
            Create render jobs from Creative Briefs, monitor live progress, cancel,
            retry, and inspect persistent render logs.
          </p>
        </div>
        <Button variant="outline" size="sm" onClick={() => void loadJobs()} className="gap-1.5">
          <RefreshCw className="h-4 w-4" />
          Refresh Queue
        </Button>
      </div>

      {error ? (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {successMsg ? (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      ) : null}

      {/* Create Render Job Form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">New Production Job</CardTitle>
          <CardDescription>
            Every render creates a new Asset Version (v1, v2, ...) preserving all
            previous renders and logs.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleStartJob} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-3">
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-brief">
                  Creative Brief *
                </label>
                <select
                  id="job-brief"
                  required
                  value={briefId}
                  onChange={(e) => handleBriefChange(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  {briefs.length === 0 ? (
                    <option value="">No creative briefs yet — create one first</option>
                  ) : (
                    briefs.map((b) => (
                      <option key={b.id} value={b.id}>
                        {b.title} ({b.width}x{b.height} @ {b.fps}fps)
                      </option>
                    ))
                  )}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-template">
                  Template *
                </label>
                <select
                  id="job-template"
                  required
                  value={templateId}
                  onChange={(e) => setTemplateId(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  {templates.map((t) => (
                    <option key={t.id} value={t.id}>
                      {t.name} ({t.engine})
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-engine">
                  Render Engine
                </label>
                <select
                  id="job-engine"
                  value={engine}
                  onChange={(e) =>
                    setEngine(e.target.value as "remotion" | "python_procedural")
                  }
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  <option value="remotion">Remotion (React / H.264)</option>
                  <option value="python_procedural">
                    Python Procedural (Fast Local NumPy/PyAV)
                  </option>
                </select>
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-6">
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-w">
                  Width
                </label>
                <input
                  id="job-w"
                  type="number"
                  step={2}
                  value={width}
                  onChange={(e) => setWidth(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-h">
                  Height
                </label>
                <input
                  id="job-h"
                  type="number"
                  step={2}
                  value={height}
                  onChange={(e) => setHeight(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-fps">
                  FPS
                </label>
                <input
                  id="job-fps"
                  type="number"
                  value={fps}
                  onChange={(e) => setFps(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-dur">
                  Duration (s)
                </label>
                <input
                  id="job-dur"
                  type="number"
                  step={1}
                  min={1}
                  value={durationSeconds}
                  onChange={(e) => setDurationSeconds(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-speed">
                  Loop Cycles
                </label>
                <input
                  id="job-speed"
                  type="number"
                  min={1}
                  max={5}
                  value={speed}
                  onChange={(e) => setSpeed(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="job-seed">
                  Seed
                </label>
                <input
                  id="job-seed"
                  type="number"
                  min={0}
                  value={seed}
                  onChange={(e) => setSeed(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-sm font-medium" htmlFor="job-colors">
                Gradient Colors (comma-separated hex)
              </label>
              <input
                id="job-colors"
                value={colorsText}
                onChange={(e) => setColorsText(e.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2 font-mono text-sm"
              />
            </div>

            <Button
              type="submit"
              disabled={submitting || briefs.length === 0 || templates.length === 0}
              className="gap-1.5"
            >
              <Play className="h-4 w-4" />
              {submitting ? "Queueing..." : "Start Render Job"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {/* Queue List */}
      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle className="text-base">Render Jobs</CardTitle>
            <CardDescription>{jobs.length} job(s) shown</CardDescription>
          </div>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-md border bg-background px-3 py-1.5 text-sm"
          >
            <option value="">All statuses</option>
            <option value="queued">Queued</option>
            <option value="running">Running</option>
            <option value="succeeded">Succeeded</option>
            <option value="failed">Failed</option>
            <option value="cancelled">Cancelled</option>
          </select>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-24 animate-pulse rounded bg-muted" />
          ) : jobs.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No production jobs yet. Select a Creative Brief above to start rendering.
            </p>
          ) : (
            <div className="space-y-3">
              {jobs.map((job) => (
                <div key={job.id} className="rounded-lg border p-4 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">
                        {job.asset_title ?? job.asset_id}{" "}
                        <span className="font-mono text-xs text-muted-foreground">
                          v{job.version_number ?? "?"}
                        </span>
                      </p>
                      <p className="text-xs text-muted-foreground">
                        Template: {job.template_name ?? "—"} · Engine: {job.engine} ·{" "}
                        {new Date(job.created_at).toLocaleString()}
                      </p>
                    </div>
                    <Badge variant={statusBadgeVariant(job.status)} className="uppercase">
                      {job.status} · {Math.round(job.progress)}%
                    </Badge>
                  </div>

                  {/* Progress bar */}
                  <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full bg-primary transition-all"
                      style={{ width: `${Math.min(100, Math.max(0, job.progress))}%` }}
                    />
                  </div>

                  {job.rendered_path ? (
                    <p className="font-mono text-xs text-muted-foreground">
                      Output: {job.rendered_path}
                    </p>
                  ) : null}

                  {job.error_message ? (
                    <p className="text-xs text-destructive">{job.error_message}</p>
                  ) : null}

                  <div className="flex flex-wrap items-center gap-2">
                    {(job.status === "queued" || job.status === "running") && (
                      <Button
                        size="sm"
                        variant="destructive"
                        onClick={() => void handleCancel(job.id)}
                        className="gap-1.5"
                      >
                        <XCircle className="h-3.5 w-3.5" />
                        Cancel
                      </Button>
                    )}
                    {(job.status === "failed" || job.status === "cancelled") && (
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => void handleRetry(job.id)}
                        className="gap-1.5"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                        Retry (New Version)
                      </Button>
                    )}
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={loadingLog}
                      onClick={() => void handleViewLogs(job.id)}
                      className="gap-1.5"
                    >
                      <ScrollText className="h-3.5 w-3.5" />
                      View Logs
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Log Viewer Panel */}
      {activeLog ? (
        <Card>
          <CardHeader className="flex flex-row items-center justify-between">
            <div>
              <CardTitle className="text-base">
                Render Log — {activeLog.job_id.slice(0, 8)}
              </CardTitle>
              <CardDescription className="font-mono text-xs">
                {activeLog.log_path ?? "Not yet written"}
              </CardDescription>
            </div>
            <Button size="sm" variant="ghost" onClick={() => setActiveLog(null)}>
              Close
            </Button>
          </CardHeader>
          <CardContent>
            <pre className="max-h-80 overflow-auto rounded-md bg-muted p-3 font-mono text-xs whitespace-pre-wrap">
              {activeLog.content}
            </pre>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

