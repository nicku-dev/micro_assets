"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  Eye,
  Film,
  RefreshCw,
  Search,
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
  fetchReviewQueue,
  resolveMediaUrl,
  type ReviewQueueItem,
} from "@/lib/api";

export function ReviewQueueWorkspace() {
  const [items, setItems] = useState<ReviewQueueItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 12;

  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("NEEDS_REVIEW");
  const [qcFilter, setQcFilter] = useState("");
  const [sort, setSort] = useState("newest");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadQueue = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchReviewQueue({
        q: query || undefined,
        status: statusFilter,
        qc_status: qcFilter || undefined,
        sort,
        page,
        page_size: pageSize,
      });
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load review queue."
      );
    } finally {
      setLoading(false);
    }
  }, [page, qcFilter, query, sort, statusFilter]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadQueue();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadQueue]);

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  const stateBadgeVariant = (state: string) => {
    if (state === "APPROVED" || state === "READY_TO_UPLOAD") return "default" as const;
    if (state === "REJECTED" || state === "FAILED") return "destructive" as const;
    return "secondary" as const;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Review Center</h2>
          <p className="text-sm text-muted-foreground">
            Inspect rendered asset versions, Technical QC reports, and Metadata
            drafts before making manual approval decisions.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void loadQueue()}
          disabled={loading}
          className="gap-1.5"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          Refresh Queue
        </Button>
      </div>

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
              placeholder="Search title, slug, asset ID..."
              className="w-full rounded-md border bg-background py-2 pl-8 pr-3 text-sm"
            />
          </div>
          <select
            aria-label="Filter by review status"
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="NEEDS_REVIEW">Awaiting Review (NEEDS_REVIEW)</option>
            <option value="ALL">All Versions</option>
            <option value="APPROVED">Approved</option>
            <option value="READY_TO_UPLOAD">Ready to Upload</option>
            <option value="REVISION_REQUIRED">Revision Required</option>
            <option value="REJECTED">Rejected</option>
            <option value="FAILED">QC / Render Failed</option>
          </select>
          <select
            aria-label="Filter by technical QC status"
            value={qcFilter}
            onChange={(e) => {
              setPage(1);
              setQcFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All Technical QC</option>
            <option value="passed">Technical QC Passed</option>
            <option value="failed">Technical QC Failed</option>
            <option value="pending">Technical QC Pending</option>
          </select>
          <select
            aria-label="Sort review queue"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="title">Title (A–Z)</option>
          </select>
        </CardContent>
      </Card>

      {error ? (
        <Card className="border-destructive/50">
          <CardContent className="flex flex-wrap items-center justify-between gap-3 py-4 text-sm text-destructive">
            <span className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              {error}
            </span>
            <Button size="sm" variant="outline" onClick={() => void loadQueue()}>
              Retry
            </Button>
          </CardContent>
        </Card>
      ) : null}

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-64 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-14 text-center">
            <CheckCircle2 className="mb-2 h-7 w-7 text-muted-foreground" />
            <p className="text-sm font-medium">No asset versions in this view</p>
            <p className="mt-1 max-w-md text-xs text-muted-foreground">
              Completed renders that pass Technical QC automatically appear in
              Awaiting Review. You can also switch the status filter to inspect
              previously reviewed versions.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((item) => {
            const thumb = resolveMediaUrl(item.thumbnail_url);
            return (
              <Card key={item.version_id} className="flex flex-col overflow-hidden">
                <div className="relative aspect-video w-full bg-muted">
                  {thumb ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={thumb}
                      alt={`${item.asset_title} v${item.version_number}`}
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full w-full flex-col items-center justify-center text-muted-foreground">
                      <Film className="h-8 w-8" />
                      <span className="mt-1 text-xs">No thumbnail</span>
                    </div>
                  )}
                  <div className="absolute left-2 top-2 flex gap-1.5">
                    <Badge variant="secondary" className="font-mono text-xs">
                      v{item.version_number}
                    </Badge>
                    <Badge variant={stateBadgeVariant(item.version_state)} className="text-xs">
                      {item.version_state}
                    </Badge>
                  </div>
                </div>

                <CardHeader className="pb-2">
                  <CardTitle className="truncate text-base">
                    {item.asset_title}
                  </CardTitle>
                  <CardDescription className="font-mono text-[11px]">
                    Asset ID: {item.asset_id.slice(0, 8)}… ·{" "}
                    {new Date(item.production_date).toLocaleDateString()}
                  </CardDescription>
                </CardHeader>

                <CardContent className="flex flex-1 flex-col justify-between space-y-3 text-xs">
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="outline" className="font-mono">
                      {item.width && item.height
                        ? `${item.width}x${item.height}`
                        : "—"}
                    </Badge>
                    <Badge variant="outline" className="font-mono">
                      {item.fps ? `${item.fps} fps` : "— fps"}
                    </Badge>
                    <Badge variant="outline" className="font-mono">
                      {item.duration_seconds !== null
                        ? `${item.duration_seconds}s`
                        : "— s"}
                    </Badge>
                  </div>

                  <div className="space-y-1 border-t pt-2">
                    <div className="flex items-center justify-between">
                      <span className="text-muted-foreground">Technical QC</span>
                      <Badge
                        variant={
                          item.technical_qc_status === "passed"
                            ? "default"
                            : item.technical_qc_status === "failed"
                            ? "destructive"
                            : "secondary"
                        }
                        className="text-[10px] uppercase"
                      >
                        {item.technical_qc_status}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-muted-foreground">Metadata</span>
                      <Badge variant="outline" className="text-[10px] uppercase">
                        {item.metadata_status}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-muted-foreground">Review</span>
                      <span className="font-medium">
                        {item.latest_review_decision ?? "pending"}
                      </span>
                    </div>
                  </div>

                  <Link
                    href={`/review/${item.version_id}`}
                    className="inline-flex w-full items-center justify-center gap-1.5 rounded-md bg-primary px-3 py-2 text-xs font-medium text-primary-foreground hover:bg-primary/90"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    Inspect &amp; Review v{item.version_number}
                  </Link>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          Showing {items.length} of {total} version(s) (Page {page} of {totalPages})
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
    </div>
  );
}
