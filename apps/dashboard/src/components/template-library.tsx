"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertCircle,
  Bookmark,
  CheckCircle2,
  Clapperboard,
  Eye,
  Layers,
  Play,
  Plus,
  RotateCcw,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";

import { DynamicTemplateForm } from "@/components/dynamic-template-form";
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
  createProductionJob,
  deleteTemplatePreset,
  fetchBriefs,
  fetchTemplatePresets,
  fetchTemplates,
  fetchTrustedCompositions,
  generateTemplatePreview,
  registerTemplate,
  resolveMediaUrl,
  saveTemplatePreset,
  validateTemplateConfig,
  type CreativeBriefItem,
  type TemplateFieldSchema,
  type TemplateItem,
  type TemplatePresetItem,
  type TemplateValidateResponse,
} from "@/lib/api";

export function TemplateLibrary() {
  const [templates, setTemplates] = useState<TemplateItem[]>([]);
  const [briefs, setBriefs] = useState<CreativeBriefItem[]>([]);
  const [trustedComps, setTrustedComps] = useState<Record<string, string>>({});

  // Library filters
  const [query, setQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");

  // Active selected template in Studio
  const [selected, setSelected] = useState<TemplateItem | null>(null);
  const [config, setConfig] = useState<Record<string, unknown>>({});
  const [presets, setPresets] = useState<TemplatePresetItem[]>([]);
  const [validation, setValidation] = useState<TemplateValidateResponse | null>(
    null
  );

  // Preview state
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [previewFrame, setPreviewFrame] = useState(0);
  const [generatingPreview, setGeneratingPreview] = useState(false);

  // Preset Save Form
  const [presetName, setPresetName] = useState("");
  const [savingPreset, setSavingPreset] = useState(false);

  // Direct Render Job
  const [briefId, setBriefId] = useState("");
  const [submittingJob, setSubmittingJob] = useState(false);

  // Add Template Modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [newName, setNewName] = useState("");
  const [newSlug, setNewSlug] = useState("");
  const [newCategory, setNewCategory] = useState("motion_3d");
  const [newEntryPath, setNewEntryPath] = useState("NeonWireframeWave");
  const [newDesc, setNewDesc] = useState("");
  const [registering, setRegistering] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  const selectTemplate = useCallback(async (tpl: TemplateItem) => {
    setSelected(tpl);
    setConfig({ ...(tpl.default_params ?? {}) });
    setPreviewUrl(null);
    setValidation(null);
    try {
      const [presetList, valRes] = await Promise.all([
        fetchTemplatePresets(tpl.id),
        validateTemplateConfig(tpl.id, tpl.default_params ?? {}),
      ]);
      setPresets(presetList);
      setValidation(valRes);
    } catch {
      setPresets([]);
    }
  }, []);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [tplList, briefRes, trusted] = await Promise.all([
        fetchTemplates({
          q: query || undefined,
          category: categoryFilter || undefined,
        }),
        fetchBriefs({ page: 1, page_size: 100 }),
        fetchTrustedCompositions(),
      ]);
      setTemplates(tplList);
      setBriefs(briefRes.items);
      setTrustedComps(trusted.compositions);
      if (!briefId && briefRes.items.length > 0) {
        setBriefId(briefRes.items[0].id);
      }
      if (!selected && tplList.length > 0) {
        const preferred =
          tplList.find((t) => t.slug === "neon-wireframe-wave") ?? tplList[0];
        await selectTemplate(preferred);
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to load Template Studio."
      );
    } finally {
      setLoading(false);
    }
  }, [briefId, categoryFilter, query, selectTemplate, selected]);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadAll();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadAll]);

  const handleValidate = async () => {
    if (!selected) return;
    setError(null);
    try {
      const res = await validateTemplateConfig(selected.id, config);
      setValidation(res);
      if (res.valid) {
        setSuccessMsg("Configuration is valid and ready for preview or rendering.");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Validation failed.");
    }
  };

  const handleGeneratePreview = async () => {
    if (!selected) return;
    setGeneratingPreview(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const res = await generateTemplatePreview(selected.id, {
        config,
        frame: Number(previewFrame),
      });
      setPreviewUrl(resolveMediaUrl(res.preview_url));
      setSuccessMsg(`Rendered live Remotion preview frame #${res.frame}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Preview render failed.");
    } finally {
      setGeneratingPreview(false);
    }
  };

  const handleSavePreset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || !presetName.trim()) return;
    setSavingPreset(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const saved = await saveTemplatePreset(selected.id, {
        name: presetName.trim(),
        config,
      });
      setPresets((prev) => [saved, ...prev]);
      setPresetName("");
      setSuccessMsg(`Saved preset "${saved.name}".`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save preset.");
    } finally {
      setSavingPreset(false);
    }
  };

  const handleDeletePreset = async (presetId: string) => {
    if (!selected) return;
    try {
      await deleteTemplatePreset(selected.id, presetId);
      setPresets((prev) => prev.filter((p) => p.id !== presetId));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete preset.");
    }
  };

  const handleSubmitRender = async () => {
    if (!selected || !briefId) {
      setError("Please select a Creative Brief before submitting a render job.");
      return;
    }
    setSubmittingJob(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const val = await validateTemplateConfig(selected.id, config);
      setValidation(val);
      if (!val.valid) {
        setError("Fix configuration validation errors before rendering.");
        return;
      }
      const job = await createProductionJob({
        brief_id: briefId,
        template_id: selected.id,
        engine: selected.engine as "remotion" | "python_procedural",
        width: val.estimated_output.width,
        height: val.estimated_output.height,
        fps: val.estimated_output.fps,
        duration_seconds: val.estimated_output.duration_seconds,
        template_params: val.normalized_config,
        auto_start: true,
      });
      setSuccessMsg(
        `Queued ${selected.name} render job for "${job.asset_title ?? "asset"}" v${
          job.version_number ?? 1
        }!`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit render job.");
    } finally {
      setSubmittingJob(false);
    }
  };

  const handleRegisterTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    setRegistering(true);
    setError(null);
    try {
      const base = templates.find((t) => t.entry_path === newEntryPath);
      const created = await registerTemplate({
        name: newName.trim(),
        slug: newSlug.trim(),
        category: newCategory,
        engine: "remotion",
        entry_path: newEntryPath,
        description: newDesc.trim() || undefined,
        default_params: base?.default_params ?? {},
        parameter_schema: base?.parameter_schema ?? {},
      });
      setShowAddModal(false);
      setNewName("");
      setNewSlug("");
      setNewDesc("");
      setSuccessMsg(`Registered template "${created.name}".`);
      await loadAll();
      await selectTemplate(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register template.");
    } finally {
      setRegistering(false);
    }
  };

  const schemaFields: TemplateFieldSchema[] = Array.isArray(
    (selected?.parameter_schema as { fields?: TemplateFieldSchema[] } | undefined)
      ?.fields
  )
    ? ((selected?.parameter_schema as { fields: TemplateFieldSchema[] }).fields)
    : [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            Motion Template Studio
          </h2>
          <p className="text-sm text-muted-foreground">
            Browse Remotion templates, configure dynamic parameters, preview
            frames, save presets, and queue renders without editing code.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            onClick={() => setShowAddModal(true)}
            className="gap-1.5"
          >
            <Plus className="h-4 w-4" />
            Add Template
          </Button>
          <Link
            href="/production"
            className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-1.5 text-sm font-medium text-primary-foreground hover:bg-primary/90"
          >
            <Clapperboard className="h-4 w-4" />
            Production Queue
          </Link>
        </div>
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

      {/* Library Filter Bar */}
      <Card>
        <CardContent className="grid gap-3 pt-6 md:grid-cols-3">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-4 w-4 text-muted-foreground" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search templates by name, key, composition..."
              className="w-full rounded-md border bg-background py-2 pl-8 pr-3 text-sm"
            />
          </div>
          <select
            aria-label="Filter templates by category"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-md border bg-background px-3 py-2 text-sm"
          >
            <option value="">All Categories</option>
            <option value="abstract">Abstract</option>
            <option value="motion_3d">3D Motion</option>
            <option value="motion_2d">2D Motion</option>
            <option value="backgrounds">Backgrounds</option>
            <option value="transitions">Transitions</option>
          </select>
        </CardContent>
      </Card>

      {/* Template Cards */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="h-44 animate-pulse rounded-lg bg-muted" />
          <div className="h-44 animate-pulse rounded-lg bg-muted" />
        </div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {templates.map((tpl) => {
            const isSelected = selected?.id === tpl.id;
            const gradient =
              (tpl.parameter_schema as { thumbnail_gradient?: string } | undefined)
                ?.thumbnail_gradient ??
              "linear-gradient(135deg, #0F172A 0%, #6366F1 100%)";
            const version =
              (tpl.parameter_schema as { version?: string } | undefined)?.version ??
              "1.0.0";
            return (
              <Card
                key={tpl.id}
                className={`cursor-pointer overflow-hidden transition-colors ${
                  isSelected ? "border-primary ring-1 ring-primary" : "hover:border-primary/50"
                }`}
                onClick={() => void selectTemplate(tpl)}
              >
                <div
                  className="flex h-24 items-end justify-between p-3 text-white"
                  style={{ background: gradient }}
                >
                  <Badge variant="secondary" className="font-mono text-[10px]">
                    {tpl.entry_path}
                  </Badge>
                  <Badge variant="secondary" className="text-[10px]">
                    v{version}
                  </Badge>
                </div>
                <CardHeader className="pb-2">
                  <div className="flex items-start justify-between gap-2">
                    <CardTitle className="flex items-center gap-1.5 text-base">
                      <Layers className="h-4 w-4 shrink-0" />
                      {tpl.name}
                    </CardTitle>
                    <Badge variant={tpl.is_active ? "default" : "destructive"} className="text-[10px]">
                      {tpl.is_active ? "active" : "inactive"}
                    </Badge>
                  </div>
                  <CardDescription className="line-clamp-2 text-xs">
                    {tpl.description}
                  </CardDescription>
                </CardHeader>
                <CardContent className="flex flex-wrap gap-1.5 text-[10px]">
                  <Badge variant="outline">{tpl.category}</Badge>
                  <Badge variant="outline">1080p / 4K / 9:16</Badge>
                  <Badge variant="outline">24–60 FPS</Badge>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}

      {/* Selected Template Studio Workspace */}
      {selected ? (
        <div className="grid gap-6 lg:grid-cols-12">
          {/* LEFT: Dynamic Configuration Form */}
          <div className="space-y-4 lg:col-span-7">
            <Card>
              <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-2">
                <div>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <Sparkles className="h-4 w-4" />
                    Configure: {selected.name}
                  </CardTitle>
                  <CardDescription className="font-mono text-xs">
                    key: {selected.slug} · composition: {selected.entry_path}
                  </CardDescription>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => setConfig({ ...(selected.default_params ?? {}) })}
                    className="gap-1"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Reset Defaults
                  </Button>
                  <Button size="sm" variant="outline" onClick={() => void handleValidate()}>
                    Validate
                  </Button>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                {validation && !validation.valid ? (
                  <div className="rounded-md border border-destructive/40 bg-destructive/10 p-3 text-xs text-destructive">
                    <p className="font-semibold">Configuration Errors:</p>
                    <ul className="list-disc pl-4">
                      {validation.errors.map((e) => (
                        <li key={e}>{e}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}

                {validation && validation.warnings.length > 0 ? (
                  <div className="rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-xs text-amber-800 dark:text-amber-300">
                    <ul className="list-disc pl-4">
                      {validation.warnings.map((w) => (
                        <li key={w}>{w}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}

                <DynamicTemplateForm
                  fields={schemaFields}
                  values={config}
                  onChange={setConfig}
                />
              </CardContent>
            </Card>
          </div>

          {/* RIGHT: Live Preview, Presets, and Render Action */}
          <div className="space-y-6 lg:col-span-5">
            {/* Live Preview */}
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-base">
                  <Eye className="h-4 w-4" />
                  Template Preview
                </CardTitle>
                <CardDescription>
                  Render a real Remotion frame using your live parameters.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="overflow-hidden rounded-lg border bg-black aspect-video flex items-center justify-center">
                  {previewUrl ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                      src={previewUrl}
                      alt={`${selected.name} preview`}
                      className="h-full w-full object-contain"
                    />
                  ) : (
                    <div
                      className="flex h-full w-full flex-col items-center justify-center p-4 text-center text-white/90"
                      style={{
                        background:
                          (
                            selected.parameter_schema as
                              | { thumbnail_gradient?: string }
                              | undefined
                          )?.thumbnail_gradient ?? "#050816",
                      }}
                    >
                      <p className="text-sm font-medium">{selected.name}</p>
                      <p className="mt-1 text-xs opacity-80">
                        Click &ldquo;Generate Preview&rdquo; to render frame #{previewFrame}
                      </p>
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  <label className="text-xs text-muted-foreground" htmlFor="prev-frame">
                    Frame:
                  </label>
                  <input
                    id="prev-frame"
                    type="number"
                    min={0}
                    max={600}
                    value={previewFrame}
                    onChange={(e) => setPreviewFrame(Number(e.target.value))}
                    className="w-20 rounded border bg-background px-2 py-1 font-mono text-xs"
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={generatingPreview}
                    onClick={() => void handleGeneratePreview()}
                    className="flex-1 gap-1.5"
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {generatingPreview ? "Rendering Frame..." : "Generate Preview"}
                  </Button>
                </div>

                {validation?.estimated_output ? (
                  <div className="grid grid-cols-3 gap-2 border-t pt-3 text-center text-xs">
                    <div className="rounded border p-1.5">
                      <p className="text-muted-foreground">Resolution</p>
                      <p className="font-mono font-medium">
                        {validation.estimated_output.width}x
                        {validation.estimated_output.height}
                      </p>
                    </div>
                    <div className="rounded border p-1.5">
                      <p className="text-muted-foreground">FPS / Dur</p>
                      <p className="font-mono font-medium">
                        {validation.estimated_output.fps}fps ·{" "}
                        {validation.estimated_output.duration_seconds}s
                      </p>
                    </div>
                    <div className="rounded border p-1.5">
                      <p className="text-muted-foreground">Frames</p>
                      <p className="font-mono font-medium">
                        {validation.estimated_output.total_frames}
                      </p>
                    </div>
                  </div>
                ) : null}
              </CardContent>
            </Card>

            {/* Queue Render Directly */}
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="text-base">Render Video from Studio</CardTitle>
                <CardDescription>
                  Creates a new versioned render job (v1, v2, ...) in Production Queue.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="space-y-1">
                  <label className="text-xs font-medium" htmlFor="studio-brief">
                    Creative Brief *
                  </label>
                  <select
                    id="studio-brief"
                    value={briefId}
                    onChange={(e) => setBriefId(e.target.value)}
                    className="w-full rounded-md border bg-background px-3 py-2 text-sm"
                  >
                    {briefs.length === 0 ? (
                      <option value="">Create a Creative Brief first</option>
                    ) : (
                      briefs.map((b) => (
                        <option key={b.id} value={b.id}>
                          {b.title}
                        </option>
                      ))
                    )}
                  </select>
                </div>
                <Button
                  disabled={submittingJob || briefs.length === 0}
                  onClick={() => void handleSubmitRender()}
                  className="w-full gap-1.5"
                >
                  <Play className="h-4 w-4" />
                  {submittingJob ? "Submitting Job..." : "Submit Render Job"}
                </Button>
              </CardContent>
            </Card>

            {/* Saved Presets */}
            <Card>
              <CardHeader className="pb-2">
                <CardTitle className="flex items-center gap-2 text-base">
                  <Bookmark className="h-4 w-4" />
                  Saved Presets ({presets.length})
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3 text-xs">
                <form onSubmit={handleSavePreset} className="flex gap-2">
                  <input
                    value={presetName}
                    onChange={(e) => setPresetName(e.target.value)}
                    placeholder="Preset name (e.g. Deep Cyberpunk 4K)"
                    className="flex-1 rounded-md border bg-background px-2.5 py-1.5 text-xs"
                  />
                  <Button
                    type="submit"
                    size="sm"
                    disabled={savingPreset || presetName.trim().length < 2}
                  >
                    Save
                  </Button>
                </form>

                {presets.length === 0 ? (
                  <p className="text-muted-foreground">
                    No presets saved for this template yet.
                  </p>
                ) : (
                  <div className="divide-y">
                    {presets.map((p) => (
                      <div
                        key={p.id}
                        className="flex items-center justify-between gap-2 py-2"
                      >
                        <button
                          type="button"
                          onClick={() => {
                            setConfig({ ...p.config });
                            setSuccessMsg(`Loaded preset "${p.name}".`);
                          }}
                          className="text-left font-medium hover:text-primary"
                        >
                          {p.name}
                        </button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() => void handleDeletePreset(p.id)}
                          aria-label={`Delete preset ${p.name}`}
                        >
                          <Trash2 className="h-3.5 w-3.5 text-destructive" />
                        </Button>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        </div>
      ) : null}

      {/* Safe Add Template Modal */}
      {showAddModal ? (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
        >
          <Card className="w-full max-w-lg">
            <CardHeader>
              <CardTitle className="text-base">Register Motion Template</CardTitle>
              <CardDescription>
                For security, arbitrary JS/Python code cannot be uploaded from the
                browser. Select a trusted Remotion composition registered in{" "}
                <code className="font-mono text-xs">engines/remotion/src/Root.tsx</code>.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleRegisterTemplate} className="space-y-3 text-sm">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="text-xs font-medium">Display Name *</label>
                    <input
                      required
                      minLength={2}
                      value={newName}
                      onChange={(e) => setNewName(e.target.value)}
                      placeholder="e.g. Neon Wave — Midnight Variant"
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                    />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-medium">Unique Key (slug) *</label>
                    <input
                      required
                      minLength={2}
                      value={newSlug}
                      onChange={(e) => setNewSlug(e.target.value)}
                      placeholder="e.g. neon-wave-midnight"
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-sm"
                    />
                  </div>
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1">
                    <label className="text-xs font-medium">Trusted Composition *</label>
                    <select
                      value={newEntryPath}
                      onChange={(e) => setNewEntryPath(e.target.value)}
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                    >
                      {Object.keys(trustedComps).map((compId) => (
                        <option key={compId} value={compId}>
                          {compId}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-medium">Category *</label>
                    <select
                      value={newCategory}
                      onChange={(e) => setNewCategory(e.target.value)}
                      className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                    >
                      <option value="motion_3d">3D Motion</option>
                      <option value="abstract">Abstract</option>
                      <option value="motion_2d">2D Motion</option>
                      <option value="backgrounds">Backgrounds</option>
                      <option value="transitions">Transitions</option>
                    </select>
                  </div>
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-medium">Description</label>
                  <textarea
                    rows={2}
                    value={newDesc}
                    onChange={(e) => setNewDesc(e.target.value)}
                    className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
                  />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => setShowAddModal(false)}
                  >
                    Cancel
                  </Button>
                  <Button type="submit" size="sm" disabled={registering}>
                    {registering ? "Registering..." : "Register Template"}
                  </Button>
                </div>
              </form>
            </CardContent>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
