import type { Config } from "tailwindcss";

/**
 * NEXUS shared Tailwind preset — single source of truth for theme tokens.
 * Exact hex values are mandatory (ARCHITECTURE.md §2).
 */
const preset: Partial<Config> = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        bg: "#07090D",
        surface: "#0D1117",
        elevated: "#131A24",
        border: "#1F2937",
        primary: "#B7FF3C",
        secondary: "#5EE7FF",
        text: "#F5F7FA",
        muted: "#8B949E",
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
        mono: [
          "JetBrains Mono",
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "monospace",
        ],
      },
      fontSize: {
        xs: ["0.75rem", { lineHeight: "1rem" }],
        sm: ["0.8125rem", { lineHeight: "1.25rem" }],
        base: ["0.875rem", { lineHeight: "1.5rem" }],
      },
      borderRadius: {
        md: "8px",
        lg: "12px",
      },
    },
  },
  plugins: [],
};

export default preset;
