import type { Roadmap, RoadmapTaskOut } from "./types";

export function criticalPath(tasks: RoadmapTaskOut[]): Set<string> {
  const byId = new Map(tasks.map((task) => [task.skill_id, task]));
  const best = new Map<string, number>();
  const parent = new Map<string, string | null>();

  const visit = (task: RoadmapTaskOut): number => {
    const cached = best.get(task.skill_id);
    if (cached !== undefined) return cached;
    let longest = 0;
    let chosen: string | null = null;
    for (const prereq of task.prerequisites) {
      const candidate = byId.get(prereq);
      if (!candidate) continue;
      const value = visit(candidate);
      if (value > longest) {
        longest = value;
        chosen = prereq;
      }
    }
    best.set(task.skill_id, longest + task.hours);
    parent.set(task.skill_id, chosen);
    return longest + task.hours;
  };

  for (const task of tasks) visit(task);
  let end: string | null = null;
  let endValue = -1;
  for (const [skillId, value] of best.entries()) {
    if (value > endValue) {
      endValue = value;
      end = skillId;
    }
  }
  const path = new Set<string>();
  while (end) {
    path.add(end);
    end = parent.get(end) ?? null;
  }
  return path;
}

export function roadmapToCsv(roadmap: Roadmap): string {
  const header = [
    "order",
    "skill_id",
    "skill",
    "hours",
    "weight",
    "cost",
    "week_start",
    "week_end",
    "prerequisites",
  ];
  const rows = roadmap.tasks.map((task, index) => [
    index + 1,
    task.skill_id,
    task.name,
    task.hours,
    task.weight,
    task.cost,
    task.week_start,
    task.week_end,
    task.prerequisites.join("|"),
  ]);
  return [header, ...rows]
    .map((row) => row.map((value) => `"${String(value).replaceAll('"', '""')}"`).join(","))
    .join("\n");
}

export function downloadFile(name: string, content: string, type: string): void {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  URL.revokeObjectURL(url);
}
