# Static analysis contract

## What is checked

`backend/tests/fixtures/accuracy/cases.json` is a corpus of small, hand-labelled virtual repositories. Source strings are parsed, never executed. Each case defines the exact expected IMPORTS and CALLS edges; the test rejects both missing and unexpected edges and checks all endpoints exist. Source line suffixes are removed only for comparing human-readable expected identities.

Cases cover Python relative/aliased/dotted imports, imports local to a function, nested scopes with duplicate names, parameter and assignment shadowing, ambiguous definitions, JS/TS named and namespace imports, malformed syntax, and dynamic dispatch that deliberately remains unresolved. These are regression examples, not a representative accuracy benchmark across all software.

## Supported resolution

- Python local modules and package `__init__.py`, relative imports, selected direct imported calls.
- JS/TS relative files and directory `index` modules; named import aliases and namespace calls.
- Unique lexical function/class declarations; nested functions are visible in their containing scope, not everywhere in their file.
- Parameters and selected local bindings suppress speculative calls to same-named outer symbols.
- Containment edges and supported imports remain useful even when call targets cannot be resolved.

## Intentional uncertainty

No type inference or runtime execution. Instance methods, decorators changing behavior, reflection, `getattr`, computed property calls, monkey-patching, wildcard imports, re-exports, package aliases/tsconfig paths, named default-export resolution, and CommonJS binding resolution are not guaranteed. Conditional declarations, closures with rebinding, Python `global`/`nonlocal`, comprehensions, and JS block scoping can still be approximate. Imports under conditionals are potential dependencies, not evidence that the branch executes.

Malformed source retains its module node without inferred symbol/call edges. Large individual files and vendor/generated folders are skipped by discovery. Unsupported extensions are excluded from file counts. The current API does not expose a per-file diagnostic report, so a completed job means the pipeline completed, not every source construct was understood.

## Reading impact and smells

Impact is reverse reachability over the inferred graph, including containment to connect symbols to owning scopes. It cannot prove which tests will fail or what will execute. Depth is graph distance, not runtime cost. Fan-in is an inferred dependency count, not business importance. Smell thresholds identify candidates for inspection, not defects by themselves.
