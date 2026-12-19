# UI/UX design

## Information architecture and sketches
```
┌ Codebase Archaeologist ──────────────────────┐
│ Explore a repository                         │
│ [ https://github.com/owner/repo     ] [Analyze]│
│ Recent analyses                              │
│ repo / stage / progress             [Open]   │
└──────────────────────────────────────────────┘
```
```
┌ ← Repositories  / owner/repo ───── Completed ┐
│ Overview | Graph | Impact | Smells           │
│ [files] [nodes] [edges] [findings]            │
│ Architecture summary     provider provenance │
│ Module [select]          [View summary]      │
│ ┌ Graph ──────────────────┐ ┌ Selection ───┐ │
│ │  ○─────□───◇             │ │ name / path   │ │
│ │ Filter by name / fit     │ │ type / links  │ │
│ └──────────────────────────┘ └───────────────┘ │
└──────────────────────────────────────────────┘
```
```
Impact: [function/module ID or name] [Depth 5] [Run]
Depth | Affected node | Module path | Fan-in
Smells: [kind filter]  Kind / path / evidence / threshold
```

Flow: submit → detail/poll → completed overview → graph node selection → module summary or impact search → affected list highlighted on graph → inspect smell. Failed job shows sanitized reason and back link for retry as new snapshot.

## Visual system
Dark navy #101923 canvas, panel #182532, border #344454; text #e5edf3, muted #9eafbd, accent #6ee7c5. Module teal #2dd4bf, function blue #60a5fa, class violet #c084fc; dependency arrows gray; impact amber #fbbf24. System sans, monospace IDs/paths; 14–16px base, 24–32px titles; spacing 8px scale. Status not color alone.
Graph: directed Cytoscape layout, arrowheads, node labels, shape by type, size proportional to bounded fan-in. Search fades unrelated nodes; selected or impacted nodes highlighted; zoom/pan/fit and parallel accessible text details. Impact emphasis marks affected endpoints and edges descending one minimum-depth level toward the target (within returned hits), highlighting shortest dependency paths. Graph layout is not a measure of runtime latency. For dense graphs filter/search and cap visualization complexity.

## Components
App → Router → RepositoryList / RepositoryDetail → StatusPanel, Overview, GraphView, ImpactPanel, SmellPanel, ModuleSummary. Shared query client, API wrapper and typed responses. Loading: skeleton or status text; polling status with aria-live; disabled submit while pending. Empty: explain no supported files/edges/findings; error: retry/readable message. Completed summary provenance visible. Responsive: desktop panels; mobile stacked; scroll table inside container, graph minimum height, no hover-only controls. Keyboard buttons/labels, focus outlines, adequate contrast, text equivalent for graph nodes, reduced animation, logical heading order.
