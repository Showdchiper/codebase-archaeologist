import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../api/client";
export function RepositoryList() {
  const [url, setUrl] = useState(""),
    navigate = useNavigate();
  const repos = useQuery({
    queryKey: ["repos"],
    queryFn: api.repos,
    refetchInterval: 5000,
  });
  const submit = useMutation({
    mutationFn: api.create,
    onSuccess: (r) => navigate("/repos/" + r.id),
  });
  return (
    <main>
      <section className="hero">
        <div className="eyebrow">Static architecture explorer</div>
        <h1>Understand unfamiliar code, faster.</h1>
        <p>
          Map a public GitHub repository, trace dependencies, and identify
          refactoring risks without executing its code.
        </p>
        <form
          className="repo-form"
          onSubmit={(e) => {
            e.preventDefault();
            submit.mutate(url);
          }}
        >
          <label htmlFor="url">GitHub repository URL</label>
          <div className="toolbar">
            <input
              id="url"
              type="url"
              required
              placeholder="https://github.com/owner/repo"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
            />
            <button className="primary" disabled={submit.isPending}>
              {submit.isPending ? "Submitting…" : "Analyze repository"}
            </button>
          </div>
          {submit.error && <p role="alert">{submit.error.message}</p>}
        </form>
      </section>
      <section className="panel">
        <h2>Recent analyses</h2>
        {repos.isPending ? (
          <p>Loading repositories…</p>
        ) : repos.error ? (
          <p role="alert">
            {repos.error.message}{" "}
            <button onClick={() => repos.refetch()}>Retry</button>
          </p>
        ) : !repos.data.length ? (
          <p>No repositories yet. Submit a URL to begin.</p>
        ) : (
          <div className="repo-list">
            {repos.data.map((r) => (
              <Link key={r.id} to={"/repos/" + r.id} className="repo-row">
                <div>
                  <strong>
                    {r.github_url
                      .replace("https://github.com/", "")
                      .replace(/\.git$/, "")}
                  </strong>
                  <small>{new Date(r.created_at).toLocaleString()}</small>
                </div>
                <span>
                  {r.status} · {r.progress}%
                </span>
                <span>→</span>
              </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}
