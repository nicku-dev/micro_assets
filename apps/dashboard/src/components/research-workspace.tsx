"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Plus, Sparkles } from "lucide-react";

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
  createIdea,
  fetchProviderStatus,
  fetchResearchReports,
  runAIAssistResearch,
  type ProviderStatusResponse,
  type ResearchReportItem,
} from "@/lib/api";

type Mode = "manual" | "ai";

export function ResearchWorkspace() {
  const [mode, setMode] = useState<Mode>("manual");
  const [provider, setProvider] = useState<ProviderStatusResponse | null>(null);
  const [reports, setReports] = useState<ResearchReportItem[]>([]);
  const [loadingReports, setLoadingReports] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  // Manual Idea Form
  const [title, setTitle] = useState("");
  const [niche, setNiche] = useState("");
  const [category, setCategory] = useState("motion_video");
  const [priority, setPriority] = useState<"low" | "medium" | "high">("medium");
  const [keywordsText, setKeywordsText] = useState("");
  const [referencesText, setReferencesText] = useState("");
  const [notes, setNotes] = useState("");
  const [submittingManual, setSubmittingManual] = useState(false);

  // AI-Assisted Form
  const [aiTopic, setAiTopic] = useState("");
  const [aiNiche, setAiNiche] = useState("");
  const [aiNotes, setAiNotes] = useState("");
  const [runningAi, setRunningAi] = useState(false);
  const [latestReport, setLatestReport] = useState<ResearchReportItem | null>(null);
  const [savingConcept, setSavingConcept] = useState(false);

  const loadInitial = useCallback(async () => {
    setLoadingReports(true);
    try {
      const [statusData, reportList] = await Promise.all([
        fetchProviderStatus(),
        fetchResearchReports(20),
      ]);
      setProvider(statusData);
      setReports(reportList);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load research data.");
    } finally {
      setLoadingReports(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadInitial();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadInitial]);

  const handleManualSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setSubmittingManual(true);
    try {
      const created = await createIdea({
        title,
        category,
        niche,
        keywords: keywordsText
          .split(",")
          .map((k) => k.trim())
          .filter(Boolean),
        visual_references: referencesText
          .split(/\n|,/)
          .map((r) => r.trim())
          .filter(Boolean),
        research_notes: notes || undefined,
        priority,
      });
      setSuccessMsg(`Saved idea "${created.title}" to Idea Library.`);
      setTitle("");
      setNiche("");
      setKeywordsText("");
      setReferencesText("");
      setNotes("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create idea.");
    } finally {
      setSubmittingManual(false);
    }
  };

  const handleAiSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccessMsg(null);
    setRunningAi(true);
    try {
      const report = await runAIAssistResearch({
        topic: aiTopic,
        niche: aiNiche || undefined,
        notes: aiNotes || undefined,
        target_marketplaces: ["Adobe Stock", "Pond5"],
      });
      setLatestReport(report);
      setReports((prev) => [report, ...prev]);
      setSuccessMsg("Research report generated and saved to database.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to run AI research.");
    } finally {
      setRunningAi(false);
    }
  };

  const handleSaveConceptAsIdea = async (concept: string, report: ResearchReportItem) => {
    setSavingConcept(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await createIdea({
        title: concept.slice(0, 120),
        category: "motion_video",
        niche: report.niche_suggestions[0] ?? aiNiche ?? "abstract motion",
        keywords: report.suggested_keywords.slice(0, 12),
        visual_references: [],
        research_notes: `Generated from research report (${report.provider ?? "ai"}): ${
          report.competition_observations ?? ""
        }`,
        priority: "medium",
      });
      setSuccessMsg(`Saved concept as Idea "${created.title}".`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save concept as idea.");
    } finally {
      setSavingConcept(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Idea Research</h2>
          <p className="text-sm text-muted-foreground">
            Capture manual stock motion ideas or run provider-independent
            AI-assisted research.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            variant={mode === "manual" ? "default" : "outline"}
            size="sm"
            onClick={() => setMode("manual")}
          >
            Manual Input
          </Button>
          <Button
            variant={mode === "ai" ? "default" : "outline"}
            size="sm"
            onClick={() => setMode("ai")}
            className="gap-1.5"
          >
            <Sparkles className="h-4 w-4" />
            AI-Assisted
          </Button>
        </div>
      </div>

      {provider ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-muted/40 px-4 py-2.5 text-xs">
          <span className="text-muted-foreground">{provider.mode_description}</span>
          <Badge variant={provider.ai_configured ? "default" : "secondary"}>
            Provider: {provider.provider_name}
          </Badge>
        </div>
      ) : null}

      {error ? (
        <div className="flex items-center gap-2 rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      ) : null}

      {successMsg ? (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-emerald-500/40 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-700 dark:text-emerald-300">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            {successMsg}
          </span>
          <Link href="/ideas" className="font-medium underline">
            Open Idea Library
          </Link>
        </div>
      ) : null}

      {mode === "manual" ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Manual Idea Entry</CardTitle>
            <CardDescription>
              Works 100% offline without AI credentials. Saved directly to SQLite.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleManualSubmit} className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-sm font-medium" htmlFor="idea-title">
                    Idea Title *
                  </label>
                  <input
                    id="idea-title"
                    required
                    minLength={2}
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    placeholder="e.g. Calm Aurora Silk Gradient Loop"
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  />
                </div>
                <div className="space-y-1.5">
                  <label className="text-sm font-medium" htmlFor="idea-niche">
                    Niche *
                  </label>
                  <input
                    id="idea-niche"
                    required
                    minLength={2}
                    value={niche}
                    onChange={(e) => setNiche(e.target.value)}
                    placeholder="e.g. Corporate Presentation Backgrounds"
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  />
                </div>
              </div>

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <label className="text-sm font-medium" htmlFor="idea-category">
                    Category
                  </label>
                  <select
                    id="idea-category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  >
                    <option value="motion_video">Motion &amp; Stock Video</option>
                    <option value="abstract_background">Abstract Background</option>
                    <option value="transition">Transition</option>
                    <option value="motion_3d">3D Motion</option>
                  </select>
                </div>
                <div className="space-y-1.5">
                  <label className="text-sm font-medium" htmlFor="idea-priority">
                    Priority
                  </label>
                  <select
                    id="idea-priority"
                    value={priority}
                    onChange={(e) =>
                      setPriority(e.target.value as "low" | "medium" | "high")
                    }
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </select>
                </div>
              </div>

              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="idea-keywords">
                  Keywords (comma separated)
                </label>
                <input
                  id="idea-keywords"
                  value={keywordsText}
                  onChange={(e) => setKeywordsText(e.target.value)}
                  placeholder="abstract, gradient, seamless loop, minimal, corporate"
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="idea-refs">
                  Visual References (URLs or notes, one per line)
                </label>
                <textarea
                  id="idea-refs"
                  rows={2}
                  value={referencesText}
                  onChange={(e) => setReferencesText(e.target.value)}
                  placeholder="Optional reference links or palette inspiration"
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>

              <div className="space-y-1.5">
                <label className="text-sm font-medium" htmlFor="idea-notes">
                  Research Notes
                </label>
                <textarea
                  id="idea-notes"
                  rows={3}
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  placeholder="Observations on pacing, copy space, loop seam, commercial use cases..."
                  className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                />
              </div>

              <Button type="submit" disabled={submittingManual} className="gap-1.5">
                <Plus className="h-4 w-4" />
                {submittingManual ? "Saving..." : "Save Idea to Library"}
              </Button>
            </form>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">AI-Assisted Research</CardTitle>
              <CardDescription>
                Generates niche angles, motion concepts, keywords, and qualitative
                competition notes. Recommendations are NOT verified sales data.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleAiSubmit} className="space-y-4">
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-1.5">
                    <label className="text-sm font-medium" htmlFor="ai-topic">
                      Topic / Theme *
                    </label>
                    <input
                      id="ai-topic"
                      required
                      minLength={2}
                      value={aiTopic}
                      onChange={(e) => setAiTopic(e.target.value)}
                      placeholder="e.g. Minimal SaaS gradient waves"
                      className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                    />
                  </div>
                  <div className="space-y-1.5">
                    <label className="text-sm font-medium" htmlFor="ai-niche">
                      Target Niche (optional)
                    </label>
                    <input
                      id="ai-niche"
                      value={aiNiche}
                      onChange={(e) => setAiNiche(e.target.value)}
                      placeholder="e.g. Tech & Corporate Backgrounds"
                      className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                    />
                  </div>
                </div>
                <div className="space-y-1.5">
                  <label className="text-sm font-medium" htmlFor="ai-notes">
                    Additional Direction (optional)
                  </label>
                  <textarea
                    id="ai-notes"
                    rows={2}
                    value={aiNotes}
                    onChange={(e) => setAiNotes(e.target.value)}
                    placeholder="e.g. Slow 10s loop, dark mode friendly, Adobe Stock & Pond5"
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  />
                </div>
                <Button type="submit" disabled={runningAi} className="gap-1.5">
                  <Sparkles className="h-4 w-4" />
                  {runningAi ? "Generating Report..." : "Generate Research Report"}
                </Button>
              </form>
            </CardContent>
          </Card>

          {latestReport ? (
            <Card className="border-primary/40">
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <CardTitle className="text-base">Latest Generated Report</CardTitle>
                  <Badge variant="secondary">{latestReport.provider}</Badge>
                </div>
                <CardDescription>{latestReport.disclaimer}</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <p className="mb-1.5 font-medium">Niche Suggestions</p>
                  <div className="flex flex-wrap gap-1.5">
                    {latestReport.niche_suggestions.map((n) => (
                      <Badge key={n} variant="outline">
                        {n}
                      </Badge>
                    ))}
                  </div>
                </div>

                <div>
                  <p className="mb-1.5 font-medium">Motion Concepts</p>
                  <ul className="space-y-2">
                    {latestReport.motion_concepts.map((concept) => (
                      <li
                        key={concept}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-md border p-2.5"
                      >
                        <span className="flex-1">{concept}</span>
                        <Button
                          size="sm"
                          variant="outline"
                          disabled={savingConcept}
                          onClick={() => void handleSaveConceptAsIdea(concept, latestReport)}
                        >
                          Save as Idea
                        </Button>
                      </li>
                    ))}
                  </ul>
                </div>

                <div>
                  <p className="mb-1.5 font-medium">Suggested Keywords</p>
                  <div className="flex flex-wrap gap-1.5">
                    {latestReport.suggested_keywords.map((kw) => (
                      <Badge key={kw} variant="secondary" className="text-xs">
                        {kw}
                      </Badge>
                    ))}
                  </div>
                </div>

                {latestReport.competition_observations ? (
                  <div>
                    <p className="mb-1 font-medium">Competition Observations</p>
                    <p className="text-muted-foreground">
                      {latestReport.competition_observations}
                    </p>
                  </div>
                ) : null}

                <div>
                  <p className="mb-1 font-medium">Commercial Use Cases</p>
                  <ul className="list-disc pl-5 text-muted-foreground">
                    {latestReport.commercial_use_cases.map((uc) => (
                      <li key={uc}>{uc}</li>
                    ))}
                  </ul>
                </div>
              </CardContent>
            </Card>
          ) : null}
        </div>
      )}

      {/* Saved Reports History */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Saved Research Reports</CardTitle>
          <CardDescription>
            Historical manual and AI-assisted research reports stored in SQLite.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {loadingReports ? (
            <div className="h-16 animate-pulse rounded bg-muted" />
          ) : reports.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No research reports recorded yet.
            </p>
          ) : (
            <div className="space-y-3">
              {reports.map((report) => (
                <div
                  key={report.id}
                  className="rounded-lg border p-3 text-sm space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Badge variant="outline">{report.method}</Badge>
                      {report.provider ? (
                        <Badge variant="secondary">{report.provider}</Badge>
                      ) : null}
                    </div>
                    <span className="text-xs text-muted-foreground">
                      {new Date(report.created_at).toLocaleString()}
                    </span>
                  </div>
                  {report.motion_concepts[0] ? (
                    <p className="font-medium">{report.motion_concepts[0]}</p>
                  ) : null}
                  {report.suggested_keywords.length > 0 ? (
                    <div className="flex flex-wrap gap-1">
                      {report.suggested_keywords.slice(0, 8).map((kw) => (
                        <Badge key={kw} variant="outline" className="text-[11px]">
                          {kw}
                        </Badge>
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

