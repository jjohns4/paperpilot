---
name: product-review
description: Use before adding or changing any PaperPilot feature to check product fit and scope.
---

# Product Review Skill

## When to Use

Use before implementing any new feature or changing user-facing behavior.

## Goal

Prevent scope creep and keep PaperPilot focused on academic PDF reading.

## Procedure

1. Compare the feature against the fixed flow.
2. Decide Keep, Cut, or Defer.
3. Identify user-facing value.
4. Identify backend, frontend, RAG, and agent impact.
5. Check whether it threatens Complete Beta timeline.

## Hard Rules

Keep only features that support:

Upload PDF → parse paper → generate paper map → ask grounded questions → save notes → export Markdown.

Cut features that turn PaperPilot into:

- generic PDF chatbot
- citation manager
- paper recommender
- code reproduction agent
- enterprise knowledge base
- multi-paper research platform

## Output Format

- Decision: Keep / Cut / Defer
- Reason:
- User impact:
- Engineering impact:
- Risk:
