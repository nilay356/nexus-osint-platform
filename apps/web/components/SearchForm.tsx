"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

export function SearchForm({ initial = "" }: { initial?: string }) {
  const router = useRouter();
  const params = useSearchParams();
  const [value, setValue] = useState(initial || params.get("q") || "");

  return (
    <form
      role="search"
      aria-label="Entity search"
      onSubmit={(e) => {
        e.preventDefault();
        router.push(`/search${value ? `?q=${encodeURIComponent(value)}` : ""}`);
      }}
      className="flex gap-2"
    >
      <label htmlFor="global-search" className="sr-only">
        Search entities
      </label>
      <input
        id="global-search"
        name="q"
        className="nexus-input"
        placeholder="Search domains, IPs, people… (demo data)"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        autoComplete="off"
      />
      <button
        type="submit"
        className="shrink-0 rounded-md bg-primary px-4 py-2 text-sm font-semibold text-[#07090D] hover:brightness-95"
      >
        Search
      </button>
    </form>
  );
}
