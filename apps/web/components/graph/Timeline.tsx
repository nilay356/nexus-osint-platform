"use client";

import type { TimelineItem } from "./GraphExplorer";

export function Timeline({ items }: { items: TimelineItem[] }) {
  const sorted = [...items].sort((a, b) =>
    String(a.observed_at ?? a.created_at ?? "").localeCompare(String(b.observed_at ?? b.created_at ?? "")),
  );
  if (sorted.length === 0) return <p className="text-xs text-muted">No timeline events.</p>;
  return (
    <ol className="space-y-2 rounded-md border border-border p-3" aria-label="Entity timeline">
      {sorted.map((it) => (
        <li key={it.id} className="flex gap-3 text-xs">
          <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-accent" aria-hidden />
          <div>
            <p className="font-mono text-[11px] text-text">
              {(it.observed_at ?? it.created_at ?? "").slice(0, 19).replace("T", " ")} · {it.source_id ?? it.kind}
              {typeof it.confidence === "number" ? ` · conf ${it.confidence}` : ""}
            </p>
            <p className="text-muted">{it.content ?? it.id}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
