"use client";

import { Download, FlaskConical, Play, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { Alert, Badge, Button, Card, Field, PageHeader, Spinner } from "@/components/ui";
import { apiFetch, endpoints, postJson } from "@/lib/api";
import type { BenchmarkRun } from "@/lib/types";
import { cn } from "@/lib/utils";

const experiments = [
  { id: "E1", title: "Optimality gap", body: "Heuristic quality against exact DP across n = 8–16, with gap distributions." },
  { id: "E2", title: "Scalability", body: "Wall time, memory and relaxed-bound gap up to n = 5000." },
  { id: "E3", title: "Baselines + DQN", body: "Random topological orders and a learned policy versus model-based search." },
  { id: "E4", title: "Ablations", body: "The objective invariance witness and the grounding-validation ablation." },
  { id: "E5", title: "Replanning", body: "Regret, Kendall τ stability and decision latency under disruption." },
  { id: "E6", title: "User study", body: "Pre-registered protocol and consent template only. No fabricated results." },
];

export default function BenchmarkPage() {
  const [experiment, setExperiment] = useState("E1");
  const [configName, setConfigName] = useState("demo");
  const [seed, setSeed] = useState(7);
  const [runs, setRuns] = useState<BenchmarkRun[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const payload = await apiFetch<{ runs: BenchmarkRun[] }>(endpoints.benchmarkRuns);
      setRuns(payload.runs);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load runs");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    if (!runs.some((run) => run.status === "queued" || run.status === "running")) return;
    const timer = window.setInterval(() => {
      void refresh();
    }, 2000);
    return () => window.clearInterval(timer);
  }, [runs, refresh]);

  async function launch() {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const run = await postJson<BenchmarkRun>(endpoints.benchmarkRuns, {
        experiment,
        config: { config: configName },
        seed,
      });
      setNotice(`Queued ${run.experiment} (${run.id}). Results will appear in the run table.`);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not launch the experiment");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <PageHeader
        eyebrow="Admin · evaluation"
        title="Every number has a run record."
        description="Launch an experiment, watch its status, then download the CSV. The harness writes results.csv, a 300 DPI figure and run.json with the config, seed and versions."
        actions={
          <Button variant="secondary" onClick={refresh} disabled={busy}>
            <RefreshCw className="h-4 w-4" aria-hidden="true" /> Refresh
          </Button>
        }
      />

      {error ? <div className="mb-4"><Alert tone="danger" title="Experiment error">{error}</Alert></div> : null}
      {notice ? <div className="mb-4"><Alert tone="info" title="Run queued">{notice}</Alert></div> : null}

      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <div className="flex items-center gap-2">
            <FlaskConical className="h-4 w-4 text-accent-700" aria-hidden="true" />
            <h2 className="text-lg font-semibold">Launch</h2>
          </div>
          <div className="mt-4 grid gap-2 sm:grid-cols-2" role="radiogroup" aria-label="Experiment">
            {experiments.map((item) => {
              const selected = item.id === experiment;
              return (
                <button
                  key={item.id}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  onClick={() => setExperiment(item.id)}
                  className={cn(
                    "rounded-xl border p-3 text-left transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent-600",
                    selected
                      ? "border-accent-500 bg-accent-50/70"
                      : "border-ink/10 bg-white hover:border-accent-300",
                  )}
                >
                  <span className="text-xs font-semibold text-accent-700">{item.id}</span>
                  <p className="mt-0.5 text-sm font-semibold">{item.title}</p>
                  <p className="mt-1 text-[11px] leading-5 text-ink/50">{item.body}</p>
                </button>
              );
            })}
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <Field label="Config" htmlFor="config">
              <select id="config" className="input" value={configName} onChange={(event) => setConfigName(event.target.value)}>
                <option value="demo">demo · fast</option>
                <option value="full">full · paper scale</option>
              </select>
            </Field>
            <Field label="Seed" htmlFor="seed">
              <input
                id="seed"
                type="number"
                className="input"
                value={seed}
                min={0}
                onChange={(event) => setSeed(Number(event.target.value))}
              />
            </Field>
          </div>

          <Button className="mt-4 w-full" onClick={launch} disabled={busy}>
            <Play className="h-4 w-4" aria-hidden="true" /> {busy ? "Queuing..." : `Run ${experiment}`}
          </Button>
          <p className="mt-3 text-[11px] leading-5 text-ink/45">
            Demo configs are sized for a laptop. Full configs ship with the artifact
            and are marked unrun until executed. E6 is a protocol, not a data run.
          </p>
        </Card>

        <Card>
          <h2 className="text-lg font-semibold">Runs</h2>
          {loading ? <div className="mt-4"><Spinner label="Loading runs" /></div> : null}
          {!loading && !runs.length ? (
            <p className="mt-6 rounded-xl bg-paper p-4 text-sm text-ink/55">
              No runs yet. Launch E1 with the demo config to produce the first
              results.csv.
            </p>
          ) : null}
          <ul className="mt-4 space-y-2">
            {runs.map((run) => (
              <li key={run.id} className="rounded-xl border border-ink/10 p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-semibold">
                      {run.experiment} <span className="font-mono text-[10px] font-normal text-ink/40">{run.id}</span>
                    </p>
                    <p className="mt-0.5 text-[11px] text-ink/45">
                      {run.status}
                      {run.finished_at ? ` · finished ${new Date(run.finished_at).toLocaleString()}` : ""}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      tone={
                        run.status === "succeeded"
                          ? "success"
                          : run.status === "failed"
                            ? "danger"
                            : run.status === "running"
                              ? "accent"
                              : "neutral"
                      }
                    >
                      {run.status}
                    </Badge>
                    {run.status === "succeeded" ? (
                      <a className="btn-secondary !min-h-8 !px-3 !py-1.5 !text-xs" href={endpoints.benchmarkCsv(run.id)}>
                        <Download className="h-3.5 w-3.5" aria-hidden="true" /> CSV
                      </a>
                    ) : null}
                  </div>
                </div>
                {run.message ? (
                  <p className="mt-2 max-h-20 overflow-y-auto whitespace-pre-wrap break-words rounded-lg bg-paper px-2 py-1.5 font-mono text-[10px] leading-4 text-ink/50">
                    {run.message}
                  </p>
                ) : null}
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card className="mt-4 bg-paper/60">
        <h2 className="text-sm font-semibold uppercase tracking-[0.12em] text-ink/50">Reproducibility contract</h2>
        <p className="mt-2 text-sm leading-6 text-ink/60">
          Each run writes <code className="rounded bg-ink/5 px-1 py-0.5 font-mono text-xs">results.csv</code>, a
          300 DPI PDF figure and <code className="rounded bg-ink/5 px-1 py-0.5 font-mono text-xs">run.json</code>{" "}
          containing the config, seed, package versions and timestamps. No number
          is quoted in the paper without it.
        </p>
      </Card>
    </div>
  );
}
