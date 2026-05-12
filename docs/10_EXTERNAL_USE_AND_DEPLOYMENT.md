# External Use and Deployment

## Purpose

This document defines how PaperPilot Complete Beta will be made usable by other people.

PaperPilot must not remain a local-only developer project.

## Deployment Target

Complete Beta deployment target:

- single-machine Docker Compose deployment

The deployment should run on:

- Ubuntu server
- VPS
- lab machine
- personal server

The deployment includes:

1. frontend container.
2. backend container.
3. PostgreSQL 16 + pgvector container.
4. Redis container.
5. upload storage volume.

## Not the Deployment Target

Complete Beta does not use:

1. Vercel + Render split deployment.
2. Supabase or Neon as the main database.
3. S3, R2, OSS, or cloud object storage.
4. Managed Redis.
5. Kubernetes.
6. Public multi-tenant SaaS architecture.

## External User Mode

PaperPilot Complete Beta is a private beta product.

It can be shared with:

1. classmates.
2. friends.
3. interviewers.
4. selected testers.

It is not an open public SaaS.

## Access Control

Complete Beta must include a simple beta access gate.

Use:

- `PAPERPILOT_ACCESS_TOKEN`

Rules:

1. `/api/health` may remain public.
2. Upload, parsing, QA, paper map, history, and paper APIs require the access token.
3. Frontend should ask for the beta access token before allowing product use.
4. Frontend may store the token in `localStorage` for beta convenience.
5. Backend must enforce the token for protected APIs.
6. This is not full authentication.
7. This is not multi-user account management.

## Data Boundary

Complete Beta is single-tenant/private beta.

It does not guarantee strong per-user data isolation.

Users should be told not to upload sensitive or private documents.

Future multi-user privacy is out of scope for Complete Beta.

## Required External-Use Capabilities

Before sharing with real users, the system must have:

1. Docker Compose deployment command.
2. `.env.example` with required variables.
3. backend and frontend containers.
4. PostgreSQL and Redis containers.
5. upload storage volume.
6. access token gate.
7. upload size limit.
8. user-readable parser failure.
9. user-readable model failure.
10. README deployment section.
11. simple backup note for database and uploads.
12. no committed secrets.

## Domain and HTTPS

Complete Beta should support deployment behind a reverse proxy.

Recommended shape:

1. domain or server IP points to reverse proxy.
2. reverse proxy handles HTTPS.
3. frontend is served to users.
4. frontend calls backend API through configured base URL.

The exact reverse proxy implementation can be Nginx or Caddy, but the product must not depend on a managed platform.

## Sharing Standard

The project is not externally usable if:

1. It only runs on the developer laptop.
2. It requires the developer to manually run multiple commands for each user.
3. Users need source code knowledge.
4. Users can access protected APIs without the beta token.
5. Users cannot understand upload / parsing / QA errors.
6. Uploaded files are stored in a temporary path with no documented persistence.

## Final Rule

PaperPilot Complete Beta must be deployable and shareable as a private beta web product.
