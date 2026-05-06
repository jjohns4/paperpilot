# Workflow and Responsibilities

## Purpose

This document defines how the human, ChatGPT, and Codex collaborate.

## Human Responsibilities

The human owns:

1. Ubuntu environment.
2. Python version choice.
3. Node version choice.
4. Conda / venv decisions.
5. Dependency installation approval.
6. API keys.
7. Database credentials.
8. Cloud accounts.
9. Deployment accounts.
10. Final product decisions.

The human does not need to write all code manually.

## ChatGPT Responsibilities

ChatGPT owns:

1. Product architecture.
2. Scope control.
3. Stage planning.
4. Codex task prompts.
5. Review standards.
6. Architecture reasoning.
7. Interview defensibility.
8. Preventing overengineering.
9. Preventing buzzword stuffing.

## Codex Responsibilities

Codex owns:

1. Reading relevant docs.
2. Implementing explicit tasks.
3. Editing project files.
4. Running approved commands.
5. Reporting changed files.
6. Reporting commands run.
7. Reporting what was not tested.
8. Reporting risks and assumptions.

Codex is not allowed to decide product scope.

## Standard Development Loop

1. ChatGPT defines task.
2. Human sends task to Codex.
3. Codex implements scoped change.
4. Codex reports changed files and checks.
5. Human sends result to ChatGPT.
6. ChatGPT reviews.
7. Only after review does the next task start.

## Codex Must Stop If

1. New dependency is needed.
2. System install is needed.
3. Python or Node version changes are needed.
4. Docker Compose is required but unavailable.
5. Cloud credentials are needed.
6. Product behavior is ambiguous.
7. Scope expansion seems necessary.
8. Existing architecture would be violated.

## Reporting Format

After every task, Codex must report:

1. Summary.
2. Changed files.
3. Commands run.
4. Test or smoke result.
5. Not tested.
6. Risks.
7. Assumptions.
