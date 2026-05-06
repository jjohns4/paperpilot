# UI Product Standard

## Purpose

This document defines the final user-facing UI standard for PaperPilot Complete Beta.

The frontend must not remain a rough technical shell. It must become a usable paper reading workspace.

## Core UI Principle

PaperPilot must be workspace-first, not landing-page-first.

The user should understand the product within 10 seconds:

1. Upload a paper.
2. Open a paper from the library.
3. Read the PDF.
4. Ask grounded questions.
5. Save notes.
6. Export Markdown.

## Final App Structure

Complete Beta should include:

1. A concise landing/home page.
2. A paper library page.
3. A paper upload flow.
4. A paper reading workspace.
5. A notes/export area.

The main product value is the reading workspace, not the marketing page.

## Reading Workspace Layout

Preferred final layout:

Top bar:
- product name
- current paper title
- parsing status
- export action
- settings/access indicator

Left sidebar:
- paper library
- upload entry
- recent papers

Center panel:
- PDF viewer
- page navigation
- citation target location

Right panel:
- Paper Map tab
- Ask tab
- Read tab
- Notes tab

## First-Screen Requirements

On the first screen, a user must immediately see:

1. Upload PDF action.
2. Paper library or empty library state.
3. Clear explanation that answers are citation-grounded.
4. Clear path into the reading workspace.

Do not bury the upload action under decorative content.

## Required UI States

The UI must visibly support:

1. Empty state.
2. Uploading state.
3. Parsing state.
4. Ready state.
5. Asking state.
6. Error state.
7. Exporting state if export takes time.

## Required Product Signals

The UI must repeatedly signal:

1. This is for academic PDF papers.
2. This is not generic chat.
3. Answers are grounded in source pages/chunks.
4. Notes are persistent.
5. Markdown export is part of the workflow.

## Visual Quality Bar

The UI should feel like a serious tool.

Required qualities:

1. Clear hierarchy.
2. Obvious primary action.
3. Low visual noise.
4. Readable typography.
5. Stable two/three-column workspace.
6. Consistent spacing.
7. No decorative cards that do not support user tasks.
8. No oversized hero that hides the actual tool.

## Too-Weak UI Warning Signs

The UI is not acceptable if:

1. It looks like a generic landing page.
2. The upload action is not obvious.
3. The user cannot tell where the PDF will appear.
4. The Ask panel looks like generic chat.
5. Citation behavior is not visible.
6. Notes/export are hidden or treated as afterthoughts.
7. Error and parsing states are only console messages.
8. It feels like a demo instead of a tool.

## Frontend Implementation Rule

A frontend task is incomplete if it only makes the page prettier but does not improve the reading workflow.

A frontend task is also incomplete if it only makes functionality work but leaves the user unable to understand the workflow.

## Final UI Acceptance

Before Complete Beta release, a new user should be able to:

1. Open the app.
2. Understand what PaperPilot does.
3. Upload a paper.
4. Wait through parsing.
5. Ask a grounded question.
6. See citations.
7. Save a note.
8. Export Markdown.

Without the developer explaining the UI.
