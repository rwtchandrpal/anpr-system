# Security checklist (PIL-05)

Check every item before the pilot starts, and again after any change to the gate laptop.
Items marked **[x]** are enforced in code and covered by tests, so they only need re-checking if
that code changes. Items marked **[ ]** must be checked by hand on the gate laptop; write the
date and your initials next to each one when you do.

Design background: [architecture §10](architecture.md#10-security-and-privacy).

## Login and sessions

- [x] **Login rate limit.** 5 failed logins for one username from one IP, or 20 from one IP for
  any usernames, within 15 minutes give `429` with `Retry-After`. The password is not checked
  while blocked. Settings: `LOGIN_MAX_FAILURES`, `LOGIN_MAX_FAILURES_PER_IP`,
  `LOGIN_WINDOW_MINUTES`. Tests: `backend/tests/test_hardening.py`.
- [x] **Failed logins are audited** (`login_failed` in the audit log, with IP).
- [x] **Passwords** are stored as Argon2id hashes; sessions are random tokens stored only as hashes,
  in an `HttpOnly; Secure; SameSite=Strict` cookie. Tests: `backend/tests/test_auth.py`.
- [ ] **Default admin password changed.** Log in as each admin and guard account and change any
  password that was set up for testing.

## Requests

- [x] **Origin check** on every write request (CSRF defence). Tests: `backend/tests/test_auth.py`.
- [x] **Deny by default.** Every route needs a login unless listed in `security.PUBLIC_ROUTES`;
  every route a guard may call is listed in `GUARD_ROUTES`; a guard gets `403` on all others.
  Tests: `backend/tests/test_access.py`.
- [x] **Upload limits.** Photos: JPEG or PNG only, at most `MAX_UPLOAD_MB` (8 MB) and
  `MAX_IMAGE_MEGAPIXELS` (40 MP, read from the header before decoding). Worker crops: JPEG, 2 MB.
  Vehicle imports: CSV/XLSX, size cap. Tests: `test_hardening.py`, `test_recognitions.py`,
  `test_worker.py`, `test_imports.py`.
- [x] **No stack traces.** Unexpected errors return `{"detail": "Internal error"}` and are logged
  on the server only. Test: `test_unexpected_error_gives_plain_500_without_trace`.
- [x] **Swagger off.** `/api/docs` and `/api/openapi.json` are `404` unless `API_DOCS=true`.
  Test: `test_swagger_is_off_by_default`.

## Gate laptop settings

- [ ] **`.env` checked.** `API_DOCS=false`, `COOKIE_SECURE=true`, a new random `WORKER_TOKEN`
  (at least 24 characters) and `POSTGRES_PASSWORD`. Make random values with
  `py -c "import secrets; print(secrets.token_urlsafe(32))"`.
- [ ] **Debug off.** The API runs from Docker (`uvicorn` without `--reload`), not `npm run dev`
  or a reload server. Check with `docker compose ps` and open `https://<gate-laptop>/api/docs`:
  it must show "Not Found".
- [x] **HTTPS through Caddy** with security headers; HTTP redirects to HTTPS; the API trusts
  `X-Forwarded-For` only from Caddy. Tests: `test_client_ip_behind_proxy`.
- [ ] **HTTPS on every browser machine.** Caddy's root certificate is trusted on the guard laptop
  and each admin PC (docs/deployment.md step 4, "Trust the HTTPS certificate"), and the guard screen opens over `https://`
  with no warning.
- [ ] **Login limit with one shared address understood.** With Docker Desktop on Windows, the
  guard laptop and every LAN browser reach the API from the same Docker address, so the
  per-IP limit (20 failures in 15 min) is shared: someone failing on purpose can block all
  logins for 15 minutes. Sessions last 12 h, so a logged-in guard screen keeps working. If
  this matters, lower the risk by keeping admin PCs off the gate network, or raise
  `LOGIN_MAX_FAILURES_PER_IP`. Check the audit log's IP column on the real laptop.
- [ ] **Database not exposed.** Postgres listens only inside Docker or on `127.0.0.1`, not on the
  LAN.
- [ ] **Screen lock** on the guard laptop when unattended; Windows updates on.

## Secrets and data in git

- [x] **Secrets only in `.env`**, which is git-ignored. `.env.example` lists names only.
  (`SECRET_KEY` is reserved; sessions do not use it.)
- [x] **No images, videos, datasets or model weights in git** (`.gitignore` covers `data/`,
  `media/`, `/models/`). Before each commit run `git status` and check.
- [ ] **History check before publishing** (PIL-14): search the history for secrets and plate
  images, for example `git log --all --stat | Select-String -Pattern "\.jpg|\.png|\.mp4|\.env$"`.

## Dependencies

- [x] **`pip-audit` and `npm audit --audit-level=high`** run in CI on every push
  ([ci.yml](../.github/workflows/ci.yml)).
- [ ] **Audits clean on the release you install.** Check that the last CI run on `main` passed
  before installing it on the gate laptop.

## Privacy

- [x] **No external lookups.** The API and worker call nothing outside the laptop.
- [x] **Images** are stored with random names under `MEDIA_DIR`, served only through
  `/api/entries/{id}/crop` to a logged-in user, and each view is audited (`image.view`).
- [x] **Retention.** Images older than `image_retention_days` (Settings page) are deleted every
  6 hours; entry text is kept. Test: `backend/tests/test_admin.py`.
- [ ] **Gate sign and permission** in place (PIL-01).
