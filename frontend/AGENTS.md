# Frontend Rules

This directory is reserved for the PaperPilot frontend implementation.

Locked stack:

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- react-pdf / PDF.js
- npm

Product direction:

- Build a reading workspace, not a generic chat page.
- The main workspace must support `Paper Map`, `Ask`, `Read`, and `Notes`.
- The UI must show `empty`, `uploading`, `parsing`, `ready`, `asking`, and `error` states.

Hard rules:

1. Keep the frontend aligned with the paper reading workflow.
2. Preserve the PDF area plus right-side workspace concept.
3. Frontend components must not call LLM providers directly.
4. Do not switch package managers.
5. Do not install dependencies without approval.
6. Do not initialize Next.js in this stage.

Governing docs:

- `AGENTS.md`
- `docs/00_PROJECT_CONSTITUTION.md`
- `docs/07_TECH_STACK_LOCK.md`
- `docs/08_COMPLETE_BETA_BAR.md`
- `docs/03_WORKFLOW_AND_RESPONSIBILITIES.md`
- `docs/04_ARCHITECTURE_DECISIONS.md`
- `docs/ENVIRONMENT_BASELINE.md`
