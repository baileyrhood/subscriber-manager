# Subscriber Manager

Flask web app for managing IPTV subscriber records (MySQL/MariaDB), syncing line
extensions with the XUI One reseller panel, cleaning up long-expired XUI lines
(warn → disable / delete), sending Gmail-based renewals / announcements, optional
Telegram support-chat monitoring, and validating the public webplayer with a
Test Service popup.

## Run with Docker

Start Docker Desktop in Linux containers mode on Windows or macOS. On Linux,
install Docker Engine with the Docker Compose plugin. Run `docker version` and
`docker compose version` to check that the engine and Compose are available.

1. Clone the repository and enter the project folder.

   ```powershell
   git clone https://github.com/baileyrhood/subscriber-manager.git
   cd subscriber-manager
   ```

2. For a fresh setup, copy `.env.example` to `.env`. In PowerShell, run
   `Copy-Item .env.example .env`. In Bash, run `cp .env.example .env`.
   If you already have a `.env`, keep it and fill in any missing values from the
   example.

3. Open `.env` in a text editor. Set `MYSQL_ROOT_PASSWORD` and `DB_PASSWORD`
   to two different random passwords. Set `ADMIN_USER` to your preferred
   dashboard username.

4. Build the web image and generate a dashboard password hash. Enter your new
   dashboard password when prompted.

   ```powershell
   docker compose build web
   docker compose run --rm --no-deps web python -c "from getpass import getpass; from werkzeug.security import generate_password_hash; print(generate_password_hash(getpass('Dashboard password: ')))"
   ```

   In `.env`, set `ADMIN_PASSWORD_HASH='paste-the-full-hash-here'`. Keep the
   single quotes around the hash so Compose preserves its dollar signs.

5. Start MySQL and the web app.

   ```powershell
   docker compose up -d --wait
   docker compose ps
   Invoke-RestMethod http://127.0.0.1:5050/healthz
   ```

   In Bash, check health with `curl -fsS http://127.0.0.1:5050/healthz`. When
   the endpoint reports `status: ok` and `db: up`, open
   [http://127.0.0.1:5050](http://127.0.0.1:5050) and sign in with your
   dashboard username and password. Add a test record before entering real
   subscriber data.

The dashboard is bound to the local machine and MySQL stays on the Compose
network. Set `APP_PORT` in `.env` if port 5050 is occupied, then use the new
port in your browser and health check. An unconfigured XUI panel or webplayer
can show **Offline** while the dashboard and database are healthy.

### Everyday Docker commands

| Task | Command |
|---|---|
| View startup or error logs | `docker compose logs --tail=100 db web` |
| Pause the app and database | `docker compose stop` |
| Start again or apply `.env` changes | `docker compose up -d --wait` |
| Rebuild and start after pulling code changes | `docker compose up -d --build --wait` |
| Remove containers and keep the data volumes | `docker compose down` |

`docker-deploy.sh` and `deploy.sh` are Bash shortcuts for
`docker compose up -d --build --wait`. PowerShell users can run the Compose
command directly. Named volumes hold the database and Telegram session.
`docker compose down -v` removes Compose-managed volumes and their data.

### Use an existing Docker database

If you used the earlier standalone Docker launcher, take a full MySQL backup and
stop its `subscriber-web` and `subscriber-db` containers before starting Compose.
To reuse its `mysql_subscriber_data` volume, create `compose.override.yaml` next
to `compose.yaml` with these contents.

```yaml
volumes:
  mysql_data:
    external: true
    name: mysql_subscriber_data
```

Keep your original `DB_NAME`, `DB_USER`, `DB_PASSWORD`, and
`MYSQL_ROOT_PASSWORD` values. MySQL uses the users and passwords already stored
in the volume. Start Compose and verify your records before retiring the old
containers. Run only one MySQL container against that volume.

## Screenshots

Admin UI captures. Subscriber names/emails in list views are blurred or omitted.

| Login | Dashboard nav |
|---|---|
| ![Login](docs/images/01-login.png) | ![Dashboard nav](docs/images/02-dashboard-nav.png) |

| XUI menu | XUI Sync (auto login) |
|---|---|
| ![XUI dropdown](docs/images/03-xui-dropdown.png) | ![XUI Sync modal](docs/images/04-xui-sync-modal.png) |

| Test Service | Expired XUI |
|---|---|
| ![Test Service](docs/images/05-test-service-modal.png) | ![Expired XUI](docs/images/06-expired-xui-modal.png) |

| Subscribers menu | Email menu |
|---|---|
| ![Subscribers dropdown](docs/images/07-subscribers-dropdown.png) | ![Email dropdown](docs/images/08-email-dropdown.png) |

| Service menu | System menu |
|---|---|
| ![Service dropdown](docs/images/09-service-dropdown.png) | ![System dropdown](docs/images/10-system-dropdown.png) |

| Announcement Email | Restore DB |
|---|---|
| ![Announcement](docs/images/11-announcement-modal.png) | ![Restore DB](docs/images/12-restore-db-modal.png) |

| Activity Log | Bulk Extend |
|---|---|
| ![Activity Log](docs/images/13-activity-log-modal.png) | ![Bulk Extend](docs/images/14-bulk-extend-modal.png) |

| UserID Map | Notify Expiring |
|---|---|
| ![UserID Map](docs/images/15-userid-map-modal.png) | ![Notify Expiring](docs/images/16-notify-expiring-modal.png) |

## Features

- **Grouped dropdown nav** — admin menus: XUI / Subscribers / Email / Service / System; staff: Subscribers / Service
- **Subscriber CRUD** — add, edit, search, filter (all / active / expiring / expired)
- **Quick extend** — +1M / +3M / +1Y (local expiry date)
- **Bulk extend** — expired & expiring-this-month accounts, shared User ID aware
- **XUI Sync** — automatic reseller login to fetch/refresh `PHPSESSID`, credits, lines expiring in 7 days, Find Next Slot (manual cookie paste still available)
- **Expired XUI** — scan lines expired ~3+ months, Gmail deletion warnings (saved or one-time email), then disable or permanently delete lines in XUI (admin)
- **UserID Map** — allocation overview of shared accounts / connections
- **Notify Expiring** — per-subscriber and BCC renewal email helpers (Gmail)
- **Announcement Email** — draft/send to active or all subscribers (admin)
- **Welcome / onboarding email** — credentials + setup + optional PayPal links
- **Test Service** — 16:9 popup that signs into the webplayer and opens Live Sports
- **Telegram drawer** — live Hive support message monitor (Telethon; **disabled by default**, set `TELEGRAM_ENABLED=true` to turn on)
- **Revenue & Credits** — monthly revenue vs. XUI credit spend summary, active monthly run-rate estimate, hybrid auto-logging on extensions, manual ledger entries, and configurable plan/credit rates (admin)
- **Activity Log** — audited dashboard actions (1-year retention)
- **DB Backup** — download a `.sql` dump of the subscribers table
- **Restore DB** — upload a previous `.sql` backup and restore the subscribers table (admin; `fetch` POST)
- **System status** — live XUI panel + webplayer health strip (admin)

## Roles

| Capability | Staff | Admin |
|---|---|---|
| View / search / filter subscribers | ✓ | ✓ |
| Add / edit subscribers | ✓ | ✓ |
| Find Next Slot | ✓ | ✓ |
| UserID Map | ✓ | ✓ |
| Notify Expiring / Welcome / Email | ✓ | ✓ |
| Test Service | ✓ | ✓ |
| Telegram messages (read; if `TELEGRAM_ENABLED`) | ✓ | ✓ |
| XUI Sync (auto login / cookie) / credits / extend / bulk extend | | ✓ |
| Expired XUI scan / warn / disable / delete | | ✓ |
| Announcement Email | | ✓ |
| Delete subscriber | | ✓ |
| Activity Log / Backup DB / Restore DB / system status | | ✓ |
| Revenue & Credits summary / ledger / rates | | ✓ |
| Onboarding defaults / Telegram Setup (if enabled) | | ✓ |

Use `ADMIN_USER` and `ADMIN_PASSWORD_HASH` for an admin account. Set
`STAFF_USER` and `STAFF_PASSWORD_HASH` to add a limited staff account.

## Stack

- Python 3.11 / Flask
- MySQL 8.4 and Gunicorn in Docker Compose
- `xui_client.py` — HTTP client for the XUI One reseller panel
- Telethon — Telegram user-session monitor
- Tailwind via CDN (templates)

## Project layout

```
app.py                  # Flask routes, auth, XUI/Telegram/Test Service
xui_client.py           # XUI panel client (login, session, credits, extend, slots, disable/delete)
templates/
  login.html
  index.html            # Thin shell — includes partials below
  test_service.html     # Webplayer auto-login bridge
  partials/             # Dashboard chunks for smaller LLM/editor context
    header_nav.html
    subscribers_table.html
    modals/             # One file per modal (+ *_js.html where large)
tests/                  # pytest regression suite (mocked DB/XUI)
scripts/run-tests.sh    # pip install + pytest helper
docs/images/            # README screenshots
compose.yaml            # Web app, MySQL, health checks, and persistent volumes
docker-deploy.sh        # Bash shortcut for Docker Compose
deploy.sh               # Alias for docker-deploy.sh
Dockerfile              # Gunicorn web image
.dockerignore           # Limits what Docker can copy into the image
.env.example            # Template for local configuration
init.sql                # Fresh-DB bootstrap (subscribers/app_settings/event_logs/…)
requirements.txt
requirements-dev.txt    # pytest + runtime deps
.env                    # Secrets (gitignored)
```

## Environment

Use `.env.example` as the template and keep your `.env` private. Compose passes
the database root password to MySQL. The web app connects as `DB_USER`.

| Variable | Purpose |
|---|---|
| `MYSQL_ROOT_PASSWORD` | MySQL root password for fresh database initialization |
| `DB_PASSWORD` | MySQL application user password |
| `DB_USER`, `DB_NAME` | MySQL application user and database (default `subscriber` and `video_service`) |
| `APP_PORT` | Local dashboard port (default `5050`) |
| `TABLE_NAME` | Subscribers table name (default `subscribers`) |
| `ADMIN_USER`, `ADMIN_PASSWORD_HASH` | Dashboard administrator |
| `STAFF_USER`, `STAFF_PASSWORD_HASH` | Optional limited staff login |
| `XUI_URL`, `XUI_MEMBER_ID` | Reseller panel base URL and reseller member ID |
| `XUI_PHPSESSID` | Optional initial session cookie |
| `XUI_ENABLED` | Initial live renewal setting (default `false`). The dashboard saves subsequent changes |
| `XUI_USERNAME`, `XUI_PASSWORD` | Optional reseller login for automatic session refresh |
| `WEBPLAYER_URL` | Webplayer base URL |
| `TEST_SERVICE_USER`, `TEST_SERVICE_PASSWORD` | Dedicated webplayer test account |
| `TEST_SERVICE_LANDING_URL` | Page to open after Test Service signs in |
| `STALE_XUI_MONTHS`, `STALE_DELETE_NOTICE_DAYS` | Expired XUI thresholds (default 3 months and 14 days) |
| `RESTORE_MAX_BYTES` | Maximum backup upload size (default 20 MiB) |
| `TELEGRAM_ENABLED` | Enable the Telegram drawer (default `false`) |
| `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_CHAT_ID` | Optional Telegram account and chat configuration |

Use the setup command to generate a staff hash and place it in
`STAFF_PASSWORD_HASH` in single quotes. The older `ADMIN_PASSWORD` and
`STAFF_PASSWORD` settings are accepted for existing installations.

## Email setup

Before composing customer emails, replace the sample renewal text, Gmail account
selectors, and PayPal links with your own values. Set the welcome email links
under **Welcome & Setup Email → Configure Default Credentials, Portal URL & PayPal Plans**.

## Test Service

Set `WEBPLAYER_URL`, `TEST_SERVICE_USER`, and `TEST_SERVICE_PASSWORD` in `.env`,
then run `docker compose up -d --wait`. Use a dedicated webplayer test account.

1. Click **Test Service** in the dashboard (staff or admin).
2. Confirm or override username; leave password blank to use `TEST_SERVICE_PASSWORD`.
3. **Open Webplayer** launches a 16:9 popup, signs in with a **top-level** POST to
   `login.php` (iframe login breaks under third-party cookie blocking), then the
   opener navigates the popup to `TEST_SERVICE_LANDING_URL` (default Live Sports).

## XUI Sync

1. In `.env`, set `XUI_URL` to your verified reseller panel URL and set
   `XUI_MEMBER_ID` to your reseller member ID. If you use a different panel,
   verify the cookie domain, Origin header, and package IDs in `xui_client.py`
   before entering credentials. Some values are specific to the original panel.
2. Run `docker compose up -d --wait` to apply the new configuration.
3. Open **XUI → XUI Sync / Session**. Enter your reseller credentials and click
   **Sign in & Save Session**. The app saves the panel session cookie in MySQL.
4. If you want automatic sign-in after the cookie expires, supply
   `XUI_USERNAME` and `XUI_PASSWORD` in your private `.env` or select
   **Remember username/password**. The checkbox stores the username and
   password in app settings. Clear it for a one-time sign-in.
5. Enable live renewals in **XUI Sync / Session** when ready. **Bulk Extend**
   can update both the local records and XUI lines. **XUI → Expiring (7d)**
   extends XUI lines directly. These actions can spend reseller credits.
   The row-level **+1M / +3M / +1Y** buttons change local expiry dates.

An existing browser session can stay signed in. To supply a session manually,
use **XUI Sync / Session → Advanced → Save & Verify Cookie** with the
`PHPSESSID` from your configured panel.

## Expired XUI

Admin cleanup for XUI lines that have been expired for a long time. Requires an
active XUI session (Sign in under **XUI Sync** first).

**Scan**

1. Open **XUI → Expired XUI**.
2. Choose a threshold (`STALE_XUI_MONTHS`, default 3) and click **Scan XUI**.
3. Review each line, linked local subscribers, and any prior warning notice.
   Every row is selectable (including accounts with no local email).

**Warn (optional)**

4. **Email** opens Gmail when a local subscriber has a valid email.
5. **Enter email** (or bulk **Email Selected Users** when an address is missing)
   prompts for a **one-time email** used only for that warning — it is not saved
   to the subscriber record.
6. After compose opens, the account is marked notified and the suggested delete
   date (`STALE_DELETE_NOTICE_DAYS`, default 14) is stored in settings.

**Disable / delete**

7. Per-row or bulk **Disable Selected** / **Delete Selected**:
   - **Disable** — soft block via `api?action=line&sub=disable&user_id=…`. The
     line stays in XUI but cannot log in.
   - **Delete** — permanent remove via `api?action=line&sub=delete&user_id=…`.
     Cannot be undone. Successful deletes also clear that username from the
     local notice map.
8. Browser confirmations are required; results (success/fail per username) are
   shown after the run and written to the Activity Log.

Local subscriber rows are **not** deleted when an XUI line is disabled or removed.

## Backup / Restore

- **System → Backup DB** downloads a `.sql` dump of the subscribers table.
- **System → Restore DB** uploads a previous dump and replaces the table (admin only; destructive).
  Open the dashboard over HTTPS first if you use a proxy that redirects HTTP to HTTPS.

## Revenue & Credits

Admin-only financial tracking accessible from **System → Revenue & Credits** or the live summary pill in the status strip:

- **Monthly Summary** — side-by-side Revenue vs. Credit Spend bars, credits used, net profit, margin %, all-time totals, and an **Est. Monthly Run-Rate** calculated from active non-trial subscribers and unique active XUI lines. Click any month row to filter its transactions.
- **Transactions & Add Entry** — inspect auto-logged and manual entries, record one-off payments or credit purchases/spends (with subscriber auto-fill and plan rate calculation), or delete entries.
- **Rates & Settings** — configure currency (`CAD`/`USD`/`EUR`/`GBP`), cost per XUI credit, default `+1M` / `+3M` / `+1Y` prices for single vs. multi-connection accounts, and the **auto-log revenue** toggle.
- **Hybrid auto-logging**:
  - Quick extend (`+1M` / `+3M` / `+1Y`) logs revenue using default rates when auto-log is enabled.
  - **Bulk Extend** logs one `credit_spend` entry per extended XUI line (when XUI sync is on) and one `revenue` entry per selected paying subscriber (including shared accounts; uncheck **Log revenue** in the modal for free/comp extensions).
  - **Expiring (7d)** XUI extensions log `credit_spend` per extended line.

## Fresh database schema

The MySQL container runs `init.sql` in the configured `DB_NAME` when the database
volume is initialized. It creates these tables.

- `subscribers`
- `app_settings`
- `event_logs`
- `telegram_messages`
- `finance_ledger` (also auto-created on first use if upgrading an existing DB)

To apply `init.sql` manually, select the target database first. Use
**System → Restore DB** to transfer subscriber records from an app export.
A full MySQL backup includes settings, ledger entries, and activity logs.

## Optional Telegram monitor

Set `TELEGRAM_ENABLED=true`, `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, and
`TELEGRAM_CHAT_ID` in `.env`, then run `docker compose up -d --wait`. Authorize
your Telegram account once from the running container.

```powershell
docker compose exec web python -c "import os; from telethon.sync import TelegramClient; TelegramClient('/app/tg_session/iptv_monitor', int(os.environ['TELEGRAM_API_ID']), os.environ['TELEGRAM_API_HASH']).start().disconnect()"
```

Follow Telegram's sign-in prompts. The Docker `telegram_session` volume retains
the session file when the web container is replaced.

## Regression tests

Flask route/API regression suite (mocked DB + mocked XUI — no live MySQL/XUI required):

```bash
pip install -r requirements-dev.txt
pytest
```

Coverage in `tests/`:

- Auth / staff vs admin gates (backup, Expired XUI scan/disable/delete, system status)
- Dropdown nav visibility by role
- Test Service bridge (top-level login, no iframe auth)
- Expired XUI scan + mark-notified + disable/delete (fake `XUIClient`)
- XUI automated login / PHPSESSID refresh (HTTP mocked)
- Revenue & Credits ledger, monthly summary, rates, and extension auto-logging
- Date/email helpers

UI popups that need a real browser (Gmail compose, live webplayer cookie login) stay manual.

## Development notes

- Dashboard UI is split under `templates/partials/` so local models/editors can load smaller files; `index.html` only includes them.
- Login sessions last up to 7 days when “remember me” is checked.
- Activity log retains roughly one year of events.
- UI is a single-page dashboard (`templates/index.html`) with grouped dropdown nav and
  role-gated controls enforced in the template and on the server (`ADMIN_ONLY_ENDPOINTS`).
- Unauthenticated `GET /healthz` checks the database connection for the Docker health check.
- Use `docker compose up -d --wait` after editing `.env`.
- Empty `XUI_USERNAME` / `XUI_PASSWORD` still allows one-shot Sign in from the XUI Sync
  modal; automatic cookie refresh needs those env values (or a valid saved `PHPSESSID`).
- Prefer `./scripts/run-tests.sh` (or `pytest`) after auth, XUI, Test Service, or nav changes.
