"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Download,
  Film,
  History,
  RefreshCw,
  RotateCcw,
  Save,
  ShieldCheck,
  Upload,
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
  approveVersion,
  fetchReviewDetail,
  markVersionReadyToUpload,
  rejectVersion,
  requestRevision,
  resolveMediaUrl,
  runVersionQC,
  updateVersionMetadata,
  type ReviewDetailResponse,
} from "@/lib/api";

type DialogKind = "approve" | "reject" | "revision" | null;

function formatBytes(bytes: number | null | undefined): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function ReviewDetailWorkspace({ versionId }: { versionId: string }) {
  const [detail, setDetail] = useState<ReviewDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{
    kind: "success" | "error";
    message: string;
  } | null>(null);

  // Video player state
  const [loopPlayback, setLoopPlayback] = useState(true);
  const [useRenderedSource, setUseRenderedSource] = useState(false);
  const [videoError, setVideoError] = useState(false);

  // Metadata editor state
  const [metaTitle, setMetaTitle] = useState("");
  const [metaDesc, setMetaDesc] = useState("");
  const [metaKeywordsText, setMetaKeywordsText] = useState("");
  const [adobeTitle, setAdobeTitle] = useState("");
  const [adobeCategory, setAdobeCategory] = useState("");
  const [adobeNotes, setAdobeNotes] = useState("");
  const [pond5Title, setPond5Title] = useState("");
  const [pond5Category, setPond5Category] = useState("");
  const [pond5Notes, setPond5Notes] = useState("");
  const [savingMeta, setSavingMeta] = useState(false);
  const [runningQc, setRunningQc] = useState(false);

  // Decision modal state
  const [activeDialog, setActiveDialog] = useState<DialogKind>(null);
  const [decisionNote, setDecisionNote] = useState("");
  const [visualQcChoice, setVisualQcChoice] = useState<
    "not_checked" | "passed" | "failed"
  >("not_checked");
  const [submittingDecision, setSubmittingDecision] = useState(false);

  const hydrateMetadataForm = useCallback((data: ReviewDetailResponse) => {
    const m = data.metadata;
    setMetaTitle(m?.title ?? "");
    setMetaDesc(m?.description ?? "");
    setMetaKeywordsText((m?.keywords ?? []).join(", "));

    const mp = m?.marketplace_metadata ?? {};
    const adobe = (mp.adobe_stock ?? {}) as Record<string, unknown>;
    const pond5 = (mp.pond5 ?? {}) as Record<string, unknown>;

    setAdobeTitle(String(adobe.draft_title ?? m?.title ?? ""));
    setAdobeCategory(String(adobe.suggested_category ?? ""));
    setAdobeNotes(String(adobe.notes ?? ""));

    setPond5Title(String(pond5.draft_title ?? m?.title ?? ""));
    setPond5Category(String(pond5.suggested_category ?? ""));
    setPond5Notes(String(pond5.notes ?? ""));

    const vqc = data.qc_report?.visual_status;
    if (vqc === "passed" || vqc === "failed" || vqc === "not_checked") {
      setVisualQcChoice(vqc);
    } else {
      setVisualQcChoice("not_checked");
    }
  }, []);

  const loadDetail = useCallback(async () => {
    setLoading(true);
    setError(null);
    setVideoError(false);
    try {
      const data = await fetchReviewDetail(versionId);
      setDetail(data);
      hydrateMetadataForm(data);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load review detail."
      );
    } finally {
      setLoading(false);
    }
  }, [hydrateMetadataForm, versionId]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadDetail();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadDetail]);

  // Live client-side metadata warnings (mirroring server rules)
  const localMetaWarnings = useMemo(() => {
    const warnings: string[] = [];
    if (!metaTitle.trim()) warnings.push("Title is empty.");
    if (!metaDesc.trim()) warnings.push("Description is empty.");
    const rawKeywords = metaKeywordsText
      .split(",")
      .map((k) => k.trim())
      .filter(Boolean);
    if (rawKeywords.length === 0) {
      warnings.push("No keywords entered.");
    } else {
      const lowered = rawKeywords.map((k) => k.toLowerCase());
      if (new Set(lowered).size !== lowered.length) {
        warnings.push("Duplicate keywords detected (will be deduplicated on save).");
      }
    }
    return warnings;
  }, [metaDesc, metaKeywordsText, metaTitle]);

  const handleSaveMetadata = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detail) return;
    setSavingMeta(true);
    setFeedback(null);
    try {
      const keywords = metaKeywordsText
        .split(",")
        .map((k) => k.trim())
        .filter(Boolean);

      const existingMp = detail.metadata?.marketplace_metadata ?? {};
      const updatedMp = {
        ...existingMp,
        adobe_stock: {
          ...(existingMp.adobe_stock ?? {}),
          draft_title: adobeTitle.trim(),
          suggested_category: adobeCategory.trim(),
          draft_keywords: keywords,
          notes: adobeNotes.trim(),
        },
        pond5: {
          ...(existingMp.pond5 ?? {}),
          draft_title: pond5Title.trim(),
          suggested_category: pond5Category.trim(),
          draft_keywords: keywords,
          notes: pond5Notes.trim(),
        },
      };

      await updateVersionMetadata(detail.version_id, {
        title: metaTitle,
        description: metaDesc,
        keywords,
        marketplace_metadata: updatedMp,
      });
      await loadDetail();
      setFeedback({
        kind: "success",
        message: "Metadata draft saved and re-validated.",
      });
    } catch (err) {
      setFeedback({
        kind: "error",
        message:
          err instanceof Error ? err.message : "Failed to save metadata draft.",
      });
    } finally {
      setSavingMeta(false);
    }
  };

  const handleRerunQC = async () => {
    if (!detail) return;
    setRunningQc(true);
    setFeedback(null);
    try {
      await runVersionQC(detail.version_id);
      await loadDetail();
      setFeedback({
        kind: "success",
        message: "Technical QC re-executed via FFprobe/FFmpeg.",
      });
    } catch (err) {
      setFeedback({
        kind: "error",
        message: err instanceof Error ? err.message : "Technical QC run failed.",
      });
    } finally {
      setRunningQc(false);
    }
  };

  const handleConfirmDecision = async () => {
    if (!detail || !activeDialog) return;
    setSubmittingDecision(true);
    setFeedback(null);
    try {
      if (activeDialog === "approve") {
        await approveVersion(detail.version_id, {
          notes: decisionNote.trim() || undefined,
          visual_qc_status: visualQcChoice,
        });
        setFeedback({
          kind: "success",
          message: `Approved ${detail.asset_title} v${detail.version_number}.`,
        });
      } else if (activeDialog === "reject") {
        await rejectVersion(detail.version_id, {
          reason: decisionNote.trim(),
          visual_qc_status: visualQcChoice,
        });
        setFeedback({
          kind: "success",
          message: `Rejected ${detail.asset_title} v${detail.version_number}.`,
        });
      } else if (activeDialog === "revision") {
        await requestRevision(detail.version_id, {
          notes: decisionNote.trim(),
          visual_qc_status: visualQcChoice,
        });
        setFeedback({
          kind: "success",
          message: `Requested revision for ${detail.asset_title} v${detail.version_number}.`,
        });
      }
      setActiveDialog(null);
      setDecisionNote("");
      await loadDetail();
    } catch (err) {
      setFeedback({
        kind: "error",
        message:
          err instanceof Error ? err.message : "Failed to submit review decision.",
      });
    } finally {
      setSubmittingDecision(false);
    }
  };

  const handleMarkReadyToUpload = async () => {
    if (!detail) return;
    setSubmittingDecision(true);
    setFeedback(null);
    try {
      await markVersionReadyToUpload(detail.version_id);
      await loadDetail();
      setFeedback({
        kind: "success",
        message: `Marked v${detail.version_number} as READY_TO_UPLOAD for manual marketplace submission.`,
      });
    } catch (err) {
      setFeedback({
        kind: "error",
        message:
          err instanceof Error ? err.message : "Failed to mark ready to upload.",
      });
    } finally {
      setSubmittingDecision(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-56 animate-pulse rounded bg-muted" />
        <div className="grid gap-6 lg:grid-cols-12">
          <div className="h-96 animate-pulse rounded-lg bg-muted lg:col-span-7" />
          <div className="h-96 animate-pulse rounded-lg bg-muted lg:col-span-5" />
        </div>
      </div>
    );
  }

  if (error || !detail) {
    return (
      <Card className="border-destructive/50">
        <CardHeader>
          <CardTitle className="text-destructive">Unable to load review</CardTitle>
          <CardDescription>{error ?? "Version not found."}</CardDescription>
        </CardHeader>
        <CardContent className="flex gap-2">
          <Button size="sm" variant="outline" onClick={() => void loadDetail()}>
            Retry
          </Button>
          <Link
            href="/review"
            className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-medium hover:bg-muted"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to Review Queue
          </Link>
        </CardContent>
      </Card>
    );
  }

  const previewMediaUrl = resolveMediaUrl(detail.preview_url);
  const renderedMediaUrl = resolveMediaUrl(detail.rendered_url);
  const activeVideoUrl = useRenderedSource
    ? renderedMediaUrl ?? previewMediaUrl
    : previewMediaUrl ?? renderedMediaUrl;

  const qc = detail.qc_report;
  const isNeedsReview = detail.version_state === "NEEDS_REVIEW";
  const isApproved = detail.version_state === "APPROVED";
  const isMetadataEditable =
    detail.version_state !== "APPROVED" &&
    detail.version_state !== "READY_TO_UPLOAD" &&
    detail.version_state !== "UPLOADED";

  return (
    <div className="space-y-6">
      {/* Top Bar */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/review"
              className="inline-flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Review Queue
            </Link>
            <span className="text-xs text-muted-foreground">/</span>
            <Badge variant="secondary" className="font-mono text-xs">
              v{detail.version_number}
            </Badge>
            <Badge
              variant={
                detail.version_state === "APPROVED" ||
                detail.version_state === "READY_TO_UPLOAD"
                  ? "default"
                  : detail.version_state === "REJECTED" ||
                    detail.version_state === "FAILED"
                  ? "destructive"
                  : "outline"
              }
            >
              {detail.version_state}
            </Badge>
          </div>
          <h2 className="text-2xl font-semibold tracking-tight">
            {detail.asset_title}
          </h2>
          <p className="font-mono text-xs text-muted-foreground">
            Asset: {detail.asset_id} · Version: {detail.version_id}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            onClick={() => void loadDetail()}
            className="gap-1.5"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </Button>
          {isApproved ? (
            <Button
              size="sm"
              disabled={submittingDecision}
              onClick={() => void handleMarkReadyToUpload()}
              className="gap-1.5"
            >
              <Upload className="h-4 w-4" />
              Mark Ready to Upload
            </Button>
          ) : null}
          {isNeedsReview ? (
            <>
              <Button
                size="sm"
                variant="destructive"
                onClick={() => {
                  setDecisionNote("");
                  setActiveDialog("reject");
                }}
                className="gap-1.5"
              >
                <XCircle className="h-4 w-4" />
                Reject
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => {
                  setDecisionNote("");
                  setActiveDialog("revision");
                }}
                className="gap-1.5"
              >
                <RotateCcw className="h-4 w-4" />
                Request Revision
              </Button>
              <Button
                size="sm"
                disabled={!detail.can_approve}
                onClick={() => {
                  setDecisionNote("");
                  setActiveDialog("approve");
                }}
                className="gap-1.5"
              >
                <CheckCircle2 className="h-4 w-4" />
                Approve v{detail.version_number}
              </Button>
            </>
          ) : null}
        </div>
      </div>

      {/* Feedback Banner */}
      {feedback ? (
        <div
          className={`flex items-center gap-2 rounded-lg border px-4 py-3 text-sm ${
            feedback.kind === "success"
              ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-700 dark:text-emerald-300"
              : "border-destructive/50 bg-destructive/10 text-destructive"
          }`}
        >
          {feedback.kind === "success" ? (
            <CheckCircle2 className="h-4 w-4 shrink-0" />
          ) : (
            <AlertCircle className="h-4 w-4 shrink-0" />
          )}
          <span>{feedback.message}</span>
        </div>
      ) : null}

      {/* Approval Block Reasons */}
      {isNeedsReview && !detail.can_approve && detail.approval_block_reasons.length > 0 ? (
        <Card className="border-amber-500/50 bg-amber-500/5">
          <CardHeader className="pb-2">
            <CardTitle className="flex items-center gap-2 text-sm text-amber-700 dark:text-amber-300">
              <AlertTriangle className="h-4 w-4" />
              Approval Currently Disabled
            </CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1 pl-5 text-xs text-muted-foreground">
              {detail.approval_block_reasons.map((reason) => (
                <li key={reason}>{reason}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ) : null}

      {/* Main Split Layout */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* LEFT / MAIN AREA */}
        <div className="space-y-6 lg:col-span-7">
          {/* Large Video Preview */}
          <Card className="overflow-hidden">
            <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2 pb-3">
              <div>
                <CardTitle className="text-base">Video Preview</CardTitle>
                <CardDescription>
                  Streamed from local storage via{" "}
                  <code className="font-mono text-xs">/api/media</code>
                </CardDescription>
              </div>
              <div className="flex flex-wrap items-center gap-3 text-xs">
                <label className="inline-flex items-center gap-1.5">
                  <input
                    type="checkbox"
                    checked={loopPlayback}
                    onChange={(e) => setLoopPlayback(e.target.checked)}
                  />
                  Loop playback
                </label>
                {previewMediaUrl && renderedMediaUrl ? (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setVideoError(false);
                      setUseRenderedSource((v) => !v);
                    }}
                  >
                    {useRenderedSource ? "Switch to Preview" : "Play Full Render"}
                  </Button>
                ) : null}
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="overflow-hidden rounded-lg bg-black">
                {activeVideoUrl && !videoError ? (
                  <video
                    key={activeVideoUrl}
                    src={activeVideoUrl}
                    controls
                    loop={loopPlayback}
                    playsInline
                    onError={() => setVideoError(true)}
                    className="aspect-video w-full"
                  />
                ) : (
                  <div className="flex aspect-video w-full flex-col items-center justify-center p-6 text-center text-muted-foreground">
                    <Film className="mb-2 h-10 w-10" />
                    <p className="text-sm font-medium">
                      Video preview unavailable
                    </p>
                    <p className="mt-1 max-w-sm text-xs">
                      The preview or rendered MP4 file is missing or unreadable on
                      disk. Try re-running Technical QC or inspect the render logs.
                    </p>
                  </div>
                )}
              </div>

              {/* Spec Strip */}
              <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-5">
                <div className="rounded-md border p-2">
                  <p className="text-muted-foreground">Duration</p>
                  <p className="font-mono font-medium">
                    {qc?.duration_seconds !== null && qc?.duration_seconds !== undefined
                      ? `${qc.duration_seconds}s`
                      : "—"}
                  </p>
                </div>
                <div className="rounded-md border p-2">
                  <p className="text-muted-foreground">Resolution</p>
                  <p className="font-mono font-medium">
                    {qc?.width && qc?.height ? `${qc.width}x${qc.height}` : "—"}
                  </p>
                </div>
                <div className="rounded-md border p-2">
                  <p className="text-muted-foreground">FPS</p>
                  <p className="font-mono font-medium">{qc?.fps ?? "—"}</p>
                </div>
                <div className="rounded-md border p-2">
                  <p className="text-muted-foreground">Codec</p>
                  <p className="font-mono font-medium">{qc?.codec ?? "—"}</p>
                </div>
                <div className="rounded-md border p-2">
                  <p className="text-muted-foreground">File Size</p>
                  <p className="font-mono font-medium">
                    {formatBytes(qc?.file_size_bytes)}
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Version History */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <History className="h-4 w-4" />
                Version History ({detail.version_history.length})
              </CardTitle>
              <CardDescription>
                All versions are preserved permanently. Approvals never carry over
                to new renders.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {detail.version_history.map((vh) => {
                const isCurrent = vh.version_id === detail.version_id;
                const dlUrl = resolveMediaUrl(vh.approved_url ?? vh.rendered_url);
                return (
                  <div
                    key={vh.version_id}
                    className={`rounded-lg border p-3 text-xs space-y-2 ${
                      isCurrent ? "border-primary bg-primary/5" : ""
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge variant={isCurrent ? "default" : "secondary"} className="font-mono">
                          v{vh.version_number}
                        </Badge>
                        <Badge variant="outline">{vh.state}</Badge>
                        <Badge
                          variant={
                            vh.technical_qc_status === "passed"
                              ? "secondary"
                              : "destructive"
                          }
                        >
                          QC: {vh.technical_qc_status}
                        </Badge>
                        <Badge variant="outline">
                          Meta: {vh.metadata_status}
                        </Badge>
                      </div>
                      <span className="text-muted-foreground">
                        {new Date(vh.created_at).toLocaleString()}
                      </span>
                    </div>

                    {vh.rendered_path ? (
                      <p className="truncate font-mono text-[11px] text-muted-foreground">
                        File: {vh.approved_path ?? vh.rendered_path}
                      </p>
                    ) : null}

                    {vh.reviews.length > 0 ? (
                      <div className="space-y-1 border-t pt-2">
                        {vh.reviews.map((rev) => (
                          <p key={rev.id} className="text-muted-foreground">
                            <span className="font-medium text-foreground uppercase">
                              {rev.decision}
                            </span>{" "}
                            by {rev.reviewer}
                            {rev.notes ? ` — "${rev.notes}"` : ""}
                          </p>
                        ))}
                      </div>
                    ) : null}

                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      {!isCurrent ? (
                        <Link
                          href={`/review/${vh.version_id}`}
                          className="inline-flex items-center rounded border px-2 py-1 font-medium hover:bg-muted"
                        >
                          Inspect v{vh.version_number}
                        </Link>
                      ) : (
                        <span className="font-medium text-primary">
                          Currently Viewing
                        </span>
                      )}
                      {dlUrl ? (
                        <a
                          href={dlUrl}
                          download
                          className="inline-flex items-center gap-1 rounded border px-2 py-1 hover:bg-muted"
                        >
                          <Download className="h-3 w-3" />
                          Download MP4
                        </a>
                      ) : null}
                    </div>
                  </div>
                );
              })}
            </CardContent>
          </Card>
        </div>

        {/* RIGHT / DETAILS */}
        <div className="space-y-6 lg:col-span-5">
          {/* Creative Brief */}
          <Card>
            <CardHeader className="pb-2">
              <CardTitle className="text-base">Creative Brief</CardTitle>
              <CardDescription>
                {detail.brief ? detail.brief.title : "No brief linked"}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-2 text-xs">
              {detail.brief ? (
                <>
                  <p className="text-sm text-muted-foreground">
                    {detail.brief.concept}
                  </p>
                  <div className="grid grid-cols-2 gap-2 pt-1">
                    <div>
                      <span className="text-muted-foreground">Style: </span>
                      <span className="font-medium">{detail.brief.visual_style}</span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Motion: </span>
                      <span className="font-medium">{detail.brief.motion_type}</span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Target: </span>
                      <span className="font-mono">
                        {detail.brief.width}x{detail.brief.height} @ {detail.brief.fps}fps
                      </span>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Loop: </span>
                      <span className="font-medium">
                        {detail.brief.loop_required ? "Required" : "Optional"}
                      </span>
                    </div>
                  </div>
                </>
              ) : (
                <p className="text-muted-foreground">
                  No Creative Brief attached to this asset.
                </p>
              )}
            </CardContent>
          </Card>

          {/* Quality Control Report */}
          <Card>
            <CardHeader className="flex flex-row items-start justify-between gap-2 pb-2">
              <div>
                <CardTitle className="flex items-center gap-2 text-base">
                  <ShieldCheck className="h-4 w-4" />
                  Quality Control
                </CardTitle>
                <CardDescription>
                  Technical QC (automated) is strictly separated from Visual QC (manual).
                </CardDescription>
              </div>
              <Button
                size="sm"
                variant="outline"
                disabled={runningQc}
                onClick={() => void handleRerunQC()}
              >
                {runningQc ? "Running..." : "Re-run QC"}
              </Button>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-2">
                <div className="rounded-md border p-2.5">
                  <p className="text-muted-foreground">Technical QC</p>
                  <Badge
                    className="mt-1 uppercase"
                    variant={
                      qc?.technical_status === "passed"
                        ? "default"
                        : qc?.technical_status === "failed"
                        ? "destructive"
                        : "secondary"
                    }
                  >
                    {qc?.technical_status ?? "pending"}
                  </Badge>
                </div>
                <div className="rounded-md border p-2.5">
                  <p className="text-muted-foreground">Visual QC (Manual)</p>
                  <Badge
                    className="mt-1 uppercase"
                    variant={
                      qc?.visual_status === "passed"
                        ? "default"
                        : qc?.visual_status === "failed"
                        ? "destructive"
                        : "outline"
                    }
                  >
                    {qc?.visual_status ?? "not_checked"}
                  </Badge>
                </div>
              </div>

              {qc ? (
                <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 border-t pt-3">
                  <dt className="text-muted-foreground">File Existence</dt>
                  <dd className="font-mono">{qc.file_exists ? "passed" : "failed"}</dd>
                  <dt className="text-muted-foreground">File Readability</dt>
                  <dd className="font-mono">{qc.file_readable ? "passed" : "failed"}</dd>
                  <dt className="text-muted-foreground">Duration</dt>
                  <dd className="font-mono">{qc.duration_seconds ?? "—"}s</dd>
                  <dt className="text-muted-foreground">Resolution</dt>
                  <dd className="font-mono">
                    {qc.width && qc.height ? `${qc.width}x${qc.height}` : "—"}
                  </dd>
                  <dt className="text-muted-foreground">FPS</dt>
                  <dd className="font-mono">{qc.fps ?? "—"}</dd>
                  <dt className="text-muted-foreground">Codec</dt>
                  <dd className="font-mono">{qc.codec ?? "—"}</dd>
                  <dt className="text-muted-foreground">Container</dt>
                  <dd className="truncate font-mono">{qc.container_format ?? "—"}</dd>
                  <dt className="text-muted-foreground">File Size</dt>
                  <dd className="font-mono">{formatBytes(qc.file_size_bytes)}</dd>
                  <dt className="text-muted-foreground">Audio Stream</dt>
                  <dd className="font-mono">
                    {qc.has_audio_stream === null
                      ? "—"
                      : qc.has_audio_stream
                      ? "present"
                      : "none (silent)"}
                  </dd>
                </dl>
              ) : (
                <p className="text-muted-foreground">No Technical QC report recorded yet.</p>
              )}

              {qc && qc.errors.length > 0 ? (
                <div className="rounded-md border border-destructive/40 bg-destructive/10 p-2 text-destructive">
                  <p className="font-medium">QC Errors:</p>
                  <ul className="list-disc pl-4">
                    {qc.errors.map((err) => (
                      <li key={err}>{err}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {qc && qc.warnings.length > 0 ? (
                <div className="rounded-md border border-amber-500/40 bg-amber-500/10 p-2 text-amber-800 dark:text-amber-300">
                  <p className="font-medium">QC Warnings:</p>
                  <ul className="list-disc pl-4">
                    {qc.warnings.map((w) => (
                      <li key={w}>{w}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              <p className="text-[11px] text-muted-foreground">
                Visual originality, artifact inspection, and seamless-loop verification
                require manual playback review.
              </p>
            </CardContent>
          </Card>

          {/* Metadata Studio Editor */}
          <Card>
            <CardHeader className="pb-2">
              <div className="flex items-center justify-between">
                <CardTitle className="text-base">Metadata Studio</CardTitle>
                <Badge variant="outline" className="uppercase text-[10px]">
                  {detail.metadata?.status ?? "missing"}
                </Badge>
              </div>
              <CardDescription>
                Editable draft for Adobe Stock &amp; Pond5 before approval.
              </CardDescription>
            </CardHeader>
            <CardContent>
              {detail.metadata ? (
                <form onSubmit={handleSaveMetadata} className="space-y-3 text-xs">
                  {(localMetaWarnings.length > 0 ||
                    detail.metadata_validation_issues.length > 0) && (
                    <div className="rounded-md border border-amber-500/40 bg-amber-500/10 p-2 text-amber-800 dark:text-amber-300">
                      <p className="font-medium">Metadata Validation Warnings:</p>
                      <ul className="list-disc pl-4">
                        {Array.from(
                          new Set([
                            ...localMetaWarnings,
                            ...detail.metadata_validation_issues,
                          ])
                        ).map((w) => (
                          <li key={w}>{w}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  <div className="space-y-1">
                    <label className="font-medium" htmlFor="meta-title">
                      Title *
                    </label>
                    <input
                      id="meta-title"
                      disabled={!isMetadataEditable}
                      value={metaTitle}
                      onChange={(e) => setMetaTitle(e.target.value)}
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="font-medium" htmlFor="meta-desc">
                      Description *
                    </label>
                    <textarea
                      id="meta-desc"
                      rows={3}
                      disabled={!isMetadataEditable}
                      value={metaDesc}
                      onChange={(e) => setMetaDesc(e.target.value)}
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                    />
                  </div>

                  <div className="space-y-1">
                    <label className="font-medium" htmlFor="meta-keywords">
                      Keywords (comma-separated) *
                    </label>
                    <textarea
                      id="meta-keywords"
                      rows={2}
                      disabled={!isMetadataEditable}
                      value={metaKeywordsText}
                      onChange={(e) => setMetaKeywordsText(e.target.value)}
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
                    />
                  </div>

                  {/* Adobe Stock */}
                  <div className="space-y-2 rounded-md border p-2.5">
                    <p className="font-semibold">Adobe Stock Metadata</p>
                    <input
                      aria-label="Adobe Stock draft title"
                      disabled={!isMetadataEditable}
                      value={adobeTitle}
                      onChange={(e) => setAdobeTitle(e.target.value)}
                      placeholder="Adobe Stock title"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                    <input
                      aria-label="Adobe Stock suggested category"
                      disabled={!isMetadataEditable}
                      value={adobeCategory}
                      onChange={(e) => setAdobeCategory(e.target.value)}
                      placeholder="Suggested category"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                    <input
                      aria-label="Adobe Stock notes"
                      disabled={!isMetadataEditable}
                      value={adobeNotes}
                      onChange={(e) => setAdobeNotes(e.target.value)}
                      placeholder="Manual submission notes"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                  </div>

                  {/* Pond5 */}
                  <div className="space-y-2 rounded-md border p-2.5">
                    <p className="font-semibold">Pond5 Metadata</p>
                    <input
                      aria-label="Pond5 draft title"
                      disabled={!isMetadataEditable}
                      value={pond5Title}
                      onChange={(e) => setPond5Title(e.target.value)}
                      placeholder="Pond5 title"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                    <input
                      aria-label="Pond5 suggested category"
                      disabled={!isMetadataEditable}
                      value={pond5Category}
                      onChange={(e) => setPond5Category(e.target.value)}
                      placeholder="Suggested category"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                    <input
                      aria-label="Pond5 notes"
                      disabled={!isMetadataEditable}
                      value={pond5Notes}
                      onChange={(e) => setPond5Notes(e.target.value)}
                      placeholder="Manual submission notes"
                      className="w-full rounded border bg-background px-2 py-1 text-xs"
                    />
                  </div>

                  {isMetadataEditable ? (
                    <Button
                      type="submit"
                      size="sm"
                      disabled={savingMeta}
                      className="w-full gap-1.5"
                    >
                      <Save className="h-3.5 w-3.5" />
                      {savingMeta ? "Saving Metadata..." : "Save Metadata Draft"}
                    </Button>
                  ) : (
                    <p className="text-[11px] text-muted-foreground">
                      Metadata is locked for this approved version to preserve audit
                      integrity.
                    </p>
                  )}
                </form>
              ) : (
                <p className="text-xs text-muted-foreground">
                  No metadata draft generated yet. Run Technical QC to generate a
                  draft.
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Decision Dialog Modal */}
      {activeDialog ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle className="text-base">
                {activeDialog === "approve"
                  ? `Confirm Approval — v${detail.version_number}`
                  : activeDialog === "reject"
                  ? `Reject Version — v${detail.version_number}`
                  : `Request Revision — v${detail.version_number}`}
              </CardTitle>
              <CardDescription>
                {activeDialog === "approve"
                  ? "Approval applies strictly to this exact asset version and copies the render to approved storage."
                  : activeDialog === "reject"
                  ? "A clear rejection reason is required. Rejected versions cannot become READY_TO_UPLOAD."
                  : "A revision note is required so the next render version addresses your feedback."}
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium" htmlFor="visual-qc-select">
                  Manual Visual QC Assessment (optional)
                </label>
                <select
                  id="visual-qc-select"
                  value={visualQcChoice}
                  onChange={(e) =>
                    setVisualQcChoice(
                      e.target.value as "not_checked" | "passed" | "failed"
                    )
                  }
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  <option value="not_checked">not_checked (leave unchecked)</option>
                  <option value="passed">passed (visually inspected by human)</option>
                  <option value="failed">failed (visual defect found)</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="text-xs font-medium" htmlFor="decision-note">
                  {activeDialog === "approve"
                    ? "Approval Notes (optional)"
                    : activeDialog === "reject"
                    ? "Rejection Reason (required) *"
                    : "Revision Note (required) *"}
                </label>
                <textarea
                  id="decision-note"
                  rows={3}
                  value={decisionNote}
                  onChange={(e) => setDecisionNote(e.target.value)}
                  placeholder={
                    activeDialog === "approve"
                      ? "Optional notes for audit log..."
                      : activeDialog === "reject"
                      ? "Explain why this version is rejected (min. 3 characters)..."
                      : "Describe what needs to change in the next version (min. 3 characters)..."
                  }
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="ghost"
                  disabled={submittingDecision}
                  onClick={() => setActiveDialog(null)}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  variant={activeDialog === "reject" ? "destructive" : "default"}
                  disabled={
                    submittingDecision ||
                    (activeDialog !== "approve" && decisionNote.trim().length < 3)
                  }
                  onClick={() => void handleConfirmDecision()}
                >
                  {submittingDecision
                    ? "Submitting..."
                    : activeDialog === "approve"
                    ? "Confirm Approve"
                    : activeDialog === "reject"
                    ? "Confirm Reject"
                    : "Submit Revision Request"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
