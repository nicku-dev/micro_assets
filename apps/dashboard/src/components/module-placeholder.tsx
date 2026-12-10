import Link from "next/link";
import { ArrowLeft } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface ModulePlaceholderProps {
  title: string;
  phase: string;
  description: string;
  plannedCapabilities: string[];
}

export function ModulePlaceholder({
  title,
  phase,
  description,
  plannedCapabilities,
}: ModulePlaceholderProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-2xl font-semibold tracking-tight">{title}</h2>
            <Badge variant="outline">{phase}</Badge>
          </div>
          <p className="mt-1 text-sm text-muted-foreground">{description}</p>
        </div>
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 rounded-md border px-3 py-1.5 text-sm font-medium transition-colors hover:bg-muted"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Overview
        </Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Scheduled Implementation Scope</CardTitle>
          <CardDescription>
            Database schema is migrated and ready. Interactive UI and API endpoints
            for this module will be enabled in {phase}.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-muted-foreground">
            {plannedCapabilities.map((cap) => (
              <li key={cap}>{cap}</li>
            ))}
          </ul>
        </CardContent>
      </Card>
    </div>
  );
}

