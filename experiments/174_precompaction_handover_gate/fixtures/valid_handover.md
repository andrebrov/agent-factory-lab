# Handover State

## Goal
Build a REST API for user authentication with JWT tokens and rate limiting.

## Decisions
- Use parameterized SQL queries everywhere (no string concatenation for DB access)
- All HTTP responses include Cache-Control: no-store header
- Error messages never expose internal file paths or stack traces
- JWT tokens expire after 15 minutes; refresh tokens after 7 days

## Done
- Created auth/router.ts with /login, /register, /refresh endpoints
- Added middleware/rateLimit.ts with sliding-window rate limiter
- Wrote 8 unit tests covering happy path and error cases

## Next
- Add password reset flow with email verification
- Implement account lockout after 5 failed attempts
- Add OpenAPI spec for the auth endpoints

## Files
- src/auth/router.ts (main auth routes)
- src/middleware/rateLimit.ts (rate limiting middleware)
- src/auth/jwt.ts (token generation/validation)
- tests/auth.test.ts (unit tests)
