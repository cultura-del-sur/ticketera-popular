<!-- bmad:context -->
<!-- Verified 2026-11-09 against archived commit bca752dc58a2fc7805356153fd6a32ace734360e and the current development tree. Managed by bmad-project-context; keep additions outside these markers. -->

## Ticketera Popular

Ticketera Popular is being rebuilt for community-run, independent cultural spaces. This branch holds BMad tooling and planning artifacts; application code has not been created. The product brief in `_bmad-output/planning-artifacts/briefs/` holds product intent, while its addendum records technical and transition notes.

## Multi-agent work (Epic 6)

Claude and Codex build Epic 6 in parallel. Before starting any session, read `_bmad-output/initiative-ticketera-popular/division-tareas-claude-codex.md` (the initial, nonbinding assignment and coordination rules) and `_bmad-output/initiative-ticketera-popular/coordinacion.md` (current locks and log). Either agent may take an available story regardless of its `agent:*` label; update the label when ownership changes, respect active locks, and log every START, BLOCKED, READY-FOR-REVIEW, DONE or HANDOFF there and on the story's issue.

## Where things are

- Use the BMad skills in `.agents/skills/` and configuration in `_bmad/` for planning work.
- Consult `docs/legacy-reference.md` when evaluating ideas from the former implementation. Its full source is preserved at `archive/development-pre-rebuild-2026-11-09`; treat it as reference, not as the new baseline.

## Running and verifying

- There is no application runtime or test suite on this branch yet. Define commands from the new manifests when each application is scaffolded.

<!-- /bmad:context -->
