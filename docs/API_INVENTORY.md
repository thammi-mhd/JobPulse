# JobPulse API Inventory

All routes are mounted under `/api/v1`.

## Authentication

- `POST /auth/register`
- `POST /auth/login`
- `POST /auth/refresh`
- `POST /auth/logout`
- `POST /auth/otp/request`
- `POST /auth/otp/verify`
- `POST /auth/forgot-password`
- `POST /auth/reset-password`

## Users

- `GET /users/`
- `GET /users/me`
- `GET /users/{user_id}`
- `PATCH /users/{user_id}/username`
- `PATCH /users/{user_id}/email`
- `PATCH /users/{user_id}/password` (requires current password and password-reset OTP)
- `DELETE /users/{user_id}`

## Profile and preferences

- `GET /profile`
- `PUT /profile`
- `GET /preferences` (includes company monitor selections and setup state)
- `PUT /preferences` (saves roles, skills, locations, and company monitor selections)
- `POST /preferences/verify-company-url` (validates URL shape and host only; never fetches it)

## Jobs

- `GET /jobs`
- `GET /jobs/recommended` (uses the signed-in user's preferences and selected companies)
- `GET /jobs/saved`
- `GET /jobs/companies` (companies available for monitoring)
- `GET /jobs/{job_id}`
- `POST /jobs/{job_id}/save`
- `DELETE /jobs/{job_id}/save`
- `POST /jobs/admin/companies`
- `POST /jobs/admin/sources`
- `POST /jobs/admin/sources/{source_id}/sync`

## Resumes

- `POST /resumes`
- `GET /resumes`
- `GET /resumes/{resume_id}`
- `DELETE /resumes/{resume_id}`

## Matches

- `POST /matches/generate`
- `GET /matches`

## Notifications

- `GET /notifications`
- `PATCH /notifications/{notification_id}/read`

## System

- `GET /` (public landing page)
- `GET /health`
- `GET /docs`
- `GET /redoc`
- `GET /signup`
- `GET /login`
- `GET /onboarding`
- `GET /dashboard`
- `GET /profile` (web page; profile API is `/api/v1/profile`)
- `GET /notifications` (web page; notifications API is `/api/v1/notifications`)
- `GET /jobs/{job_id}` (web page; job API is `/api/v1/jobs/{job_id}`)

Company monitoring currently supports configured Greenhouse, Lever, and Ashby
job-board sources. Users can request any company; a company without a configured
source is saved as `awaiting_setup`. The Celery beat worker syncs only sources
that at least one user has opted to monitor.

Company URL verification checks HTTPS, credentials, port, and local/private
host constraints without making a request to the submitted URL. It does not
establish reachability or provider support. Payment checkout is not implemented.
