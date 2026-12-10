"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  ArrowLeft,
  CheckCircle2,
  Film,
  Save,
  TrendingUp,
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
  fetchSubmissionDetail,
  resolveMediaUrl,
  updateMarketplaceSubmission,
  type RejectionCategory,
  type SubmissionDetailResponse,
} from "@/lib/api";

const REJECTION_CATEGORIES: RejectionCategory[] = [
  "TECHNICAL_QUALITY",
  "VISUAL_QUALITY",
  "COPYRIGHT_OR_RELEASE",
  "METADATA_OR_KEYWORDS",
  "COMMERCIAL_OR_CONTENT_POLICY",
  "OTHER",
];

export function SubmissionDetailWorkspace({
  submissionId,
}: {
  submissionId: string;
}) {
  const [detail, setDetail] = useState<SubmissionDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [itemId, setItemId] = useState("");
  const [rejCategory, setRejCategory] = useState<RejectionCategory>("OTHER");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchSubmissionDetail(submissionId);
      setDetail(data);
      setItemId(data.submission.marketplace_item_id ?? "");
      setNotes(data.submission.notes ?? "");
      if (data.submission.rejection_category) {
        setRejCategory(data.submission.rejection_category as RejectionCategory);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load submission detail."
      );
    } finally {
      setLoading(false);
    }
  }, [submissionId]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadDetail();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadDetail]);

  const handleSaveDetails = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    setSaving(true);
    setError(null);
    setFeedback(null);
    try {
      await updateMarketplaceSubmission(detail.submission.id, {
        marketplace_item_id: itemId,
        notes,
        ...(detail.submission.submission_status === "REJECTED"
          ? { rejection_category: rejCategory }
          : {}),
      });
      await loadDetail();
      setFeedback("Submission metadata saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update submission.");
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return <div className="h-96 animate-pulse rounded-lg bg-muted" />;
  }

  if (error || !detail) {
    return (
      <Card className="border-destructive/50">
        <CardHeader>
          <CardTitle className="text-destructive">Submission unavailable</CardTitle>
          <CardDescription>{error ?? "Not found"}</CardDescription>
        </CardHeader>
        <CardContent>
          <Link
            href="/marketplace/submissions"
            className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-medium hover:bg-muted"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Submissions
          </Link>
        </CardContent>
      </Card>
    );
  }

  const sub = detail.submission;
  const previewUrl = resolveMediaUrl(sub.preview_url);
  const thumbUrl = resolveMediaUrl(sub.thumbnail_url);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <Link
              href="/marketplace/submissions"
              className="inline-flex items-center gap-1 text-muted-foreground hover:text-foreground"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Submissions
            </Link>
            <span>/</span>
            <Badge variant="secondary">{sub.marketplace}</Badge>
            <Badge variant="outline" className="font-mono">
              v{sub.version_number}
            </Badge>
            <Badge>{sub.submission_status}</Badge>
          </div>
          <h2 className="text-2xl font-semibold tracking-tight">{sub.asset_title}</h2>
        </div>
        <Link
          href={`/marketplace/performance?submissionId=${sub.id}`}
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <TrendingUp className="h-4 w-4" />
          Log Performance
        </Link>
      </div>

      {feedback ? (
        <div className="flex items-center gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          <CheckCircle2 className="h-4 w-4" />
          {feedback}
        </div>
      ) : null}

      {error ? (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4" />
          {error}
        </div>
      ) : null}

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <Card className="overflow-hidden">
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Asset Preview</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-hidden rounded-lg bg-black">
                {previewUrl ? (
                  <video
                    src={previewUrl}
                    poster={thumbUrl ?? undefined}
                    controls
                    loop
                    playsInline
                    className="aspect-video w-full"
                  />
                ) : thumbUrl ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={thumbUrl}
                    alt={sub.asset_title}
                    className="aspect-video w-full object-cover"
                  />
                ) : (
                  <div className="flex aspect-video w-full items-center justify-center text-muted-foreground">
                    <Film className="h-10 w-10" />
                  </div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Performance History */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Manual Performance History ({detail.performance_history.length})
              </CardTitle>
              <CardDescription>{detail.data_disclaimer}</CardDescription>
            </CardHeader>
            <CardContent>
              {detail.performance_history.length === 0 ? (
                <p className="text-sm text-muted-foreground">
                  No manual performance records logged for this submission yet.
                </p>
              ) : (
                <div className="divide-y text-sm">
                  {detail.performance_history.map((p) => (
                    <div
                      key={p.id}
                      className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                    >
                      <div>
                        <p className="font-mono font-medium">{p.reporting_period}</p>
                        {p.notes ? (
                          <p className="text-xs text-muted-foreground">{p.notes}</p>
                        ) : null}
                      </div>
                      <div className="flex items-center gap-3 font-mono text-xs">
                        <span>{p.downloads} downloads</span>
                        <Badge variant="secondary">
                          {p.currency} {p.revenue}
                        </Badge>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6 lg:col-span-5">
          {/* Approval & Timeline */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Approval &amp; Timeline</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              <p>
                <span className="text-muted-foreground">Approved by: </span>
                <span className="font-medium">{detail.approval_reviewer ?? "—"}</span>
              </p>
              <p>
                <span className="text-muted-foreground">Approval Date: </span>
                <span>
                  {detail.approval_date
                    ? new Date(detail.approval_date).toLocaleString()
                    : "—"}
                </span>
              </p>
              <p>
                <span className="text-muted-foreground">Submitted At: </span>
                <span>
                  {sub.submission_date
                    ? new Date(sub.submission_date).toLocaleString()
                    : "Not submitted yet"}
                </span>
              </p>
              <p>
                <span className="text-muted-foreground">Accepted At: </span>
                <span>
                  {sub.acceptance_date
                    ? new Date(sub.acceptance_date).toLocaleString()
                    : "—"}
                </span>
              </p>
              <Link
                href={`/review/${sub.asset_version_id}`}
                className="inline-block pt-1 font-medium text-primary underline"
              >
                Open Review Detail for v{sub.version_number}
              </Link>
            </CardContent>
          </Card>

          {/* Editable Details & Rejection Category Correction */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Submission Details</CardTitle>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSaveDetails} className="space-y-3 text-xs">
                <div className="space-y-1">
                  <label className="font-medium" htmlFor="det-item-id">
                    Marketplace Item ID
                  </label>
                  <input
                    id="det-item-id"
                    value={itemId}
                    onChange={(e) => setItemId(e.target.value)}
                    className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                  />
                </div>

                {sub.submission_status === "REJECTED" ? (
                  <div className="space-y-2 rounded-md border border-destructive/40 bg-destructive/5 p-3">
                    <p className="font-semibold text-destructive">
                      Rejection Reason (Preserved)
                    </p>
                    <p className="text-sm">{sub.rejection_reason}</p>
                    <div className="space-y-1 pt-1">
                      <label className="font-medium" htmlFor="det-rej-cat">
                        Rejection Category (editable)
                      </label>
                      <select
                        id="det-rej-cat"
                        value={rejCategory}
                        onChange={(e) =>
                          setRejCategory(e.target.value as RejectionCategory)
                        }
                        className="w-full rounded border bg-background px-2 py-1.5 text-xs"
                      >
                        {REJECTION_CATEGORIES.map((c) => (
                          <option key={c} value={c}>
                            {c}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                ) : null}

                <div className="space-y-1">
                  <label className="font-medium" htmlFor="det-notes">
                    Notes
                  </label>
                  <textarea
                    id="det-notes"
                    rows={3}
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                  />
                </div>

                <Button type="submit" size="sm" disabled={saving} className="w-full gap-1.5">
                  <Save className="h-3.5 w-3.5" />
                  {saving ? "Saving..." : "Save Changes"}
                </Button>
              </form>
            </CardContent>
          </Card>

          {/* Status History */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Audit Status History</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {detail.status_history.length === 0 ? (
                <p className="text-muted-foreground">No history events recorded.</p>
              ) : (
                detail.status_history.map((ev) => (
                  <div key={ev.id} className="border-b pb-2 last:border-b-0 last:pb-0">
                    <p className="font-medium">{ev.summary}</p>
                    <p className="text-muted-foreground">
                      {ev.actor} · {new Date(ev.created_at).toLocaleString()}
                    </p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}

