# TODO Improvements

### Expired refresh_tokens rows are never cleaned up
- **What:** Rows in `refresh_tokens` are only deleted on logout or rotation. A user who never logs out or refreshes (e.g. abandons the session) leaves a row that outlives its own `expires_at` forever.
- **Where:** `app/models/refresh_token.py`, `app/api/routes/auth.py`
- **Why:** Unbounded table growth over the life of a real deployment; not a correctness bug (expired tokens are still rejected on use) but worth a periodic sweep.
- **Risk:** Low — additive only (a scheduled job or a `DELETE ... WHERE expires_at < now()` on some cadence).
- **Effort:** Low

### Changing the password keeps the other sessions alive
- **Category:** Bug
- **Flagged by:** Dev Sr, QA
- **What:** revoke the account's other refresh tokens when the password is changed from inside the account. The Laravel template already does it and keeps only the session that made the request.
- **Where:** `app/api/routes/account.py`
- **Why:** someone who changes the password because of a suspicious login expects the other devices to be signed out. The reset by email already does it.
- **Risk:** the access token does not say which refresh token it came from. Revoking all of them signs out the current device too when its access token expires; keeping it needs a session id in the token.
- **Effort:** Low (revoke all) / Medium (keep the current one)

### Rate limit on the password reset request
- **Category:** Feature
- **Flagged by:** Dev Sr
- **What:** apply the same limit used by login and register to `POST /auth/forgot-password`.
- **Where:** `app/api/routes/auth.py`
- **Why:** each call sends an email, so anyone can flood a user's inbox.
- **Risk:** low; a new 429 answer on that route.
- **Effort:** Low
