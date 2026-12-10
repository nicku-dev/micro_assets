"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  Download,
  Eye,
  Film,
  Package,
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
  exportVersionPackage,
  fetchAssets,
  resolveMediaUrl,
  type AssetLibraryItem,
  type ExportPackageResponse,
} from "@/lib/api";

export function AssetLibraryWorkspace() {
  const [items, setItems] = useState<AssetLibraryItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 12;

  const [query, setQuery] = useState("");
  const [stateFilter, setStateFilter] = useState("ALL");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exportingId, setExportingId] = useState<string | null>(null);
  const [latestExport, setLatestExport] = useState<ExportPackageResponse | null>(
    null
  );

  const loadAssets = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchAssets({
        q: query || undefined,
        state: stateFilter,
        page,
        page_size: pageSize,
      });
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load asset library.");
    } finally {
      setLoading(false);
    }
  }, [page, query, stateFilter]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadAssets();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadAssets]);

  const handleExport = async (versionId: string) => {
    setExportingId(versionId);
    setError(null);
    try {
      const pkg = await exportVersionPackage(versionId);
      setLatestExport(pkg);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export package.");
    } finally {
      setExportingId(null);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Asset Library</h2>
          <p className="text-sm text-muted-foreground">
            Browse versioned motion assets and export manual-upload ZIP packages
            for approved versions.
          </p>
        </div>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void loadAssets()}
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

      {latestExport ? (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            Export ready: <code className="font-mono text-xs">{latestExport.export_path}</code> (
            {latestExport.included_files.join(", ")})
          </span>
          <a
            href={resolveMediaUrl(latestExport.download_url) ?? "#"}
            download
            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground"
          >
            <Download className="h-3.5 w-3.5" />
            Download ZIP
          </a>
        </div>
      ) : null}

      {/* Filters */}
      <Card>
        <CardContent className="grid gap-3 pt-6 md:grid-cols-2">
          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              value={query}
              onChange={(e) => {
                setPage(1);
                setQuery(e.target.value);
              }}
              placeholder="Search title, slug, category..."
              className="w-full rounded-md border bg-background py-2 pl-8 pr-3 text-sm"
            />
          </div>
          <select
            aria-label="Filter assets by workflow state"
            value={stateFilter}
            onChange={(e) => {
              setPage(1);
              setStateFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="ALL">All Workflow States</option>
            <option value="APPROVED">APPROVED</option>
            <option value="READY_TO_UPLOAD">READY_TO_UPLOAD</option>
            <option value="UPLOADED">UPLOADED</option>
            <option value="NEEDS_REVIEW">NEEDS_REVIEW</option>
            <option value="REVISION_REQUIRED">REVISION_REQUIRED</option>
            <option value="REJECTED">REJECTED</option>
            <option value="FAILED">FAILED</option>
          </select>
        </CardContent>
      </Card>

      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-64 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center text-sm text-muted-foreground">
            No assets found in this filter. Produce a render in Production Queue to
            populate your Asset Library.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {items.map((asset) => {
            const thumb = resolveMediaUrl(asset.thumbnail_url);
            return (
              <Card key={asset.id} className="flex flex-col overflow-hidden">
                <div className="relative aspect-video w-full bg-muted">
                  {thumb ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={thumb}
                      alt={asset.title}
                      className="h-full w-full object-cover"
                    />
                  ) : (
                    <div className="flex h-full w-full items-center justify-center text-muted-foreground">
                      <Film className="h-8 w-8" />
                    </div>
                  )}
                  <div className="absolute left-2 top-2 flex gap-1.5">
                    <Badge variant="secondary" className="font-mono text-xs">
                      v{asset.current_version_number} ({asset.version_count} total)
                    </Badge>
                    <Badge className="text-xs">{asset.state}</Badge>
                  </div>
                </div>
                <CardHeader className="pb-2">
                  <CardTitle className="truncate text-base">{asset.title}</CardTitle>
                  <CardDescription className="font-mono text-[11px]">
                    {asset.category} · {asset.slug}
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex flex-1 flex-col justify-between space-y-3 text-xs">
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant="outline">QC: {asset.technical_qc_status}</Badge>
                    <Badge variant="outline">Meta: {asset.metadata_status}</Badge>
                  </div>

                  <div className="flex flex-wrap gap-2 pt-2">
                    {asset.latest_version_id ? (
                      <Link
                        href={`/review/${asset.latest_version_id}`}
                        className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md border px-2.5 py-1.5 font-medium hover:bg-muted"
                      >
                        <Eye className="h-3.5 w-3.5" />
                        Inspect
                      </Link>
                    ) : null}
                    {asset.can_export && asset.latest_version_id ? (
                      <Button
                        size="sm"
                        disabled={exportingId === asset.latest_version_id}
                        onClick={() => void handleExport(asset.latest_version_id!)}
                        className="flex-1 gap-1.5"
                      >
                        <Package className="h-3.5 w-3.5" />
                        {exportingId === asset.latest_version_id
                          ? "Exporting..."
                          : "Export ZIP"}
                      </Button>
                    ) : null}
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          Showing {items.length} of {total} asset(s) (Page {page} of {totalPages})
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

