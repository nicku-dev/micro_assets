"use client";

import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { AlertCircle, CheckCircle2, Plus, Search } from "lucide-react";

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
  createBrief,
  fetchBriefs,
  fetchIdeas,
  type CreativeBriefItem,
  type IdeaItem,
} from "@/lib/api";

export function CreativeBriefsWorkspace() {
  const searchParams = useSearchParams();
  const initialIdeaId = searchParams.get("ideaId") ?? "";

  const [ideas, setIdeas] = useState<IdeaItem[]>([]);
  const [briefs, setBriefs] = useState<CreativeBriefItem[]>([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Brief form state
  const [ideaId, setIdeaId] = useState(initialIdeaId);
  const [title, setTitle] = useState("");
  const [concept, setConcept] = useState("");
  const [visualStyle, setVisualStyle] = useState("Minimal Abstract Gradient");
  const [paletteText, setPaletteText] = useState("#0F172A, #14B8A6, #6366F1");
  const [motionType, setMotionType] = useState("Slow Organic Drift");
  const [durationSeconds, setDurationSeconds] = useState(10);
  const [width, setWidth] = useState(1920);
  const [height, setHeight] = useState(1080);
  const [fps, setFps] = useState(30);
  const [aspectRatio, setAspectRatio] = useState("16:9");
  const [loopRequired, setLoopRequired] = useState(true);
  const [outputFormat, setOutputFormat] = useState("mp4");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ideaData, briefData] = await Promise.all([
        fetchIdeas({ page: 1, page_size: 100 }),
        fetchBriefs({ q: query || undefined, page: 1, page_size: 50 }),
      ]);
      setIdeas(ideaData.items);
      setBriefs(briefData.items);
      if (!ideaId && ideaData.items.length > 0) {
        setIdeaId(ideaData.items[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load briefs.");
    } finally {
      setLoading(false);
    }
  }, [ideaId, query]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadData();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadData]);

  const applyPreset = (w: number, h: number, ratio: string) => {
    setWidth(w);
    setHeight(h);
    setAspectRatio(ratio);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ideaId) {
      setError("Please create and select an Idea first.");
      return;
    }
    setSubmitting(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await createBrief({
        idea_id: ideaId,
        title,
        concept,
        visual_style: visualStyle,
        color_palette: paletteText
          .split(",")
          .map((c) => c.trim())
          .filter(Boolean),
        motion_type: motionType,
        duration_seconds: Number(durationSeconds),
        width: Number(width),
        height: Number(height),
        fps: Number(fps),
        aspect_ratio: aspectRatio,
        loop_required: loopRequired,
        output_format: outputFormat,
      });
      setBriefs((prev) => [created, ...prev]);
      setSuccessMsg(`Created Creative Brief "${created.title}". Idea marked BRIEF_READY.`);
      setTitle("");
      setConcept("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create creative brief.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight">Creative Briefs</h2>
        <p className="text-sm text-muted-foreground">
          Define visual direction and exact technical render specifications before
          sending concepts to production.
        </p>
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

      <Card>
        <CardHeader>
          <CardTitle className="text-base">New Creative Brief</CardTitle>
          <CardDescription>
            Width and height must be even numbers for H.264/yuv420p encoding.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-4 md:grid-cols-2">
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-idea">
                  Linked Idea *
                </label>
                <select
                  id="brief-idea"
                  required
                  value={ideaId}
                  onChange={(e) => setIdeaId(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  {ideas.length === 0 ? (
                    <option value="">No ideas yet — create one in Idea Research</option>
                  ) : (
                    ideas.map((idea) => (
                      <option key={idea.id} value={idea.id}>
                        {idea.title} ({idea.niche})
                      </option>
                    ))
                  )}
                </select>
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-title">
                  Brief Title *
                </label>
                <input
                  id="brief-title"
                  required
                  minLength={2}
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. Aurora Silk 1080p 10s Seamless Loop"
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="text-sm font-medium" htmlFor="brief-concept">
                Concept *
              </label>
              <textarea
                id="brief-concept"
                required
                minLength={4}
                rows={2}
                value={concept}
                onChange={(e) => setConcept(e.target.value)}
                placeholder="Describe motion rhythm, composition, negative space, and mood..."
                className="w-full rounded-md border bg-background px-3 py-2 text-sm"
              />
            </div>

            <div className="grid gap-4 md:grid-cols-3">
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-style">
                  Visual Style *
                </label>
                <input
                  id="brief-style"
                  required
                  value={visualStyle}
                  onChange={(e) => setVisualStyle(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-motion">
                  Motion Type *
                </label>
                <input
                  id="brief-motion"
                  required
                  value={motionType}
                  onChange={(e) => setMotionType(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-palette">
                  Color Palette (comma-separated)
                </label>
                <input
                  id="brief-palette"
                  value={paletteText}
                  onChange={(e) => setPaletteText(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm font-mono"
                />
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <span className="text-muted-foreground">Resolution presets:</span>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => applyPreset(1920, 1080, "16:9")}
              >
                1080p (16:9)
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => applyPreset(3840, 2160, "16:9")}
              >
                4K UHD (16:9)
              </Button>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => applyPreset(1080, 1920, "9:16")}
              >
                Vertical HD (9:16)
              </Button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-6">
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-width">
                  Width
                </label>
                <input
                  id="brief-width"
                  type="number"
                  step={2}
                  min={320}
                  value={width}
                  onChange={(e) => setWidth(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-height">
                  Height
                </label>
                <input
                  id="brief-height"
                  type="number"
                  step={2}
                  min={240}
                  value={height}
                  onChange={(e) => setHeight(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-fps">
                  FPS
                </label>
                <input
                  id="brief-fps"
                  type="number"
                  min={12}
                  max={120}
                  value={fps}
                  onChange={(e) => setFps(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-duration">
                  Duration (s)
                </label>
                <input
                  id="brief-duration"
                  type="number"
                  step={1}
                  min={1}
                  max={300}
                  value={durationSeconds}
                  onChange={(e) => setDurationSeconds(Number(e.target.value))}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-aspect">
                  Aspect Ratio
                </label>
                <input
                  id="brief-aspect"
                  value={aspectRatio}
                  onChange={(e) => setAspectRatio(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="brief-format">
                  Format
                </label>
                <select
                  id="brief-format"
                  value={outputFormat}
                  onChange={(e) => setOutputFormat(e.target.value)}
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                >
                  <option value="mp4">MP4 (H.264)</option>
                  <option value="mov">MOV (ProRes)</option>
                </select>
              </div>
            </div>

            <div className="flex items-center justify-between gap-4 pt-1">
              <label className="inline-flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={loopRequired}
                  onChange={(e) => setLoopRequired(e.target.checked)}
                />
                Seamless loop required
              </label>
              <Button
                type="submit"
                disabled={submitting || ideas.length === 0}
                className="gap-1.5"
              >
                <Plus className="h-4 w-4" />
                {submitting ? "Creating..." : "Create Creative Brief"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {/* Briefs List */}
      <Card>
        <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
          <div>
            <CardTitle className="text-base">Saved Creative Briefs</CardTitle>
            <CardDescription>{briefs.length} brief(s) configured</CardDescription>
          </div>
          <div className="relative w-64">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search briefs..."
              className="w-full rounded-md border bg-background py-1.5 pl-8 pr-3 text-sm"
            />
          </div>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="h-20 animate-pulse rounded bg-muted" />
          ) : briefs.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No creative briefs created yet.
            </p>
          ) : (
            <div className="space-y-3">
              {briefs.map((brief) => (
                <div key={brief.id} className="rounded-lg border p-4 space-y-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <p className="font-medium">{brief.title}</p>
                      <p className="text-xs text-muted-foreground">
                        Idea: {brief.idea_title ?? brief.idea_id} · Style:{" "}
                        {brief.visual_style} · Motion: {brief.motion_type}
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      <Badge variant="outline" className="font-mono text-xs">
                        {brief.width}x{brief.height}
                      </Badge>
                      <Badge variant="outline" className="font-mono text-xs">
                        {brief.fps} fps · {brief.duration_seconds}s
                      </Badge>
                      <Badge variant="secondary" className="text-xs uppercase">
                        {brief.output_format}
                      </Badge>
                      {brief.loop_required ? (
                        <Badge variant="default" className="text-xs">
                          Loop
                        </Badge>
                      ) : null}
                    </div>
                  </div>
                  <p className="text-sm text-muted-foreground">{brief.concept}</p>
                  {brief.color_palette.length > 0 ? (
                    <div className="flex flex-wrap items-center gap-2 pt-1">
                      {brief.color_palette.map((color) => (
                        <span
                          key={color}
                          className="inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-xs"
                        >
                          <span
                            className="h-2.5 w-2.5 rounded-full border"
                            style={{ backgroundColor: color }}
                          />
                          {color}
                        </span>
                      ))}
                    </div>
                  ) : null}
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

