# UI Product Standard

## Purpose

This document defines the user-facing UI standard for PaperPilot Complete Beta.

The frontend must be a usable paper reading workspace, not a technical shell.

## Core UI Principle

PaperPilot must be workspace-first, not landing-page-first.

The user should understand the product within 10 seconds:

1. Upload a paper.
2. Open a paper from the library.
3. Let it parse.
4. Prepare AI search.
5. Generate the paper map.
6. Ask grounded questions.
7. Inspect citations and evidence.
8. Keep question history.

## Current App Structure

Current product layout:

1. A concise beta gate / home entry.
2. A paper library and upload rail on the left.
3. A paper reading workspace in the center.
4. An AI reading assistant on the right.

The main product value is the reading workspace, not a marketing page.

## Reading Workspace Layout

Current layout:

Top bar:

- product name
- current paper title
- parsing / AI status
- beta access indicator

Left sidebar:

- paper library
- upload entry
- refresh and delete actions

Center panel:

- paper reading workspace
- paper map
- source inspection
- parsed text disclosure

Right panel:

- Ask
- QA history
- citations
- evidence details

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
7. Exporting state if export is added later.

## Required Product Signals

The UI must repeatedly signal:

1. This is for academic PDF papers.
2. This is not generic chat.
3. Answers are grounded in source pages or passages.
4. Question history is persistent.
5. Source evidence is inspectable.

## Visual Quality Bar

The UI should feel like a serious tool.

Required qualities:

1. Clear hierarchy.
2. Obvious primary action.
3. Low visual noise.
4. Readable typography.
5. Stable three-column workspace.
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
6. History, notes, or export are hidden or treated as afterthoughts when they exist.
7. Error and parsing states are only console messages.
8. It feels like a demo instead of a tool.

## Frontend Implementation Rule

A frontend task is incomplete if it only makes the page prettier but does not improve the reading workflow.

A frontend task is also incomplete if it only makes functionality work but leaves the user unable to understand the workflow.

## Final UI Acceptance

Before release, a new user should be able to:

1. Open the app.
2. Understand what PaperPilot does.
3. Upload a paper.
4. Wait through parsing.
5. Prepare AI search.
6. Generate a paper map.
7. Ask a grounded question.
8. See citations.
9. Inspect source evidence.
10. Return later and keep the question history.

Without the developer explaining the UI.
