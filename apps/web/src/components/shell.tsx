"use client";

import {
  FlaskConical,
  GitBranch,
  LayoutDashboard,
  Route,
  Sparkles,
  Compass,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Overview", icon: Sparkles },
  { href: "/onboarding", label: "Onboarding", icon: Compass },
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/roadmap", label: "Roadmap", icon: Route },
  { href: "/roadmap/simulate", label: "Simulate", icon: GitBranch },
  { href: "/admin/graph", label: "Graph review", icon: ShieldCheckIcon },
  { href: "/admin/benchmark", label: "Benchmarks", icon: FlaskConical },
];

function ShieldCheckIcon(props: { className?: string }) {
  return <GitBranch {...props} />;
}

function isActive(pathname: string, href: string): boolean {
  if (href === "/") return pathname === "/";
  if (href === "/roadmap") return pathname === "/roadmap";
  return pathname === href || pathname.startsWith(`${href}/`);
}

export function Shell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-40 border-b border-ink/8 bg-paper/85 backdrop-blur-xl no-print">
        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-3 sm:px-6 lg:flex-row lg:items-center lg:justify-between">
          <Link
            href="/"
            className="flex items-center gap-3 rounded-lg focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent-600"
            aria-label="SkillGapAI home"
          >
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink text-white shadow-sm">
              <Sparkles className="h-4 w-4" aria-hidden="true" />
            </span>
            <span>
              <span className="block text-sm font-semibold tracking-tight">SkillGapAI</span>
              <span className="block text-[10px] font-medium uppercase tracking-[0.18em] text-ink/45">
                Research Edition 2.0
              </span>
            </span>
          </Link>

          <nav aria-label="Primary" className="-mx-1 overflow-x-auto">
            <ul className="flex items-center gap-1 px-1">
              {links.map((link) => {
                const Icon = link.icon;
                const active = isActive(pathname, link.href);
                return (
                  <li key={link.href}>
                    <Link
                      href={link.href}
                      aria-current={active ? "page" : undefined}
                      className={cn(
                        "flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-2 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-600",
                        active
                          ? "bg-ink text-white"
                          : "text-ink/60 hover:bg-ink/5 hover:text-ink",
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      {link.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        </div>
      </header>

      <main id="main" className="mx-auto w-full max-w-7xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        {children}
      </main>

      <footer className="border-t border-ink/8 py-6 text-xs text-ink/45 no-print">
        <div className="mx-auto flex max-w-7xl flex-col gap-2 px-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
          <p>
            SkillGapAI · MIT licensed research artifact · every number traces to a stored run
          </p>
          <p className="font-mono">sga-core 2.0 · 1|prec|ΣwC</p>
        </div>
      </footer>
    </div>
  );
}
