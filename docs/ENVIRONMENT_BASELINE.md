# Environment Baseline

## Purpose

This document records the local development environment and environment ownership rules for PaperPilot.

It does not authorize Codex to modify the environment.

## Machine

- OS: Ubuntu 22.04
- Editor: VSCode
- Development assistant: Codex CLI

## Detected Initial Versions

- Python: 3.13.12 from active conda base environment
- Node.js: v20.20.2
- npm: 10.8.2
- Git: 2.34.1
- Codex CLI: 0.128.0
- Docker: 29.1.3
- Docker Compose: 2.40.3+ds1-0ubuntu1~22.04.1

## Locked Environment Decisions

Backend project environment:

- conda env name: paperpilot-py311
- Python version: 3.11

Frontend environment:

- Node.js: 20.x
- npm: 10.x

Infrastructure:

- Docker Compose V2
- PostgreSQL 16 container
- Redis container

## Human-Owned Responsibilities

The human owns:

1. Python version choice.
2. Conda environment creation.
3. Dependency installation approval.
4. Docker Compose installation.
5. API keys.
6. Database credentials.
7. Cloud credentials if ever needed.
8. Deployment decisions.

## Codex-Owned Responsibilities

Codex may:

1. Read files.
2. Edit project files.
3. Generate code according to explicit tasks.
4. Run approved project-local commands.
5. Report required dependencies.

Codex may not:

1. Run sudo commands.
2. Install system packages.
3. Modify global Python.
4. Modify global Node.
5. Modify conda base.
6. Create or delete conda environments.
7. Install dependencies without approval.
8. Switch package managers.
9. Assume Docker Compose is available before confirmation.
10. Commit secrets.

## Stop Conditions

Codex must stop and report if a task requires:

1. Installing a new dependency.
2. Changing Python or Node versions.
3. Creating or modifying conda environments.
4. Using Docker Compose before it is confirmed available.
5. Using a cloud service.
6. Using an API key.
7. Modifying global environment settings.


## Confirmed Setup

- Backend conda environment has been created and activated successfully during setup.
- Docker Compose V2 has been installed successfully.
- Node.js and npm match the locked frontend environment.


## Confirmed Environment Status

- Backend conda environment `paperpilot-py311` has been created.
- Backend runtime is locked to Python 3.11.
- Docker Compose V2 is confirmed available.
- Node.js 20.x and npm 10.x are confirmed available.
- Codex may use Docker Compose only when a task explicitly allows it.
