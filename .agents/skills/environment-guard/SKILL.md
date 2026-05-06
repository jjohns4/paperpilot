---
name: environment-guard
description: Use whenever a task touches dependencies, Python, Node, Docker, package managers, env vars, or external services.
---

# Environment Guard Skill

## When to Use

Use before any environment, dependency, package manager, Docker, API key, or cloud service change.

## Goal

Prevent Codex from breaking the local Ubuntu development environment.

## Hard Rules

Codex must not:

1. Run sudo commands.
2. Install system packages.
3. Modify global Python.
4. Modify global Node.
5. Modify conda base.
6. Create or delete conda environments.
7. Install dependencies without approval.
8. Assume Docker Compose exists.
9. Add cloud services without approval.
10. Commit secrets.

## Procedure

If an environment change is needed, stop and report:

1. What is needed.
2. Why it is needed.
3. Exact command proposed.
4. Risk.
5. Whether there is an alternative.

Do not execute until human approves.
