import type { Repo, Graph, Summary, Impact, Smell } from "../types";
export async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch("/api" + path, init);
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Request failed (${res.status})`,
    );
  }
  return res.json() as Promise<T>;
}
export const api = {
  repos: () => request<Repo[]>("/repos"),
  create: (github_url: string) =>
    request<Repo>("/repos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ github_url }),
    }),
  repo: (id: string) => request<Repo>(`/repos/${id}/status`),
  graph: (id: string) => request<Graph>(`/repos/${id}/graph`),
  summary: (id: string) => request<Summary>(`/repos/${id}/summary`),
  module: (id: string, module: string) =>
    request<Summary>(
      `/repos/${id}/modules/${encodeURIComponent(module)}/summary`,
    ),
  impact: (id: string, target: string, depth: number) =>
    request<Impact>(
      `/repos/${id}/impact?` +
        new URLSearchParams({ target, max_depth: String(depth) }),
    ),
  smells: (id: string) => request<Smell[]>(`/repos/${id}/smells`),
};
