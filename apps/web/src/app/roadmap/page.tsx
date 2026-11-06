"use client";

import { CalendarRange, Clock3, Download, GitBranch, Printer, Route, Sparkles } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { Alert, Badge, Button, Card, PageHeader, Spinner, Stat } from "@/components/ui";
import { apiFetch, endpoints, postJson } from "@/lib/api";
import { criticalPath, downloadFile, roadmapToCsv } from "@/lib/roadmap";
import type { Roadmap } from "@/lib/types";
import { cn, formatHours, formatPercent, formatWeeks } from "@/lib/utils";

async function loadOrCreateRoadmap(): Promise<Roadmap> {
  const params = new URLSearchParams(window.location.search);
  const explicit = params.get("roadmap");
  const stored = window.localStorage.getItem("sga_roadmap_id");
  const candidate = explicit ?? stored;
  if (candidate) {
    try {
      return await apiFetch<Roadmap>(endpoints.roadmap(candidate));
    } catch {
      window.localStorage.removeItem("sga_roadmap_id");
    }
  }
  const created = await postJson<Roadmap>(endpoints.roadmaps, {
    learner_id: "l_demo",
    role_id: "r_ds",
    weekly_hours: 8,
    deadline_weeks: 26,
    cost_cap: 150,
  });
  window.localStorage.setItem("sga_roadmap_id", created.roadmap_id);
  return created;
}

export default function RoadmapPage() {
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    loadOrCreateRoadmap()
      .then((result) => {
        if (!cancelled) setRoadmap(result);
      })
      .catch((caught) => {
        if (!cancelled) setError(caught instanceof Error ? caught.message : "Could not load the roadmap");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const orderedTasks = useMemo(() => {
    if (!roadmap) return [];
    const byId = new Map(roadmap.tasks.map((task) => [task.skill_id, task]));
    return roadmap.order
      .map((skillId) => byId.get(skillId))
      .filter((task): task is NonNullable<typeof task> => Boolean(task));
  }, [roadmap]);

  const critical = useMemo(() => (roadmap ? criticalPath(roadmap.tasks) : new Set<string>()), [roadmap]);

  if (loading) return <Spinner label="Solving the roadmap" />;
  if (error) {
    return (
      <Alert tone="danger" title="Could not load the roadmap">
        {error}. Start from <Link className="underline" href="/onboarding">onboarding</Link>.
      </Alert>
    );
  }
  if (!roadmap) return null;

  const weeksCount = Math.max(
    1,
    Math.ceil(
      Math.max(
        roadmap.objective.calendar_weeks,
        ...roadmap.tasks.map((task) => task.week_end),
        1,
      ),
    ),
  );
  const weekTicks = Array.from({ length: weeksCount }, (_, index) => index + 1);

  return (
    <div>
      <PageHeader
        eyebrow={`Roadmap v${roadmap.version}`}
        title={`${roadmap.role_title} in ${formatWeeks(roadmap.objective.calendar_weeks)}`}
        description={`${roadmap.tasks.length} tasks · ${formatHours(roadmap.tasks.reduce((total, task) => total + task.hours, 0))} of study · ${roadmap.solver.name} with a ${formatPercent(roadmap.solver.gap, 2)} gap certificate.`}
        actions={
          <>
            <Button variant="secondary" onClick={() => window.print()}>
              <Printer className="h-4 w-4" aria-hidden="true" /> Print
            </Button>
            <Button
              variant="secondary"
              onClick={() =>
                downloadFile(
                  `${roadmap.roadmap_id}.json`,
                  JSON.stringify(roadmap, null, 2),
                  "application/json",
                )
              }
            >
              <Download className="h-4 w-4" aria-hidden="true" /> JSON
            </Button>
            <Button
              variant="secondary"
              onClick={() => downloadFile(`${roadmap.roadmap_id}.csv`, roadmapToCsv(roadmap), "text/csv")}
            >
              <Download className="h-4 w-4" aria-hidden="true" /> CSV
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <Stat label="Weighted completion" value={roadmap.objective.Z.toFixed(1)} hint="Σ wⱼCⱼ in hours" />
        </Card>
        <Card>
          <Stat label="Calendar" value={formatWeeks(roadmap.objective.calendar_weeks)} hint={`${roadmap.state.weekly_hours ?? 8} h/week`} tone="accent" />
        </Card>
        <Card>
          <Stat label="Ready at deadline" value={formatPercent(roadmap.objective.readiness_at_deadline, 1)} hint="honest deadline metric" />
        </Card>
        <Card>
          <Stat label="Monetary cost" value={`${roadmap.objective.total_cost.toFixed(0)}`} hint="selected tasks" />
        </Card>
      </div>

      <Card className="mt-4">
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-lg font-semibold">Weekly plan</h2>
            <p className="mt-1 text-sm text-ink/55">
              Bars show calendar placement. The warm bars form the duration-critical
              path — the longest prerequisite chain.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Badge tone="accent">
              <CalendarRange className="h-3.5 w-3.5" aria-hidden="true" /> {weeksCount} weeks
            </Badge>
            <Badge tone="neutral">
              <GitBranch className="h-3.5 w-3.5" aria-hidden="true" /> {critical.size} critical
            </Badge>
            <Badge tone="success">
              <Sparkles className="h-3.5 w-3.5" aria-hidden="true" /> {roadmap.solver.name}
            </Badge>
          </div>
        </div>

        <div className="mt-5 overflow-x-auto pb-2">
          <div className="min-w-[680px]">
            <div className="flex items-center gap-3">
              <div className="w-40 shrink-0" />
              <div
                className="grid flex-1 text-[10px] font-medium text-ink/40"
                style={{ gridTemplateColumns: `repeat(${weeksCount}, minmax(0, 1fr))` }}
              >
                {weekTicks.map((week) => (
                  <span key={week} className="text-center">
                    {week === 1 || week % 5 === 0 ? `W${week}` : ""}
                  </span>
                ))}
              </div>
            </div>
            <div className="mt-2 space-y-2">
              {roadmap.tasks
                .slice()
                .sort((a, b) => a.week_start - b.week_start || a.week_end - b.week_end)
                .map((task) => {
                  const left = ((task.week_start - 1) / weeksCount) * 100;
                  const width = Math.max(2.5, ((task.week_end - task.week_start + 1) / weeksCount) * 100);
                  const onCritical = critical.has(task.skill_id);
                  return (
                    <div key={task.skill_id} className="flex items-center gap-3">
                      <div className="w-40 shrink-0 truncate text-right text-xs font-medium text-ink/65" title={task.name}>
                        {task.name}
                      </div>
                      <div
                        className="gantt-grid relative h-8 flex-1 rounded-lg bg-ink/[0.04]"
                        style={{ ["--weeks" as string]: weeksCount }}
                      >
                        <div
                          className={cn(
                            "absolute inset-y-1 flex items-center overflow-hidden rounded-md px-2 text-[10px] font-semibold text-white shadow-sm",
                            onCritical ? "bg-warm" : "bg-accent-600",
                          )}
                          style={{ left: `${left}%`, width: `${width}%` }}
                          title={`${task.name}: weeks ${task.week_start}–${task.week_end}, ${task.hours.toFixed(1)} h`}
                        >
                          <span className="truncate">{task.hours.toFixed(0)}h</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
            </div>
          </div>
        </div>

        <div className="mt-5 flex flex-wrap gap-2 no-print">
          <Link href={`/roadmap/simulate?roadmap=${roadmap.roadmap_id}`} className="btn-primary">
            <Route className="h-4 w-4" aria-hidden="true" /> Simulate a change
          </Link>
          <Link href={`/dashboard?learner=${roadmap.learner_id}&role=${roadmap.role_id}`} className="btn-secondary">
            Back to dashboard
          </Link>
        </div>
      </Card>

      <section className="mt-6" aria-labelledby="task-list">
        <div className="mb-3 flex items-end justify-between">
          <div>
            <h2 id="task-list" className="text-lg font-semibold">
              Task order
            </h2>
            <p className="mt-1 text-sm text-ink/55">
              The order is the optimisation result, not a manually sorted list.
            </p>
          </div>
          <Badge tone="neutral">
            <Clock3 className="h-3.5 w-3.5" aria-hidden="true" />
            {roadmap.objective.covered_weight === 1 ? "full coverage" : `${formatPercent(roadmap.objective.covered_weight)} coverage`}
          </Badge>
        </div>
        <ol className="grid gap-3 lg:grid-cols-2">
          {orderedTasks.map((task, index) => (
            <li key={task.skill_id}>
              <Card className={cn("h-full", critical.has(task.skill_id) && "border-warm/40")}>
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3">
                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-ink/5 font-mono text-xs font-semibold text-ink/55">
                      {String(index + 1).padStart(2, "0")}
                    </span>
                    <div>
                      <h3 className="font-semibold">{task.name}</h3>
                      <p className="mt-0.5 text-xs text-ink/50">
                        {formatHours(task.hours)} · weight {task.weight.toFixed(2)} · week {task.week_start}–{task.week_end}
                      </p>
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    {critical.has(task.skill_id) ? <Badge tone="warn">critical</Badge> : null}
                    {task.cost > 0 ? <Badge tone="neutral">cost {task.cost.toFixed(0)}</Badge> : null}
                  </div>
                </div>
                {task.prerequisites.length ? (
                  <div className="mt-3 flex flex-wrap items-center gap-1.5">
                    <span className="text-[10px] font-semibold uppercase tracking-wider text-ink/40">
                      after
                    </span>
                    {task.prerequisites.map((prereq) => (
                      <span key={prereq} className="pill bg-ink/5 text-[10px] text-ink/60">
                        {prereq.replaceAll("-", " ")}
                      </span>
                    ))}
                  </div>
                ) : null}
                {task.evidence.length ? (
                  <blockquote className="mt-3 border-l-2 border-accent-300 pl-3 text-xs italic leading-5 text-ink/55">
                    “{task.evidence[0].quote}”
                  </blockquote>
                ) : null}
              </Card>
            </li>
          ))}
        </ol>
      </section>

      {roadmap.replan_history.length ? (
        <Card className="mt-6">
          <h2 className="text-lg font-semibold">Replan history</h2>
          <ul className="mt-3 space-y-2 text-sm text-ink/60">
            {roadmap.replan_history.map((entry, index) => (
              <li key={index} className="flex flex-wrap items-center justify-between gap-2 border-b border-ink/5 pb-2 last:border-0">
                <span>
                  v{String(entry.version ?? index + 2)} · {String(entry.event ?? "event")} ·{" "}
                  {String(entry.strategy ?? "")}
                </span>
                <span className="font-mono text-xs">
                  regret {formatPercent(Number(entry.relative_regret ?? 0), 2)} · τ {Number(entry.tau ?? 1).toFixed(2)}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}
    </div>
  );
}
