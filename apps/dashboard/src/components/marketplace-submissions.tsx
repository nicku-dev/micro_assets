"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  Eye,
  Film,
  Plus,
  RefreshCw,
  Search,
  Send,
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
  acceptMarketplaceSubmission,
  createMarketplaceSubmission,
  fetchApprovedVersions,
  fetchMarketplaceSubmissions,
  rejectMarketplaceSubmission,
  resolveMediaUrl,
  submitMarketplaceSubmission,
  updateMarketplaceSubmission,
  type ApprovedVersionOption,
  type MarketplaceCode,
  type RejectionCategory,
  type SubmissionItem,
} from "@/lib/api";

const REJECTION_CATEGORIES: { value: RejectionCategory; label: string }[] = [
  { value: "TECHNICAL_QUALITY", label: "Technical Quality" },
  { value: "VISUAL_QUALITY", label: "Visual Quality" },
  { value: "COPYRIGHT_OR_RELEASE", label: "Copyright or Release" },
  { value: "METADATA_OR_KEYWORDS", label: "Metadata or Keywords" },
  { value: "COMMERCIAL_OR_CONTENT_POLICY", label: "Commercial / Content Policy" },
  { value: "OTHER", label: "Other" },
];

export function MarketplaceSubmissionsWorkspace() {
  const [approvedVersions, setApprovedVersions] = useState<ApprovedVersionOption[]>([]);
  const [items, setItems] = useState<SubmissionItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 15;

  // Filters
  const [query, setQuery] = useState("");
  const [mpFilter, setMpFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [sort, setSort] = useState("newest");

  // Create form
  const [versionId, setVersionId] = useState("");
  const [marketplace, setMarketplace] = useState<MarketplaceCode>("ADOBE_STOCK");
  const [itemIdInput, setItemIdInput] = useState("");
  const [notesInput, setNotesInput] = useState("");
  const [creating, setCreating] = useState(false);

  // Reject modal
  const [rejectTarget, setRejectTarget] = useState<SubmissionItem | null>(null);
  const [rejectReason, setRejectReason] = useState("");
  const [rejectCategory, setRejectCategory] =
    useState<RejectionCategory>("TECHNICAL_QUALITY");
  const [submittingAction, setSubmittingAction] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [approved, subList] = await Promise.all([
        fetchApprovedVersions(),
        fetchMarketplaceSubmissions({
          q: query || undefined,
          marketplace: mpFilter || undefined,
          status: statusFilter,
          sort,
          page,
          page_size: pageSize,
        }),
      ]);
      setApprovedVersions(approved);
      setItems(subList.items);
      setTotal(subList.total);
      if (!versionId && approved.length > 0) {
        setVersionId(approved[0].version_id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load submissions.");
    } finally {
      setLoading(false);
    }
  }, [mpFilter, page, query, sort, statusFilter, versionId]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadAll();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadAll]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!versionId) return;
    setCreating(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await createMarketplaceSubmission({
        asset_version_id: versionId,
        marketplace,
        marketplace_item_id: itemIdInput.trim() || undefined,
        notes: notesInput.trim() || undefined,
      });
      setSuccessMsg(
        `Created ${created.marketplace} submission (READY) for ${created.asset_title} v${created.version_number}.`
      );
      setItemIdInput("");
      setNotesInput("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create submission.");
    } finally {
      setCreating(false);
    }
  };

  const handleMarkSubmitted = async (sub: SubmissionItem) => {
    setSubmittingAction(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await submitMarketplaceSubmission(sub.id, {});
      setSuccessMsg(`Marked ${sub.asset_title} v${sub.version_number} (${sub.marketplace}) as SUBMITTED.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to mark submitted.");
    } finally {
      setSubmittingAction(false);
    }
  };

  const handleMarkInReview = async (sub: SubmissionItem) => {
    setSubmittingAction(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await updateMarketplaceSubmission(sub.id, { submission_status: "IN_REVIEW" });
      setSuccessMsg(`Updated ${sub.asset_title} v${sub.version_number} to IN_REVIEW.`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update status.");
    } finally {
      setSubmittingAction(false);
    }
  };

  const handleAccept = async (sub: SubmissionItem) => {
    setSubmittingAction(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await acceptMarketplaceSubmission(sub.id, {});
      setSuccessMsg(`Recorded ACCEPTED for ${sub.asset_title} v${sub.version_number} (${sub.marketplace}).`);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to accept submission.");
    } finally {
      setSubmittingAction(false);
    }
  };

  const handleConfirmReject = async () => {
    if (!rejectTarget) return;
    setSubmittingAction(true);
    setError(null);
    setSuccessMsg(null);
    try {
      await rejectMarketplaceSubmission(rejectTarget.id, {
        rejection_reason: rejectReason.trim(),
        rejection_category: rejectCategory,
      });
      setSuccessMsg(
        `Recorded REJECTED (${rejectCategory}) for ${rejectTarget.asset_title} v${rejectTarget.version_number}.`
      );
      setRejectTarget(null);
      setRejectReason("");
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reject submission.");
    } finally {
      setSubmittingAction(false);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  const statusBadgeVariant = (s: string) => {
    if (s === "ACCEPTED") return "default" as const;
    if (s === "REJECTED" || s === "WITHDRAWN") return "destructive" as const;
    return "secondary" as const;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Submission Manager
          </h2>
          <p className="text-sm text-muted-foreground">
            Track manual uploads of approved asset versions independently across
            Adobe Stock and Pond5.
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

      {/* Create Submission Form */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Create Marketplace Submission</CardTitle>
          <CardDescription>
            Only approved asset versions are eligible. Each version can be submitted
            independently to Adobe Stock and Pond5.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleCreate} className="grid gap-4 md:grid-cols-4">
            <div className="space-y-1.5 md:col-span-2">
              <label className="text-xs font-medium" htmlFor="sub-version">
                Approved Asset Version *
              </label>
              <select
                id="sub-version"
                required
                value={versionId}
                onChange={(e) => setVersionId(e.target.value)}
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              >
                {approvedVersions.length === 0 ? (
                  <option value="">
                    No approved versions yet — approve one in Review Center
                  </option>
                ) : (
                  approvedVersions.map((v) => (
                    <option key={v.version_id} value={v.version_id}>
                      {v.asset_title} v{v.version_number} ({v.state})
                      {v.existing_marketplaces.length > 0
                        ? ` — on ${v.existing_marketplaces.join(", ")}`
                        : ""}
                    </option>
                  ))
                )}
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="sub-mp">
                Marketplace *
              </label>
              <select
                id="sub-mp"
                value={marketplace}
                onChange={(e) => setMarketplace(e.target.value as MarketplaceCode)}
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              >
                <option value="ADOBE_STOCK">Adobe Stock</option>
                <option value="POND5">Pond5</option>
              </select>
            </div>
            <div className="space-y-1.5">
              <label className="text-xs font-medium" htmlFor="sub-item-id">
                Marketplace Item ID (optional)
              </label>
              <input
                id="sub-item-id"
                value={itemIdInput}
                onChange={(e) => setItemIdInput(e.target.value)}
                placeholder="e.g. AS-991204"
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
            </div>
            <div className="space-y-1.5 md:col-span-3">
              <label className="text-xs font-medium" htmlFor="sub-notes">
                Notes (optional)
              </label>
              <input
                id="sub-notes"
                value={notesInput}
                onChange={(e) => setNotesInput(e.target.value)}
                placeholder="Manual upload notes or export package reference..."
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
            </div>
            <div className="flex items-end">
              <Button
                type="submit"
                disabled={creating || approvedVersions.length === 0}
                className="w-full gap-1.5"
              >
                <Plus className="h-4 w-4" />
                {creating ? "Creating..." : "Create Submission"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Filters */}
      <Card>
        <CardContent className="grid gap-3 pt-6 md:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              value={query}
              onChange={(e) => {
                setPage(1);
                setQuery(e.target.value);
              }}
              placeholder="Search title or item ID..."
              className="w-full rounded-md border bg-background py-2 pl-8 pr-3 text-sm"
            />
          </div>
          <select
            aria-label="Filter by marketplace"
            value={mpFilter}
            onChange={(e) => {
              setPage(1);
              setMpFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All Marketplaces</option>
            <option value="ADOBE_STOCK">Adobe Stock</option>
            <option value="POND5">Pond5</option>
          </select>
          <select
            aria-label="Filter by submission status"
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="ALL">All Statuses</option>
            <option value="READY">READY</option>
            <option value="SUBMITTED">SUBMITTED</option>
            <option value="IN_REVIEW">IN_REVIEW</option>
            <option value="ACCEPTED">ACCEPTED</option>
            <option value="REJECTED">REJECTED</option>
            <option value="WITHDRAWN">WITHDRAWN</option>
          </select>
          <select
            aria-label="Sort submissions"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="title">Asset Title (A–Z)</option>
          </select>
        </CardContent>
      </Card>

      {/* Submissions List */}
      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            No marketplace submissions found matching your filters.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((sub) => {
            const thumb = resolveMediaUrl(sub.thumbnail_url);
            return (
              <Card key={sub.id}>
                <CardContent className="flex flex-wrap items-center justify-between gap-4 py-4">
                  <div className="flex items-center gap-3 min-w-0">
                    <div className="h-14 w-24 shrink-0 overflow-hidden rounded bg-muted">
                      {thumb ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={thumb}
                          alt={sub.asset_title}
                          className="h-full w-full object-cover"
                        />
                      ) : (
                        <div className="flex h-full w-full items-center justify-center text-muted-foreground">
                          <Film className="h-5 w-5" />
                        </div>
                      )}
                    </div>
                    <div className="min-w-0 space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <p className="truncate font-medium">{sub.asset_title}</p>
                        <Badge variant="outline" className="font-mono text-[10px]">
                          v{sub.version_number}
                        </Badge>
                        <Badge variant="secondary" className="text-[10px]">
                          {sub.marketplace === "ADOBE_STOCK" ? "Adobe Stock" : "Pond5"}
                        </Badge>
                        <Badge
                          variant={statusBadgeVariant(sub.submission_status)}
                          className="text-[10px]"
                        >
                          {sub.submission_status}
                        </Badge>
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Item ID: {sub.marketplace_item_id ?? "—"} · Submitted:{" "}
                        {sub.submission_date
                          ? new Date(sub.submission_date).toLocaleDateString()
                          : "Not yet"}
                      </p>
                      {sub.rejection_reason ? (
                        <p className="flex items-center gap-1 text-xs text-destructive">
                          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                          <span>
                            [{sub.rejection_category ?? "OTHER"}] {sub.rejection_reason}
                          </span>
                        </p>
                      ) : null}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {sub.submission_status === "READY" ? (
                      <Button
                        size="sm"
                        disabled={submittingAction}
                        onClick={() => void handleMarkSubmitted(sub)}
                        className="gap-1"
                      >
                        <Send className="h-3.5 w-3.5" />
                        Mark Submitted
                      </Button>
                    ) : null}
                    {sub.submission_status === "SUBMITTED" ? (
                      <Button
                        size="sm"
                        variant="outline"
                        disabled={submittingAction}
                        onClick={() => void handleMarkInReview(sub)}
                      >
                        In Review
                      </Button>
                    ) : null}
                    {(sub.submission_status === "SUBMITTED" ||
                      sub.submission_status === "IN_REVIEW") ? (
                      <>
                        <Button
                          size="sm"
                          disabled={submittingAction}
                          onClick={() => void handleAccept(sub)}
                          className="gap-1"
                        >
                          <CheckCircle2 className="h-3.5 w-3.5" />
                          Accept
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          disabled={submittingAction}
                          onClick={() => {
                            setRejectTarget(sub);
                            setRejectReason("");
                            setRejectCategory("TECHNICAL_QUALITY");
                          }}
                          className="gap-1"
                        >
                          <XCircle className="h-3.5 w-3.5" />
                          Reject
                        </Button>
                      </>
                    ) : null}
                    <Link
                      href={`/marketplace/submissions/${sub.id}`}
                      className="inline-flex items-center gap-1 rounded-md border px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                    >
                      <Eye className="h-3.5 w-3.5" />
                      Detail
                    </Link>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          Showing {items.length} of {total} submission(s) (Page {page} of {totalPages})
        </span>
        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
          >
            Previous
          </Button>
          <Button
            size="sm"
            variant="outline"
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
          >
            Next
          </Button>
        </div>
      </div>

      {/* Reject Modal */}
      {rejectTarget ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
        >
          <Card className="w-full max-w-md">
            <CardHeader>
              <CardTitle className="text-base">
                Record Rejection — {rejectTarget.asset_title} v{rejectTarget.version_number}
              </CardTitle>
              <CardDescription>
                Marketplace: {rejectTarget.marketplace}. Original rejection reason
                is preserved for analytics.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5">
                <label className="text-xs font-medium" htmlFor="rej-cat">
                  Rejection Category *
                </label>
                <select
                  id="rej-cat"
                  value={rejectCategory}
                  onChange={(e) =>
                    setRejectCategory(e.target.value as RejectionCategory)
                  }
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  {REJECTION_CATEGORIES.map((c) => (
                    <option key={c.value} value={c.value}>
                      {c.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-xs font-medium" htmlFor="rej-reason">
                  Rejection Reason (required) *
                </label>
                <textarea
                  id="rej-reason"
                  rows={3}
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  placeholder="Paste or summarize the marketplace reviewer reason..."
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="flex justify-end gap-2">
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setRejectTarget(null)}
                >
                  Cancel
                </Button>
                <Button
                  size="sm"
                  variant="destructive"
                  disabled={submittingAction || rejectReason.trim().length < 3}
                  onClick={() => void handleConfirmReject()}
                >
                  {submittingAction ? "Saving..." : "Record Rejection"}
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}

