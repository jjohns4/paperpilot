---
name: environment-guard
description: Use whenever a task touches dependencies, Python, Node, Docker, package managers, env vars, or external services.
---

# Environment Guard Skill

## When to Use

Use before any environment, dependency, package manager, Docker, API key, or cloud service change.

## Goal

Prevent Codex from breaking the Ubuntu development environment or drifting from the locked stack.

## Locked Environment

- Backend conda env: paperpilot-py311
- Backend Python: 3.11
- Frontend Node: 20.x
- Frontend npm: 10.x
- Infrastructure: Docker Compose V2

## Hard Rules

Codex must not:

1. Run sudo commands.
2. Install system packages.
3. Modify global Python.
4. Modify global Node.
5. Modify conda base.
6. Create or delete conda environments.
7. Install dependencies without approval.
8. Switch npm to pnpm or yarn.
9. Assume Docker Compose exists before confirmation.
10. Add cloud services without approval.
11. Commit secrets.

## Procedure

If an environment change is needed, stop and report:

1. What is needed.
2. Why it is needed.
3. Exact command proposed.
4. Risk.
5. Alternative if any.

Do not execute until the human approves.
