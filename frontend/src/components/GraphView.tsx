import { useEffect, useRef, useState } from "react";
import cytoscape from "cytoscape";
import type { Graph, Node } from "../types";
export function GraphView({
  graph,
  affected,
  onSelect,
}: {
  graph: Graph;
  affected: Map<string, number>;
  onSelect: (n: Node) => void;
}) {
  const container = useRef<HTMLDivElement>(null),
    core = useRef<cytoscape.Core | null>(null);
  const [search, setSearch] = useState("");
  const callback = useRef(onSelect);
  callback.current = onSelect;
  useEffect(() => {
    if (!container.current || !graph.nodes.length) return;
    const cy = cytoscape({
      container: container.current,
      elements: [
        ...graph.nodes.map((n) => ({
          data: { ...n, label: n.name, size: Math.min(64, 23 + n.fan_in * 3) },
        })),
        ...graph.edges.map((e, i) => ({ data: { ...e, id: "edge-" + i } })),
      ],
      style: [
        {
          selector: "node",
          style: {
            label: "data(label)",
            width: "data(size)",
            height: "data(size)",
            "font-size": 10,
            color: "#e5edf3",
            "text-outline-color": "#101923",
            "text-outline-width": 2,
            "background-color": "#2dd4bf",
          },
        },
        {
          selector: 'node[kind="Function"]',
          style: { "background-color": "#60a5fa", shape: "round-rectangle" },
        },
        {
          selector: 'node[kind="Class"]',
          style: { "background-color": "#c084fc", shape: "diamond" },
        },
        {
          selector: "edge",
          style: {
            width: 1,
            "line-color": "#657786",
            "target-arrow-color": "#657786",
            "target-arrow-shape": "triangle",
            "curve-style": "bezier",
          },
        },
        { selector: ".faded", style: { opacity: 0.12 } },
        {
          selector: "node.affected",
          style: { "border-width": 4, "border-color": "#fbbf24" },
        },
        {
          selector: "edge.impact-path",
          style: {
            width: 3,
            "line-color": "#fbbf24",
            "target-arrow-color": "#fbbf24",
          },
        },
        {
          selector: ":selected",
          style: { "border-width": 4, "border-color": "#fff" },
        },
      ],
      layout: {
        name: graph.nodes.length > 400 ? "grid" : "cose",
        animate: false,
      },
      minZoom: 0.05,
      maxZoom: 4,
    });
    cy.on("tap", "node", (e) => {
      const n = graph.nodes.find((x) => x.id === e.target.id());
      if (n) callback.current(n);
    });
    core.current = cy;
    return () => {
      cy.destroy();
      core.current = null;
    };
  }, [graph]);
  useEffect(() => {
    const cy = core.current;
    if (!cy) return;
    const q = search.toLowerCase(),
      ids = affected;
    cy.nodes().forEach((n) => {
      n.toggleClass(
        "faded",
        !!q &&
          !String(n.data("name")).toLowerCase().includes(q) &&
          !String(n.data("path")).toLowerCase().includes(q),
      );
      n.toggleClass("affected", ids.has(n.id()));
    });
    cy.edges().forEach((e) => {
      const sourceDepth = affected.get(e.source().id());
      const targetDepth = affected.get(e.target().id());
      e.toggleClass(
        "impact-path",
        sourceDepth !== undefined &&
          targetDepth !== undefined &&
          sourceDepth === targetDepth + 1,
      );
      e.toggleClass(
        "faded",
        e.source().hasClass("faded") || e.target().hasClass("faded"),
      );
    });
  }, [search, affected, graph]);
  return (
    <section className="panel">
      <div className="toolbar">
        <h2>Dependency graph</h2>
        <input
          aria-label="Filter graph"
          placeholder="Filter nodes…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <button onClick={() => core.current?.fit(undefined, 30)}>
          Fit view
        </button>
      </div>
      <div className="legend">
        <span style={{ color: "#2dd4bf" }}>● Module</span>
        <span style={{ color: "#60a5fa" }}>■ Function</span>
        <span style={{ color: "#c084fc" }}>◆ Class</span>
        <span style={{ color: "#fbbf24" }}>◇ Affected</span>
      </div>
      {!graph.nodes.length ? (
        <p>No supported source files found.</p>
      ) : (
        <>
          <div
            className="graph"
            ref={container}
            aria-label="Interactive dependency graph"
          />
          <label className="field">
            Keyboard-accessible node selection
            <select
              value=""
              onChange={(e) => {
                const n = graph.nodes.find((n) => n.id === e.target.value);
                if (n) onSelect(n);
              }}
            >
              <option value="">Choose node</option>
              {graph.nodes
                .filter((n) =>
                  n.id.toLowerCase().includes(search.toLowerCase()),
                )
                .map((n) => (
                  <option key={n.id} value={n.id}>
                    {n.id}
                  </option>
                ))}
            </select>
          </label>
        </>
      )}
    </section>
  );
}
