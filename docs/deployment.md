# Deploying to the gate laptop

Steps to set up the guard-cabin laptop for the pilot. Design background:
[architecture §11](architecture.md#11-deployment-pilot). Development setup is in the
[README](../README.md).

## What runs where

| Part | How it runs |
|---|---|
| Postgres, API | Docker Compose (`docker-compose.yml`), restart by themselves |
| Caddy (HTTPS, frontend) | Docker Compose, ports 80 and 443; serves `frontend/dist` and proxies `/api` |
| Worker (camera) | Native Python, started at logon by a scheduled task |
| Guard screen | Edge in kiosk mode, started at logon |
| Backup | Scheduled task, 02:00 every night |

## 1. Install

1. Windows updates done; a local Windows account for the guard laptop with a password.
2. Install Docker Desktop, Python 3.12, Git and Node.js LTS.
3. Clone the repository and follow the README to make `.venv` and install the packages
   (`pip install -r requirements-dev.txt` and `pip install -e "./core[onnx]"`).
4. Download the models: `python ml/scripts/get_models.py` (writes `models/`, git-ignored).

## 2. Configure `.env`

```powershell
Copy-Item .env.example .env
```

Then edit `.env`:

- `POSTGRES_PASSWORD` and `WORKER_TOKEN`: new random values. Make one with
  `py -c "import secrets; print(secrets.token_urlsafe(32))"`.
- `CAMERA_SOURCE`: the camera (`0` for the first USB camera, or an `rtsp://` address).
  `CAMERA_ID` and `CAMERA_NAME` as you want them to appear on the guard screen.
- `API_DOCS=false` and `COOKIE_SECURE=true` (the defaults).
- `GATE_HOSTS`: every name and IP people will type, for example
  `GATE_HOSTS=localhost, 192.168.1.20`. Give the laptop a fixed IP on the college network.

## 3. Build the frontend and start everything

```powershell
cd frontend; npm ci; npm run build; cd ..
docker compose up -d --build
```

Rebuild the frontend after every update (`git pull`), then `docker compose up -d --build`.

Check `http://127.0.0.1:8000/api/health` shows `"status": "ok"`. Create the first admin with the
CLI (see the README), then log in and add guards, vehicles and visitor purposes.

## 4. Trust the HTTPS certificate

Caddy makes its own certificate authority. Each computer that opens the app (the guard laptop
and every admin PC) must trust its root certificate once, or the browser shows a warning.

On the guard laptop, copy the certificate out of Caddy:

```powershell
docker compose cp caddy:/data/caddy/pki/authorities/local/root.crt gate-root.crt
```

Then on each computer, in PowerShell **as Administrator**:

```powershell
Import-Certificate -FilePath gate-root.crt -CertStoreLocation Cert:\LocalMachine\Root
```

Open `https://<laptop-ip>/guard`: there must be no warning. The certificate stays the same as
long as the `caddy_data` Docker volume is kept; don't delete it (`docker compose down -v` would).
The certificate file is public; the matching private key stays in the `caddy_data` volume on
the laptop. Anyone with that key could impersonate the gate app to computers that trust it,
so never copy the volume off the laptop.

## 5. Point the camera

Run the worker once by hand and watch the guard screen while a car drives through:

```powershell
.venv\Scripts\gate-worker.exe -v
```

Plate characters should be at least about 15–20 pixels tall in the camera image (PIL-02).

## 6. Make it start by itself

In PowerShell **as Administrator**, from the repository folder. Preview first:

```powershell
scripts\setup-gate-laptop.ps1 -GuardUrl https://localhost/guard -WhatIf
```

```powershell
scripts\setup-gate-laptop.ps1 -GuardUrl https://localhost/guard
```

Then in Docker Desktop, Settings > General, tick **Start when you sign in**. Restart the laptop
and check: the guard screen opens full screen, the camera shows online, and a registered test
plate gives **ALLOW**. Remove the tasks again with `scripts\setup-gate-laptop.ps1 -Uninstall`.

## 7. Backups

The nightly task runs `scripts\backup.ps1`, which keeps 7 days of `gate-*.dump` files in
`~\gate-backups`. Backups contain personal data: keep them on this laptop or an encrypted USB
drive, never in the repository or a cloud folder.

**Test a restore once** (into a new database, the live one is not touched):

```powershell
scripts\restore.ps1 -File $HOME\gate-backups\<newest>.dump -Database gate_restore_test
```

Compare a few counts with the live database, then delete the test database:

```powershell
docker compose exec db sh -c 'dropdb -U "$POSTGRES_USER" gate_restore_test'
```

To restore over the live database after a disk failure: `docker compose stop api`, then
`scripts\restore.ps1 -File ... -Database gate -Replace`, then `docker compose start api`.

## 8. Before the pilot

Go through [security-checklist.md](security-checklist.md) and tick every item. Print the
[guard guide](guard-guide.md) and keep it next to the laptop.
