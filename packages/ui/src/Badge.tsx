import * as React from "react";

const toneClass: Record<string, string> = {
  default: "border-border text-muted",
  primary: "border-primary/40 text-primary",
  secondary: "border-secondary/40 text-secondary",
  danger: "border-red-800 text-red-300",
  warn: "border-amber-700 text-amber-300",
};

export function Badge({
  children,
  tone = "default",
}: {
  children: React.ReactNode;
  tone?: keyof typeof toneClass;
}) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wide ${toneClass[tone]}`}
    >
      {children}
    </span>
  );
}
