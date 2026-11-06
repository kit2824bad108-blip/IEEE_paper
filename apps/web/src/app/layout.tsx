import type { Metadata } from "next";
import type { ReactNode } from "react";

import { Shell } from "@/components/shell";

import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "SkillGapAI — evidence-grounded learning roadmaps",
    template: "%s · SkillGapAI",
  },
  description:
    "Analyse the gap between your current skills and a target role, then generate an optimised, adaptive learning roadmap.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body>
        <a href="#main" className="skip-link">
          Skip to content
        </a>
        <Shell>{children}</Shell>
      </body>
    </html>
  );
}
