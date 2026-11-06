"use client";

import { AlertTriangle, ArrowRight, CheckCircle2, GitBranch, RotateCcw } from "lucide-react";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { Alert, Badge, Button, Card, Field, PageHeader, Slider, Spinner, Stat } from "@/components/ui";
import { apiFetch, endpoints, postJson } from "@/lib/api";
import type { PlanEventResponse, Roadmap } from "@/lib/types";
import { formatPercent, formatWeeks } from "@/lib/utils";

type PendingEvent = {
  type: "skill_completed" | "skill_failed" | "budget_change" | "deadline_change";
  payload: Record<string, unknown>;
  label: string;
};

async function fetchRoadmap(): Promise<Roadmap> {
  const params = new URLSearchParams(window.location.search);
  const candidate = params.get("roadmap") ?? window.localStorage.getItem("sga_roadmap_id");
  if (candidate) {
    try {
      return await apiFetch<Roadmap>(endpoints.roadmap(candidate));
    } catch {
      // fall through to a fresh plan
    }
  }
  const created = await postJson<Roadmap>(endpoints.roadmaps, {
    learner_id: "l_demo",
    role_id: "r_ds",
    weekly_hours: 8,
    deadline_weeks: 26,
  });
  window.localStorage.setItem("sga_roadmap_id", created.roadmap_id);
  return created;
}

export default function SimulatePage() {
  const [roadmap, setRoadmap] = useState<Roadmap | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [preview, setPreview] = useState<PlanEventResponse | null>(null);
  const [pending, setPending] = useState<PendingEvent | null>(null);
  const [selectedSkill, setSelectedSkill] = useState("");
  const [weekly, setWeekly] = useState(8);
  const [deadline, setDeadline] = useState(26);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchRoadmap()
      .then((result) => {
        if (cancelled) return;
        setRoadmap(result);
        setWeekly(Number(result.state.weekly_hours ?? 8));
        setDeadline(Number(result.state.deadline_weeks ?? 26));
        setSelectedSkill(result.order[0] ?? "");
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

  const skillNames = useMemo(() => {
    const map = new Map<string, string>();
    for (const task of roadmap?.tasks ?? []) map.set(task.skill_id, task.name);
    return map;
  }, [roadmap]);

  async function runPreview(event: PendingEvent) {
    if (!roadmap) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const response = await postJson<PlanEventResponse>(endpoints.events(roadmap.roadmap_id), {
        type: event.type,
        payload: event.payload,
        preview: true,
      });
      setPreview(response);
      setPending(event);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Simulation failed");
    } finally {
      setBusy(false);
    }
  }

  async function commit() {
    if (!roadmap || !pending) return;
    setBusy(true);
    setError(null);
    try {
      const response = await postJson<PlanEventResponse>(endpoints.events(roadmap.roadmap_id), {
        type: pending.type,
        payload: pending.payload,
        preview: false,
      });
      setRoadmap(response.roadmap);
      setPreview(null);
      setPending(null);
      setSelectedSkill(response.roadmap.order[0] ?? "");
      setNotice(`Committed version ${response.roadmap.version}. The stored plan and learner state now reflect this event.`);
      window.localStorage.setItem("sga_roadmap_id", response.roadmap.roadmap_id);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not commit the event");
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setPreview(null);
    setPending(null);
    setNotice(null);
    if (roadmap) {
      setWeekly(Number(roadmap.state.weekly_hours ?? 8));
      setDeadline(Number(roadmap.state.deadline_weeks ?? 26));
      setSelectedSkill(roadmap.order[0] ?? "");
    }
  }

  if (loading) return <Spinner label="Loading the current plan" />;
  if (error && !roadmap) return <Alert tone="danger" title="Could not load the simulation">{error}</Alert>;
  if (!roadmap) return null;

  return (
    <div>
      <PageHeader
        eyebrow={`What-if · roadmap v${roadmap.version}`}
        title="Change one thing. See the cost before you commit."
        description="Every preview runs the real suffix-repair and full-replan comparison. Nothing is written until you commit."
        actions={
          <Link href={`/roadmap?roadmap=${roadmap.roadmap_id}`} className="btn-secondary">
            Back to the plan
          </Link>
        }
      />

      {error ? <div className="mb-4"><Alert tone="danger" title="Simulation error">{error}</Alert></div> : null}
      {notice ? <div className="mb-4"><Alert tone="success" title="Plan updated">{notice}</Alert></div> : null}

      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-4">
          <Card>
            <h2 className="text-lg font-semibold">Skill event</h2>
            <p className="mt-1 text-sm leading-6 text-ink/60">
              Completing a skill removes it from the residual problem. Failing it
              inflates its duration by 1.5× and preserves the in-progress freeze.
            </p>
            <div className="mt-4">
              <Field label="Skill" htmlFor="skill">
                <select
                  id="skill"
                  className="input"
                  value={selectedSkill}
                  onChange={(event) => setSelectedSkill(event.target.value)}
                >
                  {roadmap.order.map((skillId) => (
                    <option key={skillId} value={skillId}>
                      {skillNames.get(skillId) ?? skillId}
                    </option>
                  ))}
                </select>
              </Field>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button
                disabled={!selectedSkill || busy}
                onClick={() =>
                  runPreview({
                    type: "skill_completed",
                    payload: { skill_id: selectedSkill },
                    label: "Complete skill",
                  })
                }
              >
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" /> Preview completion
              </Button>
              <Button
                variant="danger"
                disabled={!selectedSkill || busy}
                onClick={() =>
                  runPreview({
                    type: "skill_failed",
                    payload: { skill_id: selectedSkill },
                    label: "Fail skill",
                  })
                }
              >
                <AlertTriangle className="h-4 w-4" aria-hidden="true" /> Preview failure
              </Button>
            </div>
          </Card>

          <Card>
            <h2 className="text-lg font-semibold">Budget or deadline</h2>
            <div className="mt-4 space-y-5">
              <Field label={`Weekly hours · ${weekly}`} htmlFor="weekly">
                <Slider id="weekly" value={weekly} min={2} max={30} step={1} onChange={setWeekly} suffix="h" />
              </Field>
              <Field label={`Deadline · ${deadline} weeks`} htmlFor="deadline">
                <Slider id="deadline" value={deadline} min={4} max={52} step={1} onChange={setDeadline} suffix="w" />
              </Field>
            </div>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button
                variant="secondary"
                disabled={busy}
                onClick={() =>
                  runPreview({
                    type: "budget_change",
                    payload: { weekly_hours: weekly },
                    label: "Budget change",
                  })
                }
              >
                <GitBranch className="h-4 w-4" aria-hidden="true" /> Preview budget
              </Button>
              <Button
                variant="secondary"
                disabled={busy}
                onClick={() =>
                  runPreview({
                    type: "deadline_change",
                    payload: { deadline_weeks: deadline },
                    label: "Deadline change",
                  })
                }
              >
                <GitBranch className="h-4 w-4" aria-hidden="true" /> Preview deadline
              </Button>
            </div>
          </Card>

          <Card className="bg-paper/60">
            <h2 className="text-sm font-semibold uppercase tracking-[0.12em] text-ink/50">
              Current objective
            </h2>
            <div className="mt-4 grid grid-cols-2 gap-4">
              <Stat label="Z" value={roadmap.objective.Z.toFixed(1)} />
              <Stat label="Weeks" value={formatWeeks(roadmap.objective.calendar_weeks)} />
              <Stat label="Ready at deadline" value={formatPercent(roadmap.objective.readiness_at_deadline, 1)} />
              <Stat label="Cost" value={roadmap.objective.total_cost.toFixed(0)} />
            </div>
          </Card>
        </div>

        <Card className="min-h-[420px]">
          {!preview ? (
            <div className="flex h-full min-h-[360px] flex-col items-center justify-center text-center">
              <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-ink/5 text-ink/40">
                <GitBranch className="h-6 w-6" aria-hidden="true" />
              </span>
              <h2 className="mt-4 text-lg font-semibold">Nothing simulated yet</h2>
              <p className="mt-2 max-w-sm text-sm leading-6 text-ink/55">
                Pick a skill or move a constraint. The preview will show the diff,
                regret, plan stability and the new ETA before anything is stored.
              </p>
            </div>
          ) : (
            <div className="animate-rise">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-[0.14em] text-accent-700">
                    Preview · {pending?.label}
                  </p>
                  <h2 className="mt-1 text-xl font-semibold">
                    {preview.triggered ? "Re-plan recommended" : "Keep the current order"}
                  </h2>
                </div>
                <Badge tone={preview.triggered ? "warn" : "success"}>
                  {preview.strategy}
                </Badge>
              </div>

              <div className="mt-5 grid grid-cols-3 gap-3 rounded-xl bg-paper p-4">
                <Stat label="Regret" value={formatPercent(preview.relative_regret, 2)} hint="vs full replan" />
                <Stat label="Stability τ" value={preview.tau.toFixed(2)} hint="1 = identical" />
                <Stat
                  label="New ETA"
                  value={formatWeeks(preview.roadmap.objective.calendar_weeks)}
                  hint={`v${preview.roadmap.version} preview`}
                  tone="accent"
                />
              </div>

              <div className="mt-5 space-y-3">
                <DiffRow label="Added" values={preview.diff.added ?? []} tone="success" />
                <DiffRow label="Removed" values={preview.diff.removed ?? []} tone="danger" />
                <DiffRow label="Reordered" values={preview.diff.reordered ?? []} tone="warn" />
              </div>

              <p className="mt-5 text-xs leading-5 text-ink/50">
                {preview.triggered
                  ? "Predicted regret exceeds the 3% threshold, so the system proposes a full re-plan."
                  : "The predicted regret is below the 3% threshold. Re-planning would cost more trust than it saves, so the current order is kept."}
              </p>

              <div className="mt-6 flex flex-wrap gap-2">
                <Button onClick={commit} disabled={busy}>
                  Commit version {preview.roadmap.version} <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Button>
                <Button variant="ghost" onClick={reset} disabled={busy}>
                  <RotateCcw className="h-4 w-4" aria-hidden="true" /> Discard preview
                </Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function DiffRow({
  label,
  values,
  tone,
}: {
  label: string;
  values: string[];
  tone: "success" | "danger" | "warn";
}) {
  return (
    <div className="flex flex-wrap items-center gap-2">
      <span className="w-20 text-xs font-semibold uppercase tracking-wider text-ink/45">{label}</span>
      {values.length ? (
        values.map((value) => (
          <Badge key={value} tone={tone}>
            {value.replaceAll("-", " ")}
          </Badge>
        ))
      ) : (
        <span className="text-xs text-ink/35">none</span>
      )}
    </div>
  );
}
