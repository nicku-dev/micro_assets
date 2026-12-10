"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  AlertCircle,
  CheckCircle2,
  Edit3,
  Plus,
  RefreshCw,
  Trash2,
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
  createPerformanceRecord,
  deletePerformanceRecord,
  fetchMarketplaceSubmissions,
  fetchPerformanceRecords,
  updatePerformanceRecord,
  type PerformanceRecordItem,
  type SubmissionItem,
} from "@/lib/api";

export function MarketplacePerformanceWorkspace() {
  const searchParams = useSearchParams();
  const initialSubId = searchParams.get("submissionId") ?? "";

  const [submissions, setSubmissions] = useState<SubmissionItem[]>([]);
  const [records, setRecords] = useState<PerformanceRecordItem[]>([]);
  const [disclaimer, setDisclaimer] = useState("");

  // Filters
  const [mpFilter, setMpFilter] = useState("");
  const [periodFilter, setPeriodFilter] = useState("");

  // Create form
  const [submissionId, setSubmissionId] = useState(initialSubId);
  const [reportingPeriod, setReportingPeriod] = useState(
    new Date().toISOString().slice(0, 7)
  );
  const [downloads, setDownloads] = useState(0);
  const [revenue, setRevenue] = useState("0.00");
  const [currency, setCurrency] = useState("USD");
  const [notes, setNotes] = useState("");
  const [submitting, setSubmitting] = useState(false);

  // Edit modal
  const [editTarget, setEditTarget] = useState<PerformanceRecordItem | null>(null);
  const [editDownloads, setEditDownloads] = useState(0);
  const [editRevenue, setEditRevenue] = useState("0.00");
  const [editCurrency, setEditCurrency] = useState("USD");
  const [editNotes, setEditNotes] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [subRes, perfRes] = await Promise.all([
        fetchMarketplaceSubmissions({ page: 1, page_size: 100 }),
        fetchPerformanceRecords({
          marketplace: mpFilter || undefined,
          reporting_period: periodFilter || undefined,
        }),
      ]);
      setSubmissions(subRes.items);
      setRecords(perfRes.items);
      setDisclaimer(perfRes.data_disclaimer);
      if (!submissionId && subRes.items.length > 0) {
        setSubmissionId(subRes.items[0].id);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load performance records."
      );
    } finally {
      setLoading(false);
    }
  }, [mpFilter, periodFilter, submissionId]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadAll();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadAll]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!submissionId) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await createPerformanceRecord({
        submission_id: submissionId,
        reporting_period: reportingPeriod.trim(),
        downloads: Number(downloads),
        revenue: Number(revenue).toFixed(2),
        currency: currency.trim().toUpperCase(),
        notes: notes.trim() || undefined,
      });
      setSuccessMsg(`Recorded manual performance for period ${reportingPeriod}.`);
      setDownloads(0);
      setRevenue("0.00");
      setNotes("");
      await loadAll();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to record performance."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const openEdit = (rec: PerformanceRecordItem) => {
    setEditTarget(rec);
    setEditDownloads(rec.downloads);
    setEditRevenue(rec.revenue);
    setEditCurrency(rec.currency);
    setEditNotes(rec.notes ?? "");
  };

  const handleSaveEdit = async () => {
    if (!editTarget) return;
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await updatePerformanceRecord(editTarget.id, {
        downloads: Number(editDownloads),
        revenue: Number(editRevenue).toFixed(2),
        currency: editCurrency.trim().toUpperCase(),
        notes: editNotes.trim(),
      });
      setSuccessMsg(`Updated performance record for ${editTarget.reporting_period}.`);
      setEditTarget(null);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update record.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (rec: PerformanceRecordItem) => {
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await deletePerformanceRecord(rec.id);
      setSuccessMsg(`Archived performance record (${rec.reporting_period}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to archive record.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Performance Tracker
          </h2>
          <p className="text-sm text-muted-foreground">
            Manually record downloads, revenue, and currency by reporting period.
            Historical periods are preserved without overwriting.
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
          {disclaimer ||
            "All performance figures are manually entered local records and not verified by Adobe Stock or Pond5."}
        </span>
        <Badge variant="outline">Manual Entry</Badge>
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

      {/* Manual Performance Form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Log Manual Performance</CardTitle>
          <CardDescription>
            Duplicate reporting periods for the same submission are blocked on
            create — use Edit below to update an existing period.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCreate} className="grid gap-4 md:grid-cols-6">
            <div className="space-y-1.5 md:col-span-2">
              <label className="text-xs font-medium" htmlFor="perf-sub">
                Marketplace Submission *
              </label>
              <select
                id="perf-sub"
                required
                value={submissionId}
                onChange={(e) => setSubmissionId(e.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              >
                {submissions.length === 0 ? (
                  <option value="">No submissions yet — create one first</option>
                ) : (
                  submissions.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.asset_title} v{s.version_number} ({s.marketplace})
                    </option>
                  ))
                )}
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="perf-period">
                Period (YYYY-MM) *
              </label>
              <input
                id="perf-period"
                required
                minLength={4}
                value={reportingPeriod}
                onChange={(e) => setReportingPeriod(e.target.value)}
                placeholder="2026-12"
                className="w-full rounded-md border bg-background px-3 py-2 font-mono text-sm"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="perf-dl">
                Downloads *
              </label>
              <input
                id="perf-dl"
                type="number"
                min={0}
                required
                value={downloads}
                onChange={(e) => setDownloads(Number(e.target.value))}
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="perf-rev">
                Revenue *
              </label>
              <input
                id="perf-rev"
                type="number"
                step="0.01"
                min="0"
                required
                value={revenue}
                onChange={(e) => setRevenue(e.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2 font-mono text-sm"
              />
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="perf-curr">
                Currency *
              </label>
              <select
                id="perf-curr"
                value={currency}
                onChange={(e) => setCurrency(e.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2 font-mono text-sm"
              >
                <option value="USD">USD</option>
                <option value="EUR">EUR</option>
                <option value="GBP">GBP</option>
              </select>
            </div>
            <div className="space-y-1.5 md:col-span-5">
              <label className="text-xs font-medium" htmlFor="perf-notes">
                Notes (optional)
              </label>
              <input
                id="perf-notes"
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="Statement note or license tier observation..."
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
            </div>
            <div className="flex items-end">
              <Button
                type="submit"
                disabled={submitting || submissions.length === 0}
                className="w-full gap-1.5"
              >
                <Plus className="h-4 w-4" />
                Save Entry
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Filter & History */}
      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle className="text-base">Historical Performance Records</CardTitle>
            <CardDescription>{records.length} manual record(s)</CardDescription>
          </div>
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Filter performance by marketplace"
              value={mpFilter}
              onChange={(e) => setMpFilter(e.target.value)}
              className="rounded-md border bg-background px-3 py-1.5 text-sm"
            >
              <option value="">All Marketplaces</option>
              <option value="ADOBE_STOCK">Adobe Stock</option>
              <option value="POND5">Pond5</option>
            </select>
            <input
              value={periodFilter}
              onChange={(e) => setPeriodFilter(e.target.value)}
              placeholder="Period e.g. 2026-12"
              className="w-40 rounded-md border bg-background px-3 py-1.5 font-mono text-sm"
            />
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-24 animate-pulse rounded bg-muted" />
          ) : records.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No performance records logged yet.
            </p>
          ) : (
            <div className="divide-y text-sm">
              {records.map((rec) => (
                <div
                  key={rec.id}
                  className="flex flex-wrap items-center justify-between gap-3 py-3"
                >
                  <div className="space-y-0.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-medium">{rec.asset_title}</span>
                      {rec.version_number ? (
                        <Badge variant="outline" className="font-mono text-[10px]">
                          v{rec.version_number}
                        </Badge>
                      ) : null}
                      <Badge variant="secondary" className="text-[10px]">
                        {rec.marketplace}
                      </Badge>
                      <Badge variant="outline" className="font-mono text-[10px]">
                        {rec.reporting_period}
                      </Badge>
                    </div>
                    {rec.notes ? (
                      <p className="text-xs text-muted-foreground">{rec.notes}</p>
                    ) : null}
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-xs">
                      {rec.downloads} downloads
                    </span>
                    <Badge className="font-mono">
                      {rec.currency} {rec.revenue}
                    </Badge>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => openEdit(rec)}
                      className="gap-1"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                      Edit
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={submitting}
                      onClick={() => void handleDelete(rec)}
                      aria-label="Soft-delete performance record"
                    >
                      <Trash2 className="h-3.5 w-3.5 text-destructive" />
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Edit Modal */}
      {editTarget ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle className="text-base">
                Edit Performance — {editTarget.reporting_period}
              </CardTitle>
              <CardDescription>
                {editTarget.asset_title} ({editTarget.marketplace})
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-3 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-medium" htmlFor="ed-dl">
                    Downloads
                  </label>
                  <input
                    id="ed-dl"
                    type="number"
                    min={0}
                    value={editDownloads}
                    onChange={(e) => setEditDownloads(Number(e.target.value))}
                    className="w-full rounded border bg-background px-2.5 py-1.5 text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium" htmlFor="ed-rev">
                    Revenue
                  </label>
                  <input
                    id="ed-rev"
                    type="number"
                    step="0.01"
                    min="0"
                    value={editRevenue}
                    onChange={(e) => setEditRevenue(e.target.value)}
                    className="w-full rounded border bg-background px-2.5 py-1.5 font-mono text-sm"
                  />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium" htmlFor="ed-curr">
                    Currency
                  </label>
                  <select
                    id="ed-curr"
                    value={editCurrency}
                    onChange={(e) => setEditCurrency(e.target.value)}
                    className="w-full rounded border bg-background px-2.5 py-1.5 font-mono text-sm"
                  >
                    <option value="USD">USD</option>
                    <option value="EUR">EUR</option>
                    <option value="GBP">GBP</option>
                  </select>
                </div>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-medium" htmlFor="ed-notes">
                  Notes
                </label>
                <input
                  id="ed-notes"
                  value={editNotes}
                  onChange={(e) => setEditNotes(e.target.value)}
                  className="w-full rounded border bg-background px-2.5 py-1.5 text-sm"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setEditTarget(null)}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  disabled={submitting}
                  onClick={() => void handleSaveEdit()}
                >
                  Save Changes
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}

