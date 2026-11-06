import {
  ArrowRight,
  BadgeCheck,
  Gauge,
  GitBranch,
  Layers,
  Route,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import Link from "next/link";

import { Badge, Card, ProgressRing, Stat } from "@/components/ui";

const steps = [
  {
    title: "Ground the evidence",
    body: "Upload a resume. Every extracted skill must cite a verbatim span or wait for human review — hallucinations cannot enter the graph.",
    icon: ShieldCheck,
  },
  {
    title: "Compile the gap",
    body: "Role relevance and verified mastery become processing times and weights. The gap is a scheduling instance, not a checklist.",
    icon: Gauge,
  },
  {
    title: "Optimise the order",
    body: "Exact DP, CP-SAT and A* minimise weighted completion time, so high-value skills become job-ready first.",
    icon: Route,
  },
];

const contributions = [
  {
    id: "N1",
    title: "Order-sensitive objective",
    body: "Roadmaps are linear extensions of a prerequisite DAG scored by Σ wⱼCⱼ. The old Σ pⱼ objective had zero variance across every valid order; the variance witness is an executable test.",
    icon: Layers,
  },
  {
    id: "N2",
    title: "Grounded extraction",
    body: "Span verification, confidence gates and taxonomy normalisation run after the model. The LLM proposes; deterministic code disposes.",
    icon: ShieldCheck,
  },
  {
    id: "N4/N5",
    title: "Adaptive and budget-aware",
    body: "Events trigger low-regret repairs with a measured stability cost. Cost caps and weekly budgets produce an explicit Pareto front, not a hidden compromise.",
    icon: GitBranch,
  },
];

export default function LandingPage() {
  return (
    <div className="space-y-14">
      <section className="grid items-center gap-8 lg:grid-cols-[1.15fr_0.85fr]">
        <div className="animate-rise">
          <Badge tone="accent" className="mb-5">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            Research Edition 2.0
          </Badge>
          <h1 className="max-w-3xl text-4xl font-semibold leading-[1.08] tracking-tight sm:text-5xl lg:text-6xl">
            Close the gap between{" "}
            <span className="text-accent-700">what you know</span> and the role
            you want.
          </h1>
          <p className="mt-5 max-w-2xl text-base leading-7 text-ink/65 sm:text-lg">
            SkillGapAI turns a resume and a target role into an evidence-grounded,
            mathematically optimised learning roadmap — then replans when life
            changes. No invented skills, no arbitrary ordering, no black box.
          </p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link href="/onboarding" className="btn-primary">
              Build my roadmap
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link href="/dashboard" className="btn-secondary">
              Explore the dashboard
            </Link>
          </div>
          <dl className="mt-9 grid max-w-xl grid-cols-3 gap-5 border-t border-ink/10 pt-6">
            <Stat label="Objective" value="Σ wⱼCⱼ" hint="weighted completion" />
            <Stat label="Solvers" value="DP · CP-SAT · A*" hint="exact + anytime" />
            <Stat label="Grounding" value="3 gates" hint="span · confidence · taxonomy" />
          </dl>
        </div>

        <Card className="relative overflow-hidden border-accent-200/70 bg-gradient-to-br from-white via-white to-accent-50/70 p-6 animate-rise">
          <div className="absolute -right-16 -top-16 h-48 w-48 rounded-full bg-accent-200/40 blur-2xl" aria-hidden="true" />
          <div className="relative">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-accent-700">
                  Live preview
                </p>
                <p className="mt-1 text-lg font-semibold">Data Scientist roadmap</p>
              </div>
              <Badge tone="success">
                <BadgeCheck className="h-3.5 w-3.5" aria-hidden="true" />
                dp-exact
              </Badge>
            </div>
            <div className="mt-6 flex items-center gap-6">
              <ProgressRing value={0.78} label="ready by week 26" size={150} />
              <div className="space-y-4 text-sm">
                <div>
                  <p className="text-xs uppercase tracking-wider text-ink/45">Weighted gap</p>
                  <p className="text-xl font-semibold">0.75 → 0.22</p>
                </div>
                <div>
                  <p className="text-xs uppercase tracking-wider text-ink/45">Calendar</p>
                  <p className="text-xl font-semibold">37.5 weeks</p>
                </div>
                <div>
                  <p className="text-xs uppercase tracking-wider text-ink/45">Certified gap</p>
                  <p className="text-xl font-semibold text-accent-700">0.0%</p>
                </div>
              </div>
            </div>
            <div className="mt-6 space-y-2.5" aria-hidden="true">
              {[
                ["SQL", 38, 0],
                ["Statistics", 22, 1],
                ["Python", 34, 1],
                ["pandas", 18, 2],
                ["ML", 30, 3],
                ["scikit-learn", 24, 4],
              ].map(([label, width, offset], index) => (
                <div key={String(label)} className="flex items-center gap-3">
                  <span className="w-24 shrink-0 truncate text-right text-[11px] font-medium text-ink/55">
                    {label}
                  </span>
                  <div className="relative h-2.5 flex-1 rounded-full bg-ink/6">
                    <div
                      className={
                        index < 3
                          ? "absolute h-2.5 rounded-full bg-accent-600"
                          : "absolute h-2.5 rounded-full bg-accent-300"
                      }
                      style={{ left: `${Number(offset) * 13}%`, width: `${Number(width)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
            <p className="mt-5 text-[11px] leading-5 text-ink/45">
              Illustrative seed data. Every number in the app links to a stored
              plan or run record.
            </p>
          </div>
        </Card>
      </section>

      <section aria-labelledby="how-it-works">
        <div className="mb-6 flex items-end justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-accent-700">
              How it works
            </p>
            <h2 id="how-it-works" className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
              Evidence in, optimised order out.
            </h2>
          </div>
          <Link href="/onboarding" className="btn-ghost hidden sm:inline-flex">
            Start onboarding <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {steps.map((step, index) => {
            const Icon = step.icon;
            return (
              <Card key={step.title} className="group transition hover:-translate-y-0.5 hover:border-accent-300">
                <div className="flex items-center justify-between">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-100 text-accent-800">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <span className="font-mono text-xs text-ink/35">0{index + 1}</span>
                </div>
                <h3 className="mt-5 text-lg font-semibold">{step.title}</h3>
                <p className="mt-2 text-sm leading-6 text-ink/60">{step.body}</p>
              </Card>
            );
          })}
        </div>
      </section>

      <section aria-labelledby="contributions">
        <div className="mb-6">
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-accent-700">
            What is new
          </p>
          <h2 id="contributions" className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
            Six contributions, one measurable artifact.
          </h2>
        </div>
        <div className="grid gap-4 lg:grid-cols-3">
          {contributions.map((item) => {
            const Icon = item.icon;
            return (
              <Card key={item.id} className="flex flex-col">
                <div className="flex items-center gap-3">
                  <span className="font-mono text-xs font-semibold text-accent-700">{item.id}</span>
                  <Icon className="h-4 w-4 text-accent-600" aria-hidden="true" />
                </div>
                <h3 className="mt-3 text-lg font-semibold">{item.title}</h3>
                <p className="mt-2 flex-1 text-sm leading-6 text-ink/60">{item.body}</p>
              </Card>
            );
          })}
        </div>
      </section>

      <section className="overflow-hidden rounded-3xl bg-ink p-8 text-white sm:p-10">
        <div className="flex flex-col gap-6 sm:flex-row sm:items-center sm:justify-between">
          <div className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-accent-300">
              Ready when you are
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
              Turn four hours a week into a defensible plan.
            </h2>
            <p className="mt-2 text-sm leading-6 text-white/65">
              The demo is seeded with a Data Analyst, Data Scientist and ML
              Engineer path. No LLM key required.
            </p>
          </div>
          <Link href="/onboarding" className="btn bg-white text-ink hover:bg-accent-50">
            Start onboarding <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </section>
    </div>
  );
}
