import createClient from "openapi-fetch";

import type { paths } from "./schema";

export const api = createClient<paths>({ baseUrl: "" });

export class ApiError extends Error {
  status: number;
  problem: Record<string, unknown>;

  constructor(status: number, problem: Record<string, unknown>) {
    super(
      typeof problem.detail === "string"
        ? problem.detail
        : `Request failed with status ${status}`,
    );
    this.name = "ApiError";
    this.status = status;
    this.problem = problem;
  }
}

export async function apiFetch<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const response = await fetch(path, {
    ...init,
    headers,
    cache: "no-store",
  });
  if (!response.ok) {
    let problem: Record<string, unknown> = {};
    try {
      problem = (await response.json()) as Record<string, unknown>;
    } catch {
      problem = { detail: await response.text().catch(() => "") };
    }
    throw new ApiError(response.status, problem);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export function postJson<T>(path: string, body: unknown): Promise<T> {
  return apiFetch<T>(path, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export const endpoints = {
  health: "/api/v1/health",
  roles: "/api/v1/roles",
  learners: "/api/v1/learners",
  learner: (id: string) => `/api/v1/learners/${id}`,
  evidence: (id: string) => `/api/v1/evidence/${id}`,
  resumeParse: "/api/v1/resumes/parse",
  gap: "/api/v1/gap-analysis",
  roadmaps: "/api/v1/roadmaps",
  roadmap: (id: string) => `/api/v1/roadmaps/${id}`,
  events: (id: string) => `/api/v1/roadmaps/${id}/events`,
  graph: (roleId: string) => `/api/v1/graph/${roleId}`,
  reviewEdges: "/api/v1/graph/edges/review",
  reviewItems: "/api/v1/review-items",
  benchmarkRuns: "/api/v1/benchmark/runs",
  benchmarkRun: (id: string) => `/api/v1/benchmark/runs/${id}`,
  benchmarkCsv: (id: string) => `/api/v1/benchmark/runs/${id}/results.csv`,
};
