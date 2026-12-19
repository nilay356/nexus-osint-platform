"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/search", label: "Search" },
  { href: "/graph", label: "Graph" },
  { href: "/watchlists", label: "Watchlists" },
  { href: "/api-docs", label: "API" },
  { href: "/settings", label: "Settings" },
  { href: "/admin", label: "Admin" },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="min-h-screen bg-bg text-text">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:rounded focus:bg-primary focus:px-3 focus:py-1 focus:text-black"
      >
        Skip to content
      </a>
      <header className="sticky top-0 z-10 border-b border-border bg-bg/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center gap-4 px-4">
          <Link href="/" className="flex items-center gap-2" aria-label="NEXUS home">
            <span
              aria-hidden="true"
              className="inline-block h-5 w-5 rounded-sm bg-primary"
            />
            <span className="font-mono text-sm font-bold tracking-widest">
              NEXUS
            </span>
            <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] uppercase text-muted">
              demo
            </span>
          </Link>
          <nav aria-label="Primary" className="ml-2 hidden gap-1 md:flex">
            {NAV.map((item) => {
              const active =
                pathname === item.href || pathname?.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`rounded-md px-3 py-1.5 text-sm transition-colors ${
                    active
                      ? "bg-surface text-primary"
                      : "text-muted hover:text-text"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="ml-auto flex items-center gap-2">
            <Link
              href="/login"
              className="rounded-md border border-border px-3 py-1.5 text-sm text-muted hover:text-text"
            >
              Sign in
            </Link>
          </div>
        </div>
        <nav
          aria-label="Primary mobile"
          className="flex gap-1 overflow-x-auto border-t border-border px-4 py-2 md:hidden"
        >
          {NAV.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="whitespace-nowrap rounded-md px-3 py-1.5 text-sm text-muted hover:text-text"
            >
              {item.label}
            </Link>
          ))}
        </nav>
      </header>
      <main id="main" className="mx-auto w-full max-w-6xl px-4 py-6">
        {children}
      </main>
      <footer className="border-t border-border">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-2 px-4 py-4 text-xs text-muted">
          <span>NEXUS demo — synthetic data only.</span>
          <span aria-hidden="true">·</span>
          <span>No live collection. No real PII.</span>
        </div>
      </footer>
    </div>
  );
}
