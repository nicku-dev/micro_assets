"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Database, HardDriveDownload } from "lucide-react";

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
  createDatabaseBackup,
  fetchDatabaseBackups,
  type BackupInfo,
} from "@/lib/api";

export function DatabaseBackupPanel() {
  const [backups, setBackups] = useState<BackupInfo[]>([]);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadBackups = useCallback(async () => {
    setLoading(true);
    try {
      const list = await fetchDatabaseBackups();
      setBackups(list);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load backups.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const id = window.setTimeout(() => {
      void loadBackups();
    }, 0);
    return () => window.clearTimeout(id);
  }, [loadBackups]);

  const handleBackup = async () => {
    setCreating(true);
    setError(null);
    setMessage(null);
    try {
      const created = await createDatabaseBackup();
      setMessage(
        `Verified SQLite backup created: ${created.filename} (integrity: ${
          created.integrity ?? "ok"
        })`
      );
      await loadBackups();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Backup failed.");
    } finally {
      setCreating(false);
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row flex-wrap items-center justify-between gap-3">
        <div>
          <CardTitle className="flex items-center gap-2 text-base">
            <Database className="h-4 w-4" />
            SQLite Database Backups
          </CardTitle>
          <CardDescription>
            Creates verified online SQLite snapshots in{" "}
            <code className="font-mono text-xs">data/backups/</code> (ignored by Git).
          </CardDescription>
        </div>
        <Button
          size="sm"
          disabled={creating}
          onClick={() => void handleBackup()}
          className="gap-1.5"
        >
          <HardDriveDownload className="h-4 w-4" />
          {creating ? "Backing up..." : "Create Backup Now"}
        </Button>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        {error ? <p className="text-destructive">{error}</p> : null}
        {message ? (
          <p className="flex items-center gap-1.5 text-emerald-700 dark:text-emerald-300">
            <CheckCircle2 className="h-4 w-4" />
            {message}
          </p>
        ) : null}

        {loading ? (
          <div className="h-12 animate-pulse rounded bg-muted" />
        ) : backups.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No backups created yet. Click &ldquo;Create Backup Now&rdquo; or run{" "}
            <code className="font-mono">scripts/backup.ps1</code> /{" "}
            <code className="font-mono">scripts/backup_db.py</code>.
          </p>
        ) : (
          <div className="divide-y text-xs">
            {backups.map((b) => (
              <div
                key={b.filename}
                className="flex flex-wrap items-center justify-between gap-2 py-2"
              >
                <span className="font-mono font-medium">{b.filename}</span>
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Badge variant="outline" className="font-mono text-[10px]">
                    {(b.size_bytes / 1024).toFixed(1)} KB
                  </Badge>
                  <span>{new Date(b.created_at).toLocaleString()}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

