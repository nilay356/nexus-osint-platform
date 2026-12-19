"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Field } from "@nexus/ui";
import { apiFetch } from "../lib/api-client";

/** Sign-in form wired to POST /api/v1/auth/login. Stores the JWT locally. */

type LoginResponse = {
  data: {
    access_token: string;
    refresh_token?: string;
    user?: { id: string; email: string; role?: string };
  };
};

export function LoginForm() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      const res = await apiFetch<LoginResponse>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      const token = res?.data?.access_token;
      if (!token) throw new Error("Login succeeded but no token was returned.");
      try {
        localStorage.setItem("nexus_access_token", token);
        if (res.data.refresh_token) {
          localStorage.setItem("nexus_refresh_token", res.data.refresh_token);
        }
      } catch {
        /* storage unavailable (private mode) — still redirect */
      }
      router.push("/dashboard");
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign in failed.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form className="grid gap-3" aria-label="Sign in" onSubmit={onSubmit}>
      <Field
        label="Email"
        name="email"
        type="email"
        autoComplete="email"
        placeholder="analyst@example.com"
        required
        value={email}
        onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
          setEmail(e.target.value)
        }
      />
      <Field
        label="Password"
        name="password"
        type="password"
        autoComplete="current-password"
        placeholder="••••••••"
        required
        value={password}
        onChange={(e: React.ChangeEvent<HTMLInputElement>) =>
          setPassword(e.target.value)
        }
      />
      {error && (
        <p role="alert" className="text-sm text-red-300">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={pending}
        className="rounded-md bg-primary px-4 py-2 text-sm font-semibold text-[#07090D] hover:brightness-95 disabled:opacity-60"
      >
        {pending ? "Signing in…" : "Sign in"}
      </button>
    </form>
  );
}

export function SettingsForm() {
  return (
    <form
      className="grid max-w-lg gap-4"
      aria-label="Workspace settings"
      onSubmit={(e) => e.preventDefault()}
    >
      <section className="rounded-lg border border-border bg-surface p-4">
        <h2 className="text-sm font-semibold text-text">Profile</h2>
        <div className="mt-3 grid gap-3">
          <Field
            label="Full name"
            name="full_name"
            defaultValue="Demo Analyst"
          />
          <Field
            label="Email"
            name="email"
            type="email"
            defaultValue="analyst@example.com"
            hint="Demo address only."
          />
        </div>
      </section>
      <section className="rounded-lg border border-border bg-surface p-4">
        <h2 className="text-sm font-semibold text-text">Notifications</h2>
        <div className="mt-3 grid gap-3">
          <Field
            label="Webhook URL"
            name="webhook"
            placeholder="https://example.com/hook"
            hint="Optional demo webhook."
          />
        </div>
      </section>
      <button
        type="submit"
        className="w-fit rounded-md bg-primary px-4 py-2 text-sm font-semibold text-[#07090D] hover:brightness-95"
      >
        Save settings
      </button>
    </form>
  );
}

export function InvestigationNoteForm() {
  return (
    <form className="mt-3 space-y-2" onSubmit={(e) => e.preventDefault()}>
      <label htmlFor="inv-note" className="nexus-label">
        Add note (demo, not persisted)
      </label>
      <textarea
        id="inv-note"
        rows={2}
        className="nexus-input"
        placeholder="Observation, hypothesis, next step…"
      />
      <button
        type="submit"
        className="rounded-md bg-primary px-3 py-1.5 text-sm font-semibold text-[#07090D] hover:brightness-95"
      >
        Add note
      </button>
    </form>
  );
}
