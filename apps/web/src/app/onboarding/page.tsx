"use client";

import {
  ArrowLeft,
  ArrowRight,
  Check,
  FileText,
  ShieldCheck,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import {
  Alert,
  Badge,
  Button,
  Card,
  Field,
  PageHeader,
  Slider,
  Spinner,
} from "@/components/ui";
import { apiFetch, endpoints, postJson } from "@/lib/api";
import type { Learner, ResumeParse, Roadmap, Role } from "@/lib/types";
import { cn, formatPercent } from "@/lib/utils";

const STEP_LABELS = ["Resume", "Target role", "Constraints"];

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState(1);
  const [learners, setLearners] = useState<Learner[]>([]);
  const [roles, setRoles] = useState<Role[]>([]);
  const [learnerId, setLearnerId] = useState("l_demo");
  const [learner, setLearner] = useState<Learner | null>(null);
  const [roleId, setRoleId] = useState("r_ds");
  const [file, setFile] = useState<File | null>(null);
  const [parsed, setParsed] = useState<ResumeParse | null>(null);
  const [accepted, setAccepted] = useState<Set<string>>(new Set());
  const [rejected, setRejected] = useState<Set<string>>(new Set());
  const [weekly, setWeekly] = useState(8);
  const [deadline, setDeadline] = useState(26);
  const [costCap, setCostCap] = useState(150);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [learnerList, roleList] = await Promise.all([
          apiFetch<Learner[]>(endpoints.learners),
          apiFetch<Role[]>(endpoints.roles),
        ]);
        if (cancelled) return;
        setLearners(learnerList);
        setRoles(roleList);
        const selected = learnerList.find((item) => item.id === learnerId) ?? learnerList[0];
        if (selected) {
          setLearnerId(selected.id);
          setLearner(selected);
          setWeekly(selected.weekly_hours_budget);
          setDeadline(selected.deadline_weeks ?? 26);
          setCostCap(selected.cost_budget ?? 150);
        }
      } catch (caught) {
        if (!cancelled) setError(caught instanceof Error ? caught.message : "Could not load data");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    void load();
    return () => {
      cancelled = true;
    };
  }, [learnerId]);

  const role = useMemo(() => roles.find((item) => item.id === roleId), [roleId, roles]);
  const acceptedList = parsed?.accepted.filter((item) => accepted.has(item.skill_id)) ?? [];

  async function handleUpload() {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("learner_id", learnerId);
      form.append("use_llm", "false");
      form.append("file", file);
      const result = await apiFetch<ResumeParse>(endpoints.resumeParse, {
        method: "POST",
        body: form,
      });
      setParsed(result);
      setAccepted(new Set(result.accepted.map((item) => item.skill_id)));
      setRejected(new Set());
      setStep(2);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Resume upload failed");
    } finally {
      setBusy(false);
    }
  }

  async function buildRoadmap() {
    setBusy(true);
    setError(null);
    try {
      const roadmap = await postJson<Roadmap>(endpoints.roadmaps, {
        learner_id: learnerId,
        role_id: roleId,
        weekly_hours: weekly,
        deadline_weeks: deadline,
        cost_cap: costCap,
      });
      window.localStorage.setItem("sga_roadmap_id", roadmap.roadmap_id);
      router.push(`/roadmap?roadmap=${roadmap.roadmap_id}`);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not build the roadmap");
    } finally {
      setBusy(false);
    }
  }

  function toggleSkill(skillId: string, keep: boolean) {
    setAccepted((current) => {
      const next = new Set(current);
      if (keep) next.add(skillId);
      else next.delete(skillId);
      return next;
    });
    setRejected((current) => {
      const next = new Set(current);
      if (keep) next.delete(skillId);
      else next.add(skillId);
      return next;
    });
  }

  return (
    <div>
      <PageHeader
        eyebrow="Onboarding"
        title="From resume to optimised plan"
        description="Three short steps. Skills need evidence, the target role supplies relevance, and your weekly budget turns machine hours into calendar weeks."
        actions={
          <Badge tone="neutral">
            <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
            grounded pipeline
          </Badge>
        }
      />

      <ol className="mb-6 grid gap-2 sm:grid-cols-3" aria-label="Onboarding progress">
        {STEP_LABELS.map((label, index) => {
          const number = index + 1;
          const active = step === number;
          const complete = step > number;
          return (
            <li key={label}>
              <button
                type="button"
                onClick={() => setStep(number)}
                aria-current={active ? "step" : undefined}
                className={cn(
                  "flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left text-sm transition",
                  active
                    ? "border-accent-400 bg-accent-50 text-accent-900"
                    : "border-ink/10 bg-white/70 text-ink/60 hover:border-accent-200",
                )}
              >
                <span
                  className={cn(
                    "flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold",
                    active ? "bg-accent-700 text-white" : complete ? "bg-emerald-100 text-emerald-800" : "bg-ink/8",
                  )}
                >
                  {complete ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : number}
                </span>
                {label}
              </button>
            </li>
          );
        })}
      </ol>

      {error ? <div className="mb-4"><Alert tone="danger" title="Something needs attention">{error}</Alert></div> : null}
      {loading ? <Spinner label="Loading learners and roles" /> : null}

      {!loading && step === 1 ? (
        <div className="grid gap-4 lg:grid-cols-[1.05fr_0.95fr]">
          <Card>
            <h2 className="text-lg font-semibold">1. Upload your resume</h2>
            <p className="mt-1 text-sm leading-6 text-ink/60">
              PDF, DOCX or TXT. The curated fallback extracts known skills with exact
              spans, so this works without an LLM key.
            </p>
            <div className="mt-5">
              <Field label="Learner profile" htmlFor="learner">
                <select
                  id="learner"
                  className="input"
                  value={learnerId}
                  onChange={(event) => setLearnerId(event.target.value)}
                >
                  {learners.map((item) => (
                    <option key={item.id} value={item.id}>
                      {item.name} · {item.weekly_hours_budget} h/week
                    </option>
                  ))}
                </select>
              </Field>
            </div>
            <label
              htmlFor="resume"
              className="mt-5 flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-ink/15 bg-paper/60 px-6 py-10 text-center transition hover:border-accent-400 hover:bg-accent-50/40"
            >
              <Upload className="h-6 w-6 text-accent-700" aria-hidden="true" />
              <span className="mt-3 text-sm font-semibold">
                {file ? file.name : "Choose a resume file"}
              </span>
              <span className="mt-1 text-xs text-ink/50">Max 5 MiB · PDF, DOCX or TXT</span>
              <input
                id="resume"
                type="file"
                accept=".pdf,.docx,.txt,.md,text/plain,application/pdf"
                className="sr-only"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </label>
            <div className="mt-4 flex flex-wrap gap-2">
              <Button onClick={handleUpload} disabled={!file || busy}>
                {busy ? "Extracting..." : "Extract skills"}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
              <Button variant="secondary" onClick={() => setStep(2)}>
                Skip for now
              </Button>
            </div>
          </Card>

          <Card className="bg-gradient-to-br from-white to-accent-50/60">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-accent-700" aria-hidden="true" />
              <h2 className="text-sm font-semibold uppercase tracking-[0.12em] text-ink/55">
                Current profile
              </h2>
            </div>
            {learner ? (
              <div className="mt-4">
                <p className="text-2xl font-semibold">{learner.name}</p>
                <p className="mt-1 text-sm text-ink/55">
                  {learner.weekly_hours_budget} hours/week ·{" "}
                  {learner.deadline_weeks ? `${learner.deadline_weeks} week deadline` : "no deadline"}
                </p>
                <div className="mt-5 space-y-3">
                  {Object.entries(learner.masteries)
                    .sort(([, a], [, b]) => b - a)
                    .slice(0, 5)
                    .map(([skill, mastery]) => (
                      <div key={skill}>
                        <div className="flex items-center justify-between text-xs">
                          <span className="font-medium capitalize">{skill.replaceAll("-", " ")}</span>
                          <span className="tabular-nums text-ink/50">{formatPercent(mastery)}</span>
                        </div>
                        <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-ink/8">
                          <div
                            className="h-full rounded-full bg-accent-600"
                            style={{ width: `${Math.min(1, mastery) * 100}%` }}
                          />
                        </div>
                      </div>
                    ))}
                </div>
                <p className="mt-5 text-xs leading-5 text-ink/45">
                  Self-reported mastery is capped at 80% unless an assessment verifies it.
                  That keeps self-reported confidence from erasing real work.
                </p>
              </div>
            ) : (
              <Spinner label="Loading profile" />
            )}
          </Card>
        </div>
      ) : null}

      {!loading && step === 2 ? (
        <div className="grid gap-4 lg:grid-cols-[1.05fr_0.95fr]">
          <Card>
            <h2 className="text-lg font-semibold">2. Choose the target role</h2>
            <p className="mt-1 text-sm leading-6 text-ink/60">
              Relevance weights turn role fit into the planner&apos;s weights. Higher
              weight means earlier completion matters more.
            </p>
            <div className="mt-5 space-y-3" role="radiogroup" aria-label="Target role">
              {roles.map((item) => {
                const selected = item.id === roleId;
                const top = Object.entries(item.skill_weights)
                  .sort(([, a], [, b]) => b - a)
                  .slice(0, 4);
                return (
                  <button
                    key={item.id}
                    type="button"
                    role="radio"
                    aria-checked={selected}
                    onClick={() => setRoleId(item.id)}
                    className={cn(
                      "w-full rounded-xl border p-4 text-left transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-600",
                      selected
                        ? "border-accent-500 bg-accent-50/70 shadow-sm"
                        : "border-ink/10 bg-white hover:border-accent-300",
                    )}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <span className="font-semibold">{item.title}</span>
                      {selected ? <Badge tone="accent">selected</Badge> : null}
                    </div>
                    <p className="mt-1 text-xs leading-5 text-ink/55">{item.description}</p>
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {top.map(([skill, weight]) => (
                        <span key={skill} className="pill bg-ink/5 text-ink/65">
                          {skill.replaceAll("-", " ")} · {weight.toFixed(2)}
                        </span>
                      ))}
                    </div>
                  </button>
                );
              })}
            </div>
          </Card>

          <Card>
            <h2 className="text-lg font-semibold">Evidence review</h2>
            <p className="mt-1 text-sm leading-6 text-ink/60">
              Every accepted skill cites the sentence it came from. Reject anything
              that misrepresents you.
            </p>
            {parsed ? (
              <div className="mt-4 space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <Badge tone="success">{acceptedList.length} accepted</Badge>
                  <Badge tone={parsed.review.length ? "warn" : "neutral"}>
                    {parsed.review.length} need review
                  </Badge>
                  <Badge tone={parsed.dropped.length ? "danger" : "neutral"}>
                    {parsed.dropped.length} dropped
                  </Badge>
                </div>
                <ul className="max-h-[420px] space-y-2 overflow-y-auto pr-1">
                  {parsed.accepted.map((item) => {
                    const keep = accepted.has(item.skill_id);
                    return (
                      <li
                        key={item.skill_id}
                        className={cn(
                          "rounded-xl border p-3 transition",
                          keep ? "border-accent-200 bg-accent-50/40" : "border-ink/10 bg-white opacity-70",
                        )}
                      >
                        <div className="flex items-start justify-between gap-3">
                          <div>
                            <p className="text-sm font-semibold">
                              {item.skill_id.replaceAll("-", " ")}
                              <span className="ml-2 font-normal text-ink/45">
                                {formatPercent(item.confidence)} conf.
                              </span>
                            </p>
                            <blockquote className="mt-1 border-l-2 border-accent-400 pl-2 text-xs italic leading-5 text-ink/60">
                              “{item.evidence.quote}”
                            </blockquote>
                          </div>
                          <div className="flex shrink-0 gap-1">
                            <button
                              type="button"
                              aria-label={`Accept ${item.skill_id}`}
                              aria-pressed={keep}
                              onClick={() => toggleSkill(item.skill_id, true)}
                              className={cn(
                                "rounded-lg border p-1.5",
                                keep ? "border-emerald-300 bg-emerald-100 text-emerald-800" : "border-ink/10 text-ink/40",
                              )}
                            >
                              <Check className="h-3.5 w-3.5" aria-hidden="true" />
                            </button>
                            <button
                              type="button"
                              aria-label={`Reject ${item.skill_id}`}
                              aria-pressed={!keep}
                              onClick={() => toggleSkill(item.skill_id, false)}
                              className={cn(
                                "rounded-lg border p-1.5",
                                !keep ? "border-red-300 bg-red-100 text-red-800" : "border-ink/10 text-ink/40",
                              )}
                            >
                              <X className="h-3.5 w-3.5" aria-hidden="true" />
                            </button>
                          </div>
                        </div>
                      </li>
                    );
                  })}
                </ul>
                {parsed.review.length ? (
                  <Alert tone="warn" title="Queued for human review">
                    {parsed.review.map((item) => item.reason).join(", ")}
                  </Alert>
                ) : null}
                {parsed.dropped.length ? (
                  <p className="text-xs leading-5 text-ink/45">
                    Dropped by the span or confidence gate:{" "}
                    {parsed.dropped.map((item) => item.raw_term).join(", ")}.
                  </p>
                ) : null}
                <p className="text-xs text-ink/40">
                  Rejecting here filters this session; stored evidence remains auditable.
                </p>
              </div>
            ) : (
              <div className="mt-6 rounded-xl bg-paper p-4 text-sm text-ink/60">
                No resume parsed yet. You can continue with the profile&apos;s
                verified masteries and add evidence later.
              </div>
            )}
            <div className="mt-5 flex justify-between">
              <Button variant="ghost" onClick={() => setStep(1)}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
              </Button>
              <Button onClick={() => setStep(3)} disabled={!role}>
                Constraints <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </Card>
        </div>
      ) : null}

      {!loading && step === 3 ? (
        <div className="grid gap-4 lg:grid-cols-[0.95fr_1.05fr]">
          <Card>
            <h2 className="text-lg font-semibold">3. Set your constraints</h2>
            <p className="mt-1 text-sm leading-6 text-ink/60">
              These are first-class inputs. With a constant weekly budget, calendar
              time is an exact linear scaling of machine time.
            </p>
            <div className="mt-6 space-y-6">
              <Field label={`Weekly study budget · ${weekly} h`} htmlFor="weekly">
                <Slider id="weekly" value={weekly} min={2} max={30} step={1} onChange={setWeekly} suffix="h" />
              </Field>
              <Field label={`Deadline · ${deadline} weeks`} htmlFor="deadline">
                <Slider id="deadline" value={deadline} min={4} max={52} step={1} onChange={setDeadline} suffix="w" />
              </Field>
              <Field label={`Cost cap · ${costCap}`} htmlFor="cost" hint="Caps select a prerequisite-closed subset; zero-cost skills are always eligible.">
                <Slider id="cost" value={costCap} min={0} max={400} step={10} onChange={setCostCap} />
              </Field>
            </div>
          </Card>

          <Card className="flex flex-col bg-gradient-to-br from-white to-accent-50/50">
            <p className="text-xs font-semibold uppercase tracking-[0.16em] text-accent-700">
              Ready to optimise
            </p>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight">
              {role?.title ?? "Choose a role"}
            </h2>
            <p className="mt-2 text-sm leading-6 text-ink/60">
              {acceptedList.length
                ? `${acceptedList.length} grounded skills from your resume will shape the plan.`
                : "The plan will start from your verified masteries."}
            </p>
            <dl className="mt-6 grid grid-cols-2 gap-4 text-sm">
              <div>
                <dt className="text-xs uppercase tracking-wider text-ink/45">Budget</dt>
                <dd className="mt-1 text-xl font-semibold">{weekly} h / week</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-ink/45">Deadline</dt>
                <dd className="mt-1 text-xl font-semibold">{deadline} weeks</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-ink/45">Cost cap</dt>
                <dd className="mt-1 text-xl font-semibold">{costCap}</dd>
              </div>
              <div>
                <dt className="text-xs uppercase tracking-wider text-ink/45">Role skills</dt>
                <dd className="mt-1 text-xl font-semibold">
                  {Object.keys(role?.skill_weights ?? {}).length}
                </dd>
              </div>
            </dl>
            <div className="mt-auto flex flex-wrap justify-between gap-2 pt-8">
              <Button variant="ghost" onClick={() => setStep(2)}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" /> Back
              </Button>
              <Button onClick={buildRoadmap} disabled={!role || busy}>
                {busy ? "Optimising..." : "Build my roadmap"}
                <Sparkles className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
