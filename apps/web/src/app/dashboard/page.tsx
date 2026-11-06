"use client";

import { ArrowRight, CalendarClock, Target, TrendingUp, UserRound } from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";

import { Alert, Badge, Button, Card, PageHeader, ProgressRing, SkillBar, Spinner, Stat } from "@/components/ui";
import { apiFetch, endpoints } from "@/lib/api";
import type { GapAnalysis, Learner, Role } from "@/lib/types";
import { formatPercent } from "@/lib/utils";

const GapRadar = dynamic(() => import("@/components/charts/gap-radar"), {
  ssr: false,
  loading: () => <div className="h-80 animate-pulse rounded-xl bg-ink/5" aria-label="Loading radar chart" />,
});

export default function DashboardPage() {
  const [learners, setLearners] = useState<Learner[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [learnerId, setLearnerId] = useState("l_demo");
  const [roleId, setRoleId] = useState("r_ds");
  const [gap, setGap] = useState<GapAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const learnerParam = params.get("learner");
    const roleParam = params.get("role");
    if (learnerParam) setLearnerId(learnerParam);
    if (roleParam) setRoleId(roleParam);
    Promise.all([apiFetch<Learner[]>(endpoints.learners), apiFetch<Role[]>(endpoints.roles)])
      .then(([learnerList, roleList]) => {
        setLearners(learnerList);
        setRoles(roleList);
      })
      .catch((caught) => setError(caught instanceof Error ? caught.message : "Could not load profiles"));
  }, []);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    apiFetch<GapAnalysis>(endpoints.gap, {
      method: "POST",
      body: JSON.stringify({ learner_id: learnerId, role_id: roleId }),
    })
      .then((result) => {
        if (!cancelled) setGap(result);
      })
      .catch((caught) => {
        if (!cancelled) setError(caught instanceof Error ? caught.message : "Could not analyse the gap");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [learnerId, roleId]);

  const radarData = useMemo(() => {
    if (!gap) return [];
    return [...gap.missing_skills, ...gap.mastered_skills].map((item) => ({
      name: item.name.length > 14 ? `${item.name.slice(0, 13)}…` : item.name,
      mastery: item.mastery,
      relevance: item.relevance,
    }));
  }, [gap]);

  const learner = learners.find((item) => item.id === learnerId);

  return (
    <div>
      <PageHeader
        eyebrow="Dashboard"
        title="Your readiness, honestly measured"
        description="Weighted coverage is necessary but not sufficient. The deadline metric only counts role skills the calendar plan actually completes in time."
        actions={
          <>
            <select
              aria-label="Learner"
              className="input w-auto"
              value={learnerId}
              onChange={(event) => setLearnerId(event.target.value)}
            >
              {learners.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.name}
                </option>
              ))}
            </select>
            <select
              aria-label="Target role"
              className="input w-auto"
              value={roleId}
              onChange={(event) => setRoleId(event.target.value)}
            >
              {roles.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.title}
                </option>
              ))}
            </select>
          </>
        }
      />

      {error ? <div className="mb-4"><Alert tone="danger" title="Could not load the dashboard">{error}</Alert></div> : null}
      {loading || !gap ? <Spinner label="Computing weighted coverage" /> : null}

      {gap ? (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-[0.85fr_1.15fr]">
            <Card className="flex flex-col items-center justify-center bg-gradient-to-br from-white to-accent-50/60 text-center">
              <ProgressRing value={gap.readiness} label="weighted role coverage" />
              <div className="mt-5 flex flex-wrap justify-center gap-2">
                <Badge tone="accent">
                  <UserRound className="h-3.5 w-3.5" aria-hidden="true" />
                  {learner?.name ?? learnerId}
                </Badge>
                <Badge tone="neutral">
                  <Target className="h-3.5 w-3.5" aria-hidden="true" />
                  {gap.role_title}
                </Badge>
              </div>
              <p className="mt-4 max-w-xs text-xs leading-5 text-ink/50">
                Σ relevance × mastery / Σ relevance across the role&apos;s skills.
                Mastery above 80% requires assessment verification.
              </p>
            </Card>

            <Card>
              <div className="flex items-center justify-between">
                <div>
                  <h2 className="text-lg font-semibold">Role weights vs mastery</h2>
                  <p className="mt-1 text-sm text-ink/55">
                    The gap is largest where the orange edge reaches past your
                    green area.
                  </p>
                </div>
                <Badge tone="warn">gap radar</Badge>
              </div>
              <GapRadar data={radarData} />
            </Card>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <Card className="flex items-start gap-4">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-accent-100 text-accent-800">
                <TrendingUp className="h-5 w-5" aria-hidden="true" />
              </span>
              <div>
                <Stat label="Current readiness" value={formatPercent(gap.readiness, 1)} hint="weighted coverage" />
              </div>
            </Card>
            <Card className="flex items-start gap-4">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-100 text-amber-800">
                <CalendarClock className="h-5 w-5" aria-hidden="true" />
              </span>
              <div>
                <Stat
                  label="Ready at deadline"
                  value={formatPercent(gap.readiness_at_deadline, 1)}
                  hint={gap.deadline_weeks ? `by week ${gap.deadline_weeks}` : "no deadline set"}
                  tone="accent"
                />
              </div>
            </Card>
            <Card className="flex items-start gap-4">
              <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-ink/5 text-ink/70">
                <Target className="h-5 w-5" aria-hidden="true" />
              </span>
              <div>
                <Stat label="Open skills" value={String(gap.missing_skills.length)} hint={`${gap.mastered_skills.length} already covered`} />
              </div>
            </Card>
          </div>

          <Card>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-lg font-semibold">Missing skills, ordered by weighted gap</h2>
                <p className="mt-1 text-sm text-ink/55">
                  Gap = role relevance × (1 − mastery). The planner uses the same
                  weights, so this order is not cosmetic.
                </p>
              </div>
              <Link href="/onboarding" className="btn-secondary no-print">
                Adjust constraints
              </Link>
            </div>
            <ul className="mt-5 divide-y divide-ink/8">
              {gap.missing_skills.map((item) => (
                <li key={item.skill_id} className="grid gap-3 py-3 sm:grid-cols-[1fr_1.2fr_auto] sm:items-center">
                  <div>
                    <p className="text-sm font-semibold">{item.name}</p>
                    <p className="text-xs text-ink/45">
                      relevance {item.relevance.toFixed(2)} · mastery {formatPercent(item.mastery)}
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <SkillBar value={item.mastery} />
                    <SkillBar value={item.gap} tone="warm" />
                  </div>
                  <Badge tone="warn">gap {formatPercent(item.gap, 1)}</Badge>
                </li>
              ))}
              {!gap.missing_skills.length ? (
                <li className="py-6 text-sm text-ink/55">No missing skills. Build a shorter maintenance plan instead.</li>
              ) : null}
            </ul>
          </Card>

          <div className="flex flex-wrap gap-2">
            <Link href="/roadmap" className="btn-primary">
              Open optimised roadmap <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
            <Link href="/roadmap/simulate" className="btn-secondary">
              Simulate a change
            </Link>
          </div>
        </div>
      ) : null}
    </div>
  );
}
