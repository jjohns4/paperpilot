---
name: agent-safety-review
description: Use when implementing or changing PaperReadingAgent tools, tool calling, orchestration, or agent policy.
---

# Agent Safety Review Skill

## When to Use

Use when changing agent behavior.

## Goal

Keep PaperReadingAgent bounded, useful, and evidence-grounded.

## Allowed Conceptual Tools

- search_paper
- get_chunk
- get_page_text
- get_section
- get_paper_map
- save_note
- list_notes
- export_notes

## Hard Rules

1. No unbounded autonomy.
2. No default web browsing.
3. No hidden data-changing actions.
4. No automatic note writing unless user asks.
5. No deleting user data without confirmation.
6. No unsupported paper conclusions.
7. Keep default max tool steps small.

## Output Format

- Tools changed:
- Data-changing behavior:
- Evidence behavior:
- Risks:
