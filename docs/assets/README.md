# Documentation assets

These diagrams mirror the Mermaid diagrams embedded in the docs, provided as standalone,
version-controllable **SVG** files (SVG renders on GitHub, stays diff-able as text, and needs no
build step or binary blobs).

| File | Shows | Rendered inline in |
|---|---|---|
| [`architecture.svg`](architecture.svg) | High-level component overview | [architecture.md](../architecture.md) |
| [`pipeline.svg`](pipeline.svg) | Scan pipeline stages | [architecture.md](../architecture.md), [scanner.md](../scanner.md) |
| [`plugin-flow.svg`](plugin-flow.svg) | Plugin execution + cache flow | [plugin-system.md](../plugin-system.md) |

> The Markdown pages embed live Mermaid source so the diagrams stay editable in-place. These
> SVGs are the portable export for contexts that don't render Mermaid. If you change a diagram,
> update both the Mermaid block and the corresponding SVG.
