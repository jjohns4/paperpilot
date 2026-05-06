---
name: test-and-smoke
description: Use before claiming a task is complete. Defines basic checks and reporting expectations.
---

# Test and Smoke Skill

## When to Use

Use before reporting any implementation task as complete.

## Goal

Avoid claiming success without evidence.

## Hard Rules

1. Do not say tested unless commands were run.
2. If tests were not run, say why.
3. Report failures honestly.
4. Do not delete or weaken tests to pass.

## Minimum Report

- Commands run:
- Result:
- Not tested:
- Failures:
- Next check:

## Future Backend Checks

- backend starts
- health endpoint works
- invalid upload rejected
- valid upload path works
- ask endpoint returns structured JSON when mocked

## Future Frontend Checks

- frontend starts
- main page loads
- upload UI visible
- loading state visible
- error state visible
- workspace layout visible
