# JobPulse Project Status

Last updated: 2026-12-15

## Completed and verified

- FastAPI application and versioned API router
- PostgreSQL and Alembic migrations
- Argon2id password hashing
- JWT access tokens
- Refresh-token rotation and persistent SHA-256 digests
- Refresh-token revocation
- Email OTP generation and verification
- Password reset OTP flow
- SMTP delivery configuration
- Redis shared authentication rate limiting
- Account ownership and admin authorization
- IP and account Redis authentication rate limits
- Secure PDF/DOCX resume upload validation
- Resume storage, download, listing, and deletion
- PDF and DOCX text parsing
- Deterministic skill extraction
- Profile and preference CRUD
- Company and job-source administration
- Greenhouse, Lever, and Ashby provider adapters
- Job collection, update, search, filters, and pagination
- Saved jobs
- TF-IDF and skill-overlap matching
- Explainable match explanations
- Match recommendation generation
- Notifications
- Celery worker, beat schedule, and monitoring tasks
- Docker Compose API, worker, beat, Redis, and optional PostgreSQL services
- Database-aware health endpoint
- Security headers and restricted CORS
- Signup and sign-in browser pages
- Public landing page, dashboard, profile settings, job detail, and notifications pages
- Sequential onboarding for job preferences, skills, and optional company monitoring
- Company URL format/host validation without outbound requests
- Personalized job listing filtered by preferences and opted-in companies
- Saved jobs surfaced on the dashboard
- Password reset through an email OTP flow; password changes revoke refresh tokens
- Scheduled source sync limited to companies users have opted to monitor

## Test results

- Last full suite before onboarding changes: 11 tests passed.
- Post-change API, matching, monitoring, and onboarding selection: 11 tests passed,
  including preference persistence and monitor worker selection.
- Tests cover home/jobs endpoints, database CRUD, Argon2 hashing, resume security,
  Greenhouse normalization, and skill/match scoring.
- Development database migrated through `c3e8f91a2d46`.

## Incomplete or needs external credentials

- SMTP delivery: requires `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`,
  and `SMTP_FROM`.
- Live provider ingestion: requires valid Greenhouse, Lever, or Ashby board identifiers.
- Resume virus/malware scanning: requires ClamAV or a managed malware-scanning service.
- External object storage: Render/Ephemeral filesystem or AWS S3 credentials are required
  for durable resume storage in hosted containers.
- Dashboard content depends on jobs already present in the database; a configured
  Greenhouse, Lever, or Ashby source and running Redis/Celery services are needed
  for fresh jobs to appear.
- Payment checkout is not implemented; monitoring is currently free and the UI
  makes no payment attempt.
- Companies without configured Greenhouse, Lever, or Ashby sources remain in
  `awaiting_setup`; arbitrary company websites are not crawled.
- Production SMTP, Redis, PostgreSQL, and TLS credentials remain environment-specific.

## Known limitations

- Matching is explainable and deterministic; it is not a trained LLM ranking model.
- Email delivery is disabled until SMTP is configured.
- Resume parsing is best-effort and may reject malformed PDF/DOCX input.
- The Docker optional PostgreSQL service is for local development only.
- Local resume storage is suitable for development; production should use S3 or managed
  object storage.

## Next implementation milestone

- Add more integration and API tests.
- Expand the dashboard API binding for completed endpoints.
- Add S3-compatible resume storage.
- Add anti-virus scanning.
- Add production observability and alerting.
