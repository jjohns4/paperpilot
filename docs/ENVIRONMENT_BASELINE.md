# Environment Baseline

## Purpose

This document records the initial local development environment for PaperPilot.

It is a snapshot only. It does not authorize Codex to modify the environment.

## Machine

- OS: Ubuntu 22.04
- Editor: VSCode
- Development assistant: Codex CLI

## Detected Versions

- Python: 3.13.12 from active conda base environment
- Node.js: v20.20.2
- npm: 10.8.2
- Git: 2.34.1
- Codex CLI: 0.128.0
- Docker: 29.1.3
- Docker Compose: unavailable via `docker compose`

## Fixed Environment Decisions

1. Codex must not modify global Python, Node, npm, Docker, or conda settings.
2. Codex must not run `sudo apt install`.
3. Codex must not install backend or frontend dependencies without explicit human approval.
4. Codex must not create, delete, or modify conda environments.
5. Codex must not assume the active conda base Python is the project backend Python.
6. The backend target Python version should be Python 3.11 or Python 3.12 unless the human explicitly changes this decision.
7. Docker Compose is not available at project start and must not be assumed.
8. Any dependency or environment change must be proposed first, with reason and risk.

## Human-Owned Responsibilities

The human owns:

- Python version choice
- virtual environment creation
- dependency installation
- Docker / Docker Compose setup
- API keys
- database credentials
- cloud deployment accounts

## Codex-Owned Responsibilities

Codex may:

- read files
- edit project files
- generate code according to explicit tasks
- run approved project-local commands
- report required dependencies

Codex may not:

- repair the system environment
- silently install dependencies
- switch package managers
- change global settings
- claim a command was run if it was not run

## Stop Conditions

Codex must stop and report if a task requires:

- installing a new dependency
- changing Python or Node versions
- using Docker Compose
- using a cloud service
- using an API key
- modifying global environment settings
