---
name: release-checklist
description: Use before demo, deployment, or resume-ready release.
---

# Release Checklist Skill

## When to Use

Use before demo, deployment, or resume use.

## Demo Readiness

Check:

1. Landing page explains product.
2. Upload works.
3. Demo PDF works.
4. Paper map appears.
5. Ask returns grounded answer.
6. Citations are visible.
7. Notes can be saved.
8. Markdown export works.
9. Errors are user-readable.
10. README has quickstart.

## Security

Check:

1. No API keys committed.
2. .env.example exists.
3. Upload size limit exists.
4. File type validation exists.
5. LLM failure has fallback.
6. Parser failure has fallback.

## Resume Readiness

Check:

1. Architecture docs exist.
2. RAG design exists.
3. Agent design exists.
4. API contract exists.
5. Evaluation or smoke plan exists.
6. Demo screenshots or video can be produced.


## External Use

Before sharing with users, check:

1. Docker Compose deployment path exists.
2. Access token gate exists.
3. Upload size limit exists.
4. Protected APIs require token.
5. Users are warned not to upload sensitive documents.
6. README explains private beta deployment.
7. Database and upload persistence are documented.
