# Stratum extension

Stratum is a documentation-first, human-approved workflow for building software with AI agents.

- If the workspace has a `.stratum/` folder, it uses Stratum: follow `AGENTS.md` (loaded through
  `context.fileName` in `.gemini/settings.json`) and `.stratum/WORKFLOW.md`, and route every request with the
  `stratum-router` skill. Never approve documents and never edit `.stratum/approvals.jsonl`.
- If it has no `.stratum/` folder, ignore Stratum unless the user asks for it; then use the `stratum-setup`
  skill (tool id `gemini-extension`), which previews the changes and asks before installing.
