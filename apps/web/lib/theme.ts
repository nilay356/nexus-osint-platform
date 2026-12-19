export const theme = {
  bg: "#07090D",
  surface: "#0D1117",
  border: "#1F2937",
  primary: "#B7FF3C",
  secondary: "#5EE7FF",
  text: "#F5F7FA",
  muted: "#8B949E",
} as const;

export type ThemeTokens = typeof theme;
