"use client";

import { useMemo, useState } from "react";
import { Dices, Plus, SlidersHorizontal, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import type { TemplateFieldSchema } from "@/lib/api";

interface DynamicTemplateFormProps {
  fields: TemplateFieldSchema[];
  values: Record<string, unknown>;
  onChange: (nextValues: Record<string, unknown>) => void;
}

const RESOLUTION_PRESETS = [
  { label: "1080p", w: 1920, h: 1080 },
  { label: "4K", w: 3840, h: 2160 },
  { label: "9:16", w: 1080, h: 1920 },
  { label: "1:1", w: 1080, h: 1080 },
];

export function DynamicTemplateForm({
  fields,
  values,
  onChange,
}: DynamicTemplateFormProps) {
  const [showAdvanced, setShowAdvanced] = useState(false);

  const hasAdvanced = useMemo(
    () => fields.some((f) => Boolean(f.advanced)),
    [fields]
  );

  const groupedFields = useMemo(() => {
    const groups = new Map<string, TemplateFieldSchema[]>();
    for (const field of fields) {
      if (field.advanced && !showAdvanced) continue;
      const groupName = field.group || "General";
      const list = groups.get(groupName) ?? [];
      list.push(field);
      groups.set(groupName, list);
    }
    return Array.from(groups.entries());
  }, [fields, showAdvanced]);

  const setField = (key: string, value: unknown) => {
    onChange({ ...values, [key]: value });
  };

  const renderControl = (field: TemplateFieldSchema) => {
    const rawVal = values[field.key] ?? field.default;

    switch (field.type) {
      case "color": {
        const hex = typeof rawVal === "string" ? rawVal : "#000000";
        return (
          <div className="flex items-center gap-2">
            <input
              type="color"
              aria-label={field.label}
              value={/^#[0-9A-Fa-f]{6}$/.test(hex) ? hex : "#000000"}
              onChange={(e) => setField(field.key, e.target.value.toUpperCase())}
              className="h-9 w-11 cursor-pointer rounded border bg-background p-0.5"
            />
            <input
              type="text"
              value={hex}
              onChange={(e) => setField(field.key, e.target.value)}
              className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
        );
      }

      case "color_palette": {
        const palette = Array.isArray(rawVal)
          ? (rawVal as string[])
          : ["#0F172A", "#14B8A6"];
        return (
          <div className="space-y-2">
            <div className="flex flex-wrap gap-2">
              {palette.map((hex, idx) => (
                <div
                  key={`${field.key}-${idx}`}
                  className="flex items-center gap-1 rounded-md border p-1"
                >
                  <input
                    type="color"
                    aria-label={`${field.label} color ${idx + 1}`}
                    value={/^#[0-9A-Fa-f]{6}$/.test(hex) ? hex : "#000000"}
                    onChange={(e) => {
                      const next = [...palette];
                      next[idx] = e.target.value.toUpperCase();
                      setField(field.key, next);
                    }}
                    className="h-6 w-7 cursor-pointer rounded border-0 bg-transparent"
                  />
                  <span className="font-mono text-[11px]">{hex}</span>
                  {palette.length > 2 ? (
                    <button
                      type="button"
                      onClick={() =>
                        setField(
                          field.key,
                          palette.filter((_, i) => i !== idx)
                        )
                      }
                      className="p-0.5 text-muted-foreground hover:text-destructive"
                      aria-label="Remove color"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  ) : null}
                </div>
              ))}
              {palette.length < 6 ? (
                <Button
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() => setField(field.key, [...palette, "#38BDF8"])}
                  className="h-8 gap-1 text-xs"
                >
                  <Plus className="h-3 w-3" />
                  Add
                </Button>
              ) : null}
            </div>
          </div>
        );
      }

      case "slider":
      case "duration": {
        const num = Number(rawVal ?? field.default ?? 0);
        return (
          <div className="flex items-center gap-3">
            <input
              type="range"
              min={field.min ?? 0}
              max={field.max ?? 100}
              step={field.step ?? 1}
              value={num}
              onChange={(e) => setField(field.key, Number(e.target.value))}
              className="flex-1 accent-primary"
            />
            <input
              type="number"
              min={field.min}
              max={field.max}
              step={field.step ?? 1}
              value={num}
              onChange={(e) => setField(field.key, Number(e.target.value))}
              className="w-20 rounded-md border bg-background px-2 py-1 text-right font-mono text-xs"
            />
          </div>
        );
      }

      case "select":
      case "fps": {
        const opts = field.options ?? [24, 25, 30, 60];
        return (
          <select
            value={String(rawVal ?? field.default ?? "")}
            onChange={(e) => {
              const strVal = e.target.value;
              const numVal = Number(strVal);
              setField(field.key, Number.isNaN(numVal) ? strVal : numVal);
            }}
            className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
          >
            {opts.map((opt) => {
              const val = typeof opt === "object" ? opt.value : opt;
              const label = typeof opt === "object" ? opt.label : String(opt);
              return (
                <option key={String(val)} value={String(val)}>
                  {label}
                </option>
              );
            })}
          </select>
        );
      }

      case "toggle":
      case "checkbox": {
        const checked = Boolean(rawVal);
        return (
          <label className="inline-flex cursor-pointer items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={checked}
              onChange={(e) => setField(field.key, e.target.checked)}
              className="h-4 w-4 accent-primary"
            />
            <span className="text-xs text-muted-foreground">
              {checked ? "Enabled" : "Disabled"}
            </span>
          </label>
        );
      }

      case "seed": {
        const num = Number(rawVal ?? 42);
        return (
          <div className="flex items-center gap-2">
            <input
              type="number"
              min={field.min ?? 0}
              max={field.max ?? 999999}
              step={1}
              value={num}
              onChange={(e) => setField(field.key, Number(e.target.value))}
              className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
            />
            <Button
              type="button"
              size="sm"
              variant="outline"
              onClick={() =>
                setField(field.key, Math.floor(Math.random() * 900000) + 1)
              }
              className="gap-1 shrink-0"
            >
              <Dices className="h-3.5 w-3.5" />
              Random
            </Button>
          </div>
        );
      }

      case "resolution": {
        const num = Number(rawVal ?? 1920);
        return (
          <div className="space-y-2">
            <div className="flex flex-wrap gap-1.5">
              {RESOLUTION_PRESETS.map((p) => (
                <Button
                  key={p.label}
                  type="button"
                  size="sm"
                  variant="outline"
                  onClick={() =>
                    onChange({ ...values, width: p.w, height: p.h })
                  }
                  className="h-7 px-2 text-[11px]"
                >
                  {p.label}
                </Button>
              ))}
            </div>
            <input
              type="number"
              min={field.min ?? 320}
              max={field.max ?? 3840}
              step={2}
              value={num}
              onChange={(e) => setField(field.key, Number(e.target.value))}
              className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
        );
      }

      case "range": {
        const pair =
          Array.isArray(rawVal) && rawVal.length === 2
            ? [Number(rawVal[0]), Number(rawVal[1])]
            : [field.min ?? 0, field.max ?? 100];
        return (
          <div className="grid grid-cols-2 gap-2">
            <input
              type="number"
              value={pair[0]}
              onChange={(e) =>
                setField(field.key, [Number(e.target.value), pair[1]])
              }
              className="rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
            />
            <input
              type="number"
              value={pair[1]}
              onChange={(e) =>
                setField(field.key, [pair[0], Number(e.target.value)])
              }
              className="rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
            />
          </div>
        );
      }

      case "number": {
        const num = Number(rawVal ?? field.default ?? 0);
        return (
          <input
            type="number"
            min={field.min}
            max={field.max}
            step={field.step ?? 1}
            value={num}
            onChange={(e) => setField(field.key, Number(e.target.value))}
            className="w-full rounded-md border bg-background px-2.5 py-1.5 font-mono text-xs"
          />
        );
      }

      default:
        return (
          <input
            type="text"
            value={String(rawVal ?? "")}
            onChange={(e) => setField(field.key, e.target.value)}
            className="w-full rounded-md border bg-background px-2.5 py-1.5 text-sm"
          />
        );
    }
  };

  return (
    <div className="space-y-5">
      {hasAdvanced ? (
        <div className="flex justify-end">
          <Button
            type="button"
            size="sm"
            variant="ghost"
            onClick={() => setShowAdvanced((v) => !v)}
            className="gap-1.5 text-xs"
          >
            <SlidersHorizontal className="h-3.5 w-3.5" />
            {showAdvanced ? "Hide Advanced Settings" : "Show Advanced Settings"}
          </Button>
        </div>
      ) : null}

      {groupedFields.map(([groupName, groupFields]) => (
        <div key={groupName} className="space-y-3 rounded-lg border p-4">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            {groupName}
          </h4>
          <div className="grid gap-4 sm:grid-cols-2">
            {groupFields.map((field) => (
              <div
                key={field.key}
                className={
                  field.type === "color_palette" ? "space-y-1.5 sm:col-span-2" : "space-y-1.5"
                }
              >
                <div className="flex items-center justify-between gap-2">
                  <label className="text-xs font-medium">
                    {field.label}
                    {field.required ? " *" : ""}
                  </label>
                  {field.advanced ? (
                    <span className="text-[10px] text-muted-foreground">
                      advanced
                    </span>
                  ) : null}
                </div>
                {renderControl(field)}
                {field.description ? (
                  <p className="text-[11px] text-muted-foreground">
                    {field.description}
                  </p>
                ) : null}
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}

