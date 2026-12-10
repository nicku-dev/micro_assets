"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { Check, FileText, Plus, Search } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchIdeas, updateIdea, type IdeaItem } from "@/lib/api";

export function IdeaLibrary() {
  const [items, setItems] = useState<IdeaItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 10;

  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [priorityFilter, setPriorityFilter] = useState("");
  const [selectedFilter, setSelectedFilter] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  const loadIdeas = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchIdeas({
        q: query || undefined,
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        selected: selectedFilter || undefined,
        page,
        page_size: pageSize,
      });
      setItems(data.items);
      setTotal(data.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ideas.");
    } finally {
      setLoading(false);
    }
  }, [page, priorityFilter, query, selectedFilter, statusFilter]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadIdeas();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadIdeas]);

  const handleToggleSelect = async (idea: IdeaItem) => {
    setUpdatingId(idea.id);
    try {
      const updated = await updateIdea(idea.id, { selected: !idea.selected });
      setItems((prev) => prev.map((it) => (it.id === idea.id ? updated : it)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update selection.");
    } finally {
      setUpdatingId(null);
    }
  };

  const handlePriorityChange = async (
    idea: IdeaItem,
    nextPriority: "low" | "medium" | "high"
  ) => {
    setUpdatingId(idea.id);
    try {
      const updated = await updateIdea(idea.id, { priority: nextPriority });
      setItems((prev) => prev.map((it) => (it.id === idea.id ? updated : it)));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update priority.");
    } finally {
      setUpdatingId(null);
    }
  };

  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Idea Library</h2>
          <p className="text-sm text-muted-foreground">
            Filter, prioritize, and select concepts to move into Creative Briefs.
          </p>
        </div>
        <Link
          href="/research"
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <Plus className="h-4 w-4" />
          New Idea / Research
        </Link>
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
              placeholder="Search title, niche, notes..."
              className="w-full rounded-md border bg-background py-2 pl-8 pr-3 text-sm"
            />
          </div>
          <select
            value={statusFilter}
            onChange={(e) => {
              setPage(1);
              setStatusFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All statuses</option>
            <option value="IDEA">IDEA</option>
            <option value="RESEARCHED">RESEARCHED</option>
            <option value="SELECTED">SELECTED</option>
            <option value="BRIEF_READY">BRIEF_READY</option>
            <option value="ARCHIVED">ARCHIVED</option>
          </select>
          <select
            value={priorityFilter}
            onChange={(e) => {
              setPage(1);
              setPriorityFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All priorities</option>
            <option value="high">High</option>
            <option value="medium">Medium</option>
            <option value="low">Low</option>
          </select>
          <select
            value={selectedFilter}
            onChange={(e) => {
              setPage(1);
              setSelectedFilter(e.target.value);
            }}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All selections</option>
            <option value="true">Selected only</option>
            <option value="false">Not selected</option>
          </select>
        </CardContent>
      </Card>

      {error ? (
        <div className="rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-lg bg-muted" />
          ))}
        </div>
      ) : items.length === 0 ? (
        <Card>
          <CardContent className="flex flex-col items-center justify-center py-12 text-center">
            <p className="text-sm font-medium">No ideas match your filters</p>
            <p className="mt-1 text-xs text-muted-foreground">
              Add a manual idea or generate concepts in Idea Research.
            </p>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((idea) => (
            <Card key={idea.id}>
              <CardHeader className="pb-3">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <CardTitle className="text-base">{idea.title}</CardTitle>
                    <CardDescription>
                      {idea.niche} · {idea.category}
                    </CardDescription>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant={idea.selected ? "default" : "outline"}>
                      {idea.status}
                    </Badge>
                    <select
                      aria-label={`Priority for ${idea.title}`}
                      value={idea.priority}
                      disabled={updatingId === idea.id}
                      onChange={(e) =>
                        void handlePriorityChange(
                          idea,
                          e.target.value as "low" | "medium" | "high"
                        )
                      }
                      className="rounded border bg-background px-2 py-1 text-xs"
                    >
                      <option value="low">Low</option>
                      <option value="medium">Medium</option>
                      <option value="high">High</option>
                    </select>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                {idea.research_notes ? (
                  <p className="text-sm text-muted-foreground">
                    {idea.research_notes}
                  </p>
                ) : null}

                {idea.keywords.length > 0 ? (
                  <div className="flex flex-wrap gap-1.5">
                    {idea.keywords.map((kw) => (
                      <Badge key={kw} variant="secondary" className="text-xs">
                        {kw}
                      </Badge>
                    ))}
                  </div>
                ) : null}

                <div className="flex flex-wrap items-center justify-between gap-2 border-t pt-3">
                  <span className="text-xs text-muted-foreground">
                    Briefs: {idea.brief_count} · Created{" "}
                    {new Date(idea.created_at).toLocaleDateString()}
                  </span>
                  <div className="flex items-center gap-2">
                    <Button
                      size="sm"
                      variant={idea.selected ? "default" : "outline"}
                      disabled={updatingId === idea.id}
                      onClick={() => void handleToggleSelect(idea)}
                      className="gap-1.5"
                    >
                      <Check className="h-3.5 w-3.5" />
                      {idea.selected ? "Selected" : "Select Idea"}
                    </Button>
                    <Link
                      href={`/briefs?ideaId=${idea.id}`}
                      className="inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1.5 text-xs font-medium hover:bg-muted"
                    >
                      <FileText className="h-3.5 w-3.5" />
                      Create Brief
                    </Link>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}

      {/* Pagination */}
      <div className="flex items-center justify-between text-sm text-muted-foreground">
        <span>
          Showing {items.length} of {total} ideas (Page {page} of {totalPages})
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

