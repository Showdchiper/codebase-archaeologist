export interface Repo {
  id: string;
  github_url: string;
  status: "queued" | "running" | "completed" | "failed";
  stage: string;
  progress: number;
  error: string | null;
  file_count: number;
  commit_sha?: string | null;
  created_at: string;
  updated_at: string;
}
export interface Node {
  id: string;
  name: string;
  path: string;
  kind: "Module" | "Function" | "Class";
  lines: number;
  nesting: number;
  start_line: number;
  fan_in: number;
  fan_out: number;
}
export interface Edge {
  source: string;
  target: string;
  kind: "IMPORTS" | "CALLS" | "DEFINES";
}
export interface Graph {
  nodes: Node[];
  edges: Edge[];
}
export interface Summary {
  text: string;
  provider: string;
  model: string;
  evidence_hash: string;
}
export interface Hit {
  id: string;
  name: string;
  path: string;
  kind: string;
  depth: number;
  fan_in: number;
}
export interface Impact {
  target: string;
  hits: Hit[];
  modules: Hit[];
}
export interface Smell {
  kind: string;
  target: string;
  path: string;
  value: number;
  threshold: number;
  detail: Record<string, unknown>;
}
