"use client";

import { AlertTriangle, Check, GitBranch, RefreshCw, ShieldCheck, X } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { Alert, Badge, Button, Card, PageHeader, Spinner } from "@/components/ui";
import { apiFetch, endpoints, postJson } from "@/lib/api";
import type { Graph, Role } from "@/lib/types";
import { cn, formatPercent } from "@/lib/utils";

type DecisionResponse = { approved: string[]; rejected: string[]; pending: string[] };

export default function GraphReviewPage() {
  const [roles, setRoles] = useState<Role[]>([]);
  const [roleId, setRoleId] = useState("r_ds");
  const [graph, setGraph] = useState<Graph | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function loadGraph(targetRole: string) {
    setLoading(true);
    setError(null);
    try {
      setGraph(await apiFetch<Graph>(endpoints.graph(targetRole)));
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Could not load the graph");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    apiFetch<Role[]>(endpoints.roles)
      .then((list) => setRoles(list))
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    void loadGraph(roleId);
  }, [roleId]);

  const levels = useMemo(() => {
    if (!graph) return new Map<string, number>();
    const level = new Map<string, number>(graph.nodes.map((node) => [node.id, 0]));
    for (let iteration = 0; iteration < graph.nodes.length; iteration += 1) {
      let changed = false;
      for (const edge of graph.edges) {
        if (edge.status !== "approved") continue;
        const candidate = (level.get(edge.prereq) ?? 0) + 1;
        if (candidate > (level.get(edge.successor) ?? 0)) {
          level.set(edge.successor, candidate);
          changed = true;
        }
      }
      if (!changed) break;
    }
    return level;
  }, [graph]);

  const pendingEdges = useMemo(
    () => (graph ? graph.edges.filter((edge) => edge.status === "pending") : []),
    [graph],
  );
  const cycleWarnings = useMemo(
    () => (graph ? graph.review_items.filter((item) => item.reason.toLowerCase().includes("cycle")) : []),
    [graph],
  );

  async function decide(prereq: string, successor: string, action: "approve" | "reject") {
    if (!graph) return;
    setBusy(true);
    setError(null);
    try {
      const result = await postJson<DecisionResponse>(endpoints.reviewEdges, {
        decisions: [{ prereq, successor, action }],
        reviewer: "demo-admin",
      });
      setNotice(`${action === "approve" ? "Approved" : "Rejected"} ${prereq} → ${successor} (${result.pending.length} still pending).`);
      await loadGraph(graph.role_id);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Review action failed");
    } finally {
      setBusy(false);
    }
  }

  async function approveConfident() {
    if (!graph) return;
    const confident = pendingEdges.filter((edge) => edge.confidence >= 0.7);
    if (!confident.length) return;
    setBusy(true);
    setError(null);
    try {
      await postJson<DecisionResponse>(endpoints.reviewEdges, {
        decisions: confident.map((edge) => ({
          prereq: edge.prereq,
          successor: edge.successor,
          action: "approve",
        })),
        reviewer: "demo-admin",
      });
      setNotice(`Bulk-approved ${confident.length} edges at confidence ≥ 0.70.`);
      await loadGraph(graph.role_id);
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Bulk review failed");
    } finally {
      setBusy(false);
    }
  }

  const grouped = useMemo(() => {
    if (!graph) return [];
    const byLevel = new Map<number, Graph["nodes"]>();
    for (const node of graph.nodes) {
      const key = levels.get(node.id) ?? 0;
      const bucket = byLevel.get(key) ?? [];
      bucket.push(node);
      byLevel.set(key, bucket);
    }
    return [...byLevel.entries()].sort(([a], [b]) => a - b);
  }, [graph, levels]);

  return (
    <div>
      <PageHeader
        eyebrow="Admin · grounded graph"
        title="Approve edges, not hallucinations."
        description="The model proposes prerequisite edges. Cycles are rejected with their path logged, transitive edges are pruned, and low-confidence proposals wait for a human."
        actions={
          <>
            <select
              aria-label="Role graph"
              className="input w-auto"
              value={roleId}
              onChange={(event) => setRoleId(event.target.value)}
            >
              {roles.map((role) => (
                <option key={role.id} value={role.id}>
                  {role.title}
                </option>
              ))}
            </select>
            <Button variant="secondary" onClick={() => loadGraph(roleId)} disabled={busy}>
              <RefreshCw className="h-4 w-4" aria-hidden="true" /> Refresh
            </Button>
          </>
        }
      />

      {error ? <div className="mb-4"><Alert tone="danger" title="Graph error">{error}</Alert></div> : null}
      {notice ? <div className="mb-4"><Alert tone="success" title="Review updated">{notice}</Alert></div> : null}
      {cycleWarnings.length ? (
        <div className="mb-4">
          <Alert tone="danger" title="Cycle warnings">
            {cycleWarnings.map((item) => `${String(item.payload?.prereq ?? "?")} → ${String(item.payload?.successor ?? "?")}: ${item.reason}`).join(" · ")}
          </Alert>
        </div>
      ) : null}

      {loading || !graph ? <Spinner label="Loading the approved graph" /> : null}

      {graph && !loading ? (
        <div className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-4">
            <Card><p className="text-xs uppercase tracking-wider text-ink/45">Skills</p><p className="mt-1 text-2xl font-semibold">{graph.nodes.length}</p></Card>
            <Card><p className="text-xs uppercase tracking-wider text-ink/45">Approved edges</p><p className="mt-1 text-2xl font-semibold">{graph.edges.filter((edge) => edge.status === "approved").length}</p></Card>
            <Card><p className="text-xs uppercase tracking-wider text-ink/45">Pending edges</p><p className="mt-1 text-2xl font-semibold text-warm">{pendingEdges.length}</p></Card>
            <Card><p className="text-xs uppercase tracking-wider text-ink/45">Review items</p><p className="mt-1 text-2xl font-semibold">{graph.review_items.length}</p></Card>
          </div>

          <Card>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-lg font-semibold">Prerequisite layers</h2>
                <p className="mt-1 text-sm text-ink/55">
                  Approved edges only. Left-to-right is a topological layering.
                </p>
              </div>
              <Badge tone="accent">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" /> human in the loop
              </Badge>
            </div>
            <div className="mt-5 overflow-x-auto pb-2">
              <div className="flex min-w-max items-start gap-4">
                {grouped.map(([level, nodes]) => (
                  <div key={level} className="w-44 shrink-0">
                    <p className="mb-2 text-[10px] font-semibold uppercase tracking-[0.14em] text-ink/35">
                      layer {level}
                    </p>
                    <ul className="space-y-2">
                      {nodes.map((node) => (
                        <li key={node.id} className="rounded-xl border border-ink/10 bg-white px-3 py-2">
                          <p className="text-sm font-semibold">{node.name}</p>
                          <p className="mt-0.5 text-[10px] text-ink/45">
                            {node.base_hours} h · difficulty {node.difficulty}
                          </p>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          </Card>

          <div className="grid gap-4 lg:grid-cols-[1.05fr_0.95fr]">
            <Card>
              <div className="flex items-center justify-between">
                <h2 className="text-lg font-semibold">Review queue</h2>
                <Button size="sm" onClick={approveConfident} disabled={busy || !pendingEdges.some((edge) => edge.confidence >= 0.7)}>
                  <Check className="h-3.5 w-3.5" aria-hidden="true" /> Approve ≥ 0.70
                </Button>
              </div>
              {pendingEdges.length ? (
                <ul className="mt-4 space-y-3">
                  {pendingEdges.map((edge) => (
                    <li key={edge.id} className="rounded-xl border border-ink/10 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-semibold">
                          {edge.prereq.replaceAll("-", " ")} → {edge.successor.replaceAll("-", " ")}
                        </p>
                        <Badge tone={edge.confidence >= 0.7 ? "success" : "warn"}>
                          {formatPercent(edge.confidence)} conf.
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs leading-5 text-ink/55">{edge.rationale || "No rationale recorded."}</p>
                      <div className="mt-2 flex gap-2">
                        <Button size="sm" onClick={() => decide(edge.prereq, edge.successor, "approve")} disabled={busy}>
                          <Check className="h-3.5 w-3.5" aria-hidden="true" /> Approve
                        </Button>
                        <Button size="sm" variant="danger" onClick={() => decide(edge.prereq, edge.successor, "reject")} disabled={busy}>
                          <X className="h-3.5 w-3.5" aria-hidden="true" /> Reject
                        </Button>
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-6 rounded-xl bg-paper p-4 text-sm text-ink/55">
                  No pending edges for this role. Low-confidence and cycle-causing
                  proposals will appear here.
                </p>
              )}

              {graph.review_items.filter((item) => item.kind === "edge").length ? (
                <div className="mt-5 border-t border-ink/8 pt-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-ink/45">
                    Validation flags
                  </h3>
                  <ul className="mt-2 space-y-2">
                    {graph.review_items
                      .filter((item) => item.kind === "edge")
                      .map((item, index) => (
                        <li key={index} className="flex items-start gap-2 text-xs text-ink/60">
                          <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" aria-hidden="true" />
                          <span>
                            <strong className="font-semibold">{String(item.payload?.prereq ?? "?")} → {String(item.payload?.successor ?? "?")}</strong>{" "}
                            · {item.reason}
                          </span>
                        </li>
                      ))}
                  </ul>
                </div>
              ) : null}
            </Card>

            <Card>
              <h2 className="text-lg font-semibold">All edges</h2>
              <ul className="mt-4 max-h-[520px] space-y-2 overflow-y-auto pr-1">
                {graph.edges.map((edge) => (
                  <li key={edge.id} className="flex items-center justify-between gap-3 rounded-lg border border-ink/8 px-3 py-2">
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium">
                        {edge.prereq.replaceAll("-", " ")} → {edge.successor.replaceAll("-", " ")}
                      </p>
                      <p className="text-[10px] text-ink/40">
                        {edge.source} · {edge.rationale || "no rationale"}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-1.5">
                      <span className="font-mono text-[10px] text-ink/45">{edge.confidence.toFixed(2)}</span>
                      <Badge
                        tone={edge.status === "approved" ? "success" : edge.status === "rejected" ? "danger" : "warn"}
                      >
                        {edge.status}
                      </Badge>
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          </div>

          <p className="flex items-center gap-2 text-xs text-ink/40">
            <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
            Rejected edges remain auditable; they are never silently deleted.
          </p>
        </div>
      ) : null}
    </div>
  );
}
