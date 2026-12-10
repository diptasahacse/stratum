# Stratum documentation site

A Next.js 16 + Nextra 4 site that explains how the Stratum workflow works.

```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # production build + Pagefind search index
npm start
```

## How it stays up to date

- Hand-written pages live in `content/` (MDX). The sidebar order comes from each folder's `_meta.js`.
- Reference pages (`content/reference/cli.mdx`, `work-kinds.mdx`, `routing-signals.mdx`, `document-types.mdx`,
  `config-defaults.mdx`) are **generated from the engine** by `scripts/generate-reference.mjs` before every `dev` and
  `build`. They therefore always match `kit/.stratum/bin/stratum.py`, so do not edit them by hand. Python 3 must be on the PATH.
- The Bangla guide is under `content/bn/`.

## Writing pages

- MDX treats curly braces and angle brackets in prose as code: put `<ID>`-style placeholders in backticks.
- Diagrams: fenced `mermaid` code blocks.
- Components: `Callout`, `Steps`, `Cards`, `Tabs` from `nextra/components`.

`zod` is pinned via `overrides` in `package.json` because newer 4.x releases break Nextra 4.6's layout validation.
