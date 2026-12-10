"use client";

import { useCallback, useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { API_BASE_URL, fetchHealth, type HealthResponse } from "@/lib/api";

export function HealthStatusPanel() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const loadHealth = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchHealth();
      setHealth(data);
    } catch (err) {
      setHealth(null);
      setError(
        err instanceof Error
          ? err.message
          : "Unable to reach Microstock Engine API."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadHealth();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadHealth]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-2xl font-semibold tracking-tight">
            System Diagnostics &amp; Settings
          </h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Live local API health, SQLite schema tables, and binary availability.
          </p>
        </div>
        <Button onClick={() => void loadHealth()} disabled={loading}>
          {loading ? "Checking..." : "Refresh Health"}
        </Button>
      </div>

      {error ? (
        <Card className="border-destructive/50">
          <CardHeader>
            <CardTitle className="text-destructive">Backend Unreachable</CardTitle>
            <CardDescription>
              Could not connect to <code className="font-mono">{API_BASE_URL}/api/health</code>.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-sm text-muted-foreground">
            <p>{error}</p>
            <p>
              Start the FastAPI backend locally with{" "}
              <code className="rounded bg-muted px-1.5 py-0.5 font-mono text-xs">
                uvicorn app.main:app --app-dir apps/api --reload
              </code>
              .
            </p>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-4 md:grid-cols-3">
        <Card>
          <CardHeader>
            <CardDescription>API Service</CardDescription>
            <CardTitle className="flex items-center justify-between text-xl">
              <span>{health ? health.app_name : "Checking..."}</span>
              <Badge variant={health?.status === "healthy" ? "default" : "secondary"}>
                {loading ? "loading" : health?.status ?? "offline"}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            {health ? (
              <div className="space-y-1">
                <p>Version: {health.version}</p>
                <p>Environment: {health.environment}</p>
              </div>
            ) : (
              <p>Waiting for backend response.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>SQLite Database</CardDescription>
            <CardTitle className="flex items-center justify-between text-xl">
              <span>{health ? `${health.database.table_count} Tables` : "—"}</span>
              <Badge
                variant={
                  health?.database.status === "connected" ? "default" : "destructive"
                }
              >
                {loading ? "loading" : health?.database.status ?? "disconnected"}
              </Badge>
            </CardTitle>
          </CardHeader>
          <CardContent className="text-sm text-muted-foreground">
            {health ? (
              <p>Schema managed via Alembic migrations (17 core entities).</p>
            ) : (
              <p>Database status unavailable while API is offline.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardDescription>Local Toolchain</CardDescription>
            <CardTitle className="text-xl">Media &amp; Runtime</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {health ? (
              Object.entries(health.tools).map(([tool, available]) => (
                <Badge
                  key={tool}
                  variant={available ? "default" : "destructive"}
                >
                  {tool}: {available ? "ready" : "missing"}
                </Badge>
              ))
            ) : (
              <span className="text-sm text-muted-foreground">
                No tool diagnostics loaded.
              </span>
            )}
          </CardContent>
        </Card>
      </div>

      {health && health.database.tables.length > 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Migrated Database Tables</CardTitle>
            <CardDescription>
              Verified live via SQLAlchemy inspector at{" "}
              {new Date(health.timestamp).toLocaleString()}.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2">
            {health.database.tables.map((table) => (
              <Badge key={table} variant="outline" className="font-mono text-xs">
                {table}
              </Badge>
            ))}
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

