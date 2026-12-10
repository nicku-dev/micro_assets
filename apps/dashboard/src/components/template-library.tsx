"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Clapperboard, Layers } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { fetchTemplates, type TemplateItem } from "@/lib/api";

export function TemplateLibrary() {
  const [templates, setTemplates] = useState<TemplateItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchTemplates()
      .then(setTemplates)
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load templates.")
      )
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">Template Library</h2>
          <p className="text-sm text-muted-foreground">
            Reusable original motion templates powered by Remotion &amp; local
            procedural renderers.
          </p>
        </div>
        <Link
          href="/production"
          className="inline-flex items-center gap-1.5 rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90"
        >
          <Clapperboard className="h-4 w-4" />
          Open Production Queue
        </Link>
      </div>

      {error ? (
        <div className="rounded-lg border border-destructive/50 bg-destructive/10 px-4 py-3 text-sm text-destructive">
          {error}
        </div>
      ) : null}

      {loading ? (
        <div className="h-40 animate-pulse rounded-lg bg-muted" />
      ) : templates.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-muted-foreground">
            No templates registered yet.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {templates.map((tpl) => (
            <Card key={tpl.id}>
              <CardHeader>
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <CardTitle className="flex items-center gap-2 text-base">
                      <Layers className="h-4 w-4" />
                      {tpl.name}
                    </CardTitle>
                    <CardDescription className="font-mono text-xs">
                      slug: {tpl.slug} · entry: {tpl.entry_path}
                    </CardDescription>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <Badge variant="default" className="uppercase text-[10px]">
                      {tpl.engine}
                    </Badge>
                    <Badge variant="outline" className="text-[10px]">
                      {tpl.category}
                    </Badge>
                    <Badge variant={tpl.is_active ? "secondary" : "destructive"}>
                      {tpl.is_active ? "active" : "inactive"}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                {tpl.description ? (
                  <p className="text-muted-foreground">{tpl.description}</p>
                ) : null}

                <div className="space-y-1">
                  <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    Default Parameters
                  </p>
                  <pre className="overflow-x-auto rounded-md bg-muted p-2.5 font-mono text-xs">
                    {JSON.stringify(tpl.default_params, null, 2)}
                  </pre>
                </div>

                <div className="pt-1">
                  <Link
                    href={`/production?templateId=${tpl.id}`}
                    className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-xs font-medium hover:bg-muted"
                  >
                    <Clapperboard className="h-3.5 w-3.5" />
                    Render with this Template
                  </Link>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

