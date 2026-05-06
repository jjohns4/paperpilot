---
name: frontend-implementation
description: Use for Next.js frontend, workspace UI, upload flow, AI panel, notes, and export.
---

# Frontend Implementation Skill

## When to Use

Use for frontend implementation tasks.

## Goal

Build a real paper reading workspace, not a generic chat page.

## Locked Frontend Stack

- Next.js App Router
- TypeScript
- Tailwind CSS
- shadcn/ui
- react-pdf / PDF.js
- npm

## Required Workspace Direction

Left side:

- PDF viewer area.
- page navigation eventually.
- citation target area eventually.

Right side:

- Paper Map.
- Ask.
- Read.
- Notes.

## Required UI States

- empty
- uploading
- parsing
- ready
- asking
- error

## Hard Rules

1. Do not build only a chat interface.
2. Do not hide errors in console only.
3. Do not add decorative complexity before usability.
4. The user must know what the system is doing.
5. Citations must be visible in AI answers when implemented.
6. Frontend must not call LLM providers directly.
7. Do not switch npm to pnpm or yarn.

## Output Format

- Changed files:
- UI states implemented:
- Commands run:
- Not tested:
- Risks:


## Required UI Standard

Frontend implementation must follow:

- docs/09_UI_PRODUCT_STANDARD.md

The final UI must be workspace-first.

A frontend task is not acceptable if it only produces a generic landing page or a generic chat interface.
