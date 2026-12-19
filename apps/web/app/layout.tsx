import type { Metadata } from "next";
import "../styles/globals.css";
import { Shell } from "../components/Shell";

export const metadata: Metadata = {
  title: {
    default: "NEXUS — OSINT Investigations (demo)",
    template: "%s · NEXUS",
  },
  description:
    "Entity-centric OSINT investigation workspace. Demo mode with synthetic data only.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
