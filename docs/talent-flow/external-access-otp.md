# DijiTalentFlow external access: magic link, email OTP and Copy Link

Applies to talent-api (migration head `g1b2c3d4e5f6`), talent-web 1.5.0 and talentflow-portal-web 1.1.0 (PR #243).

## 1. Flow

1. A TalentFlow staff member generates an access link for a client contact. The **recipient email is mandatory**. The link is `<portal>/access#<token>`; the token is only in the URL fragment, so it is never sent to a server log.
2. The client opens the link. The portal posts the token to `POST /api/talent/external/redeem`. Redeem **never issues a session**. It validates the grant and emails a 6-digit code to the grant's registered recipient, returning `{challenge_token, masked_email, email_sent, expires_in, resend_after}`.
3. The client enters the code. `POST /api/talent/external/verify-otp` takes `{token, challenge_token, otp_code}`. On success it returns a 45-minute session JWT carrying `external.otp_verified = true`.
4. Every protected portal route (`get_talent_external_scope`) re-loads the grant and rejects the request unless the grant is active, has a recipient, and the session has `otp_verified`.
5. When a session ends (expiry, revocation, regeneration) the portal shows "Your session has ended" with **Verify again**, which sends a new code only when the visitor chooses to. Sessions are never renewed in the background.

## 2. Security controls

| Control | Implementation |
|---|---|
| Code generation | `secrets.randbelow(1_000_000)`, six digits |
| Code storage | HMAC-SHA256 hex digest keyed by `PORTAL_OTP_HMAC_SECRET`; the plaintext is never stored or logged |
| Comparison | `hmac.compare_digest` |
| Validity | 5 minutes (`portal_otp_validity_minutes`) |
| Attempts | 5 per challenge (`portal_otp_max_attempts`); the challenge is consumed at the limit |
| Atomicity | Consumption and attempt counting are single conditional `UPDATE`s; under concurrency at most one verification succeeds |
| Resend cooldown | 60 s, claimed by a conditional `UPDATE` of `magic_link_grants.otp_last_sent_at` (holds across replicas and restarts); `429` with `Retry-After` |
| Previous codes | Issuing a challenge marks every earlier live challenge for the grant as used |
| Challenge identifier | UUID `challenge_token`; verification also requires the link token, binding the challenge to the grant the caller holds |
| Delivery truth | `email_sent` is true only for a `SUBMITTED` Graph send. `DISABLED`, `BLOCKED` or `FAILED` invalidate the challenge and return `503` |
| Recipient | Codes go only to `magic_link_grants.contact_email`; no API lets an external caller change it |
| Session gate | `otp_verified` required; pre-OTP sessions and grants without a recipient are rejected (`401`) |
| Revocation | Revoke, regenerate and expiry take effect on the next request of any existing session |
| Secrets at startup | The API refuses to start against a non-SQLite database if any signing/HMAC/encryption secret is a `dev-only` default or either new key is shorter than 32 characters. Migrations and scripts are not affected |

### Rate limits (database-backed, `portal_auth_rate_events`)

From `apps/talent-api/app/services/portal_rate_limit.py`. Shared by all replicas and kept across restarts; a rejected call still counts.

| Bucket | Key | Limit |
|---|---|---|
| `redeem_ip` | client IP | 20 per 60 s |
| `verify_ip` | client IP | 20 per 60 s |
| `verify_grant` | grant | 25 per 900 s |
| `otp_send_grant` | grant | 5 emails per 3 600 s |

The client IP is the right-most public address in `X-Forwarded-For` (internal Azure hops and caller-supplied entries to its left are ignored). An in-process limiter (10 per IP per minute, 100 global) remains on `/redeem` as an extra layer. Events older than one day are pruned opportunistically.

## 3. Copy Link

`POST /api/talent/external/grants/{public_id}/copy-link` (TalentFlow staff, portfolio-scoped) decrypts `encrypted_token` (Fernet, key derived with HKDF-SHA256 from `TOKEN_ENCRYPTION_SECRET`, separate from every signing key) and returns the original URL. It does not change the token, expiry or usage counters. It returns `409` for expired, revoked or pre-feature links (no stored token), sets `Cache-Control: no-store`, and is audited as `talent.external.link_copied` without the token. Create and regenerate responses, which also carry the raw token, are `no-store` too.

## 4. Links without a recipient (remediation)

Grants created before the recipient email was mandatory may have `contact_email = ''`. They are listed with `needs_remediation = true` ("No email — regenerate required"). Such links:

- are refused at redeem with `403` ("needs to be reissued"); no code is sent;
- cannot be extended (`409`);
- can be regenerated only with a recipient email in the body (`422` otherwise). Regeneration revokes the old link and issues a new one for the same client.

Regeneration never changes the recipient of a link that already has one. Grants are never deleted and their client association never changes.

## 5. Migration `g1b2c3d4e5f6`

Chain: `c4d6e8f0a2b3` (live before this release) and `f1b2c3d4e5a6` merge at `g0a1b2c3d4e5`, then `g1b2c3d4e5f6`.

- `portal_otp_challenges`: adds `otp_hash`, `challenge_token` (unique) and `last_sent_at`; existing rows get a random token and an unmatchable hash and are marked used before the columns become `NOT NULL`; drops `otp_code`.
- `magic_link_grants`: adds nullable `otp_last_sent_at`.
- Creates `portal_auth_rate_events` with indexes on `(bucket, key_hash, created_at)` and `created_at`.

Tested on SQLite and PostgreSQL 16 from an empty database and from the live schema with representative grants and plaintext challenges; grants are unchanged and old challenges invalidated.

### Rollback

- **Never roll the talent-api image back to a pre-hardening build** (#242 or earlier): those builds issue sessions without OTP. Recover by rolling forward, or by deactivating the previous fixed revision.
- To stop all external access immediately, revoke the affected grants.
- `alembic downgrade g0a1b2c3d4e5` is schema-only: it invalidates every challenge and restores an empty `otp_code` column, so no code issued under the hardened scheme can be used.
- Mail can be switched off by removing `MAIL_TRANSPORT`/`MAIL_POLICY` from talent-api; redeem then fails closed with `503`.

## 6. Operations

### Key Vault secrets (per environment, never shared)

| Secret | Env var | Purpose |
|---|---|---|
| `external-session-jwt-secret` | `EXTERNAL_SESSION_JWT_SECRET` | Signs portal sessions |
| `portal-otp-hmac-secret` | `PORTAL_OTP_HMAC_SECRET` | HMAC key for stored code digests |
| `token-encryption-secret` | `TOKEN_ENCRYPTION_SECRET` | Fernet key for recoverable link tokens |

Declared in `deploy/bicep/foundation.bicep` (expected names) and `deploy/bicep/main.bicep` (Key Vault references), generated if absent by `deploy/init-secrets.sh` (`openssl rand -hex 32`). Rotating `token-encryption-secret` makes existing links un-copyable (Copy link returns `422`; regenerate them). Rotating `portal-otp-hmac-secret` only invalidates codes in flight.

### Mail

| Env | `talentMailTransport` | `talentMailPolicy` | Allowlist |
|---|---|---|---|
| DEV | `graph` | `internal_allowlist` | `sa-paymentslip@dijitalteam.com` |
| UAT | `graph` | `internal_allowlist` | `@dijitalteam.com` |
| PROD | `graph` | `production` | — |

Sender: `appassistant@dijitalteam.com`, through talent-api's own system-assigned managed identity. Subject: `DijiTalentFlow – Your verification code` (never contains the code). Body: shared DijiOne template (`mail_client_py.templates.render_email`).

Exchange RBAC for Applications, one assignment per environment (`DijiTalentFlow-<Env>-MailSend`, role `Application Mail.Send`, scope `DijiApps-AppAssistant-Mailbox-Scope`): `deploy/runbooks/exchange-mail-rbac/verify-talent-api-mail-rbac.ps1` (read-only) and `grant-talent-api-mail-rbac.ps1` (idempotent, `-WhatIf`). Graph may take up to an hour to honour a new grant.

`deploy/mail-config-guard.sh` includes talent-api, so a deployment that would switch its email on or off stops unless `ALLOW_MAIL_CONFIG_CHANGE=1` is set deliberately.

### Scaling

Unchanged: talentflow-portal-web `minReplicas` 0 in DEV and UAT, 1 in PROD.

## 7. Troubleshooting

| Symptom | Cause and action |
|---|---|
| Client sees "This access link needs to be reissued" | Grant has no recipient. Regenerate it with the recipient's email. |
| "Please wait a moment" / resend disabled | 60 s cooldown or a rate limit. Wait; after 5 codes in an hour per link, wait up to an hour. |
| "We couldn't send your verification code" (`503`) | Mail outcome `DISABLED`, `BLOCKED` (DEV/UAT allowlist) or `FAILED` (Graph/RBAC). Check talent-api logs for `Portal OTP not delivered: outcome=…` and the correlation id `talent-otp-<challenge_token>`. |
| Code accepted nowhere | Codes expire after 5 minutes, after 5 wrong attempts, and when a newer code is requested. Request a new code. |
| "Your session has ended" | Session expired (45 min) or the link was revoked, regenerated or expired. Verify again; if the link is no longer valid the portal says so. |
| Copy link disabled or `409` | Link expired, revoked, or issued before Copy link existed. Extend or regenerate. |
| Copy link `422` | Stored token cannot be decrypted (key rotated). Regenerate. |
| talent-api does not start: "Insecure or missing secrets" | A Key Vault secret is missing, a `dev-only` default, or a new key is shorter than 32 characters. Run `deploy/init-secrets.sh <env>`. |
