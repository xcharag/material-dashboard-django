# Architecture

## Two applications, one database

```
Browser ──► Django 4.2 web app (this repo) ──┐
                                             ├──► PostgreSQL "ceredb"  (SQLite fallback locally)
EEG desktop app (../../EEGDesktopApp) ───────┘
   pywebview + TensorFlow, writes via psycopg2 raw SQL
Django ──► OpenAI API (Files, Vector Stores, Conversations, Responses) — only from /report/sessions/
```

- The **desktop app** (separate repo `EEGDesktopApp`) reads a Neurosky MindWave Mobile 2
  over Bluetooth serial (ThinkGear protocol, 57600 baud), extracts a 2548-feature vector,
  classifies emotion with a Conv1D CNN (POSITIVE / NEUTRAL / NEGATIVE, 97.66 % test acc on
  the Kaggle "EEG Brainwave: Feeling Emotions" dataset) and inserts rows directly into
  `pages_eegsession` / `pages_eegreading`.
- **Consequence:** renaming `EEGSession`, `EEGReading`, `Patient`, their fields, or the
  `pages` app label breaks the desktop app. Treat those tables as a shared contract.

## Django apps

| App | Role | Notes |
|---|---|---|
| `apps.pages` | Core domain: patients, professionals, consultations, notes, attachments, availability, calendar, profile, AI chat, EEG stats, auth | `views.py` is ~2200 lines of function-based views |
| `apps.finance` | `PaymentRequest` (1:1 with Consultation) + `Payment` | `signals.py` auto-creates a request on consultation save |
| `admin_material` + `jazzmin` | Admin theme; `admin_material` also ships the Material Dashboard static files and template tags | Its URLs (demo pages, public sign-up) are deliberately **not** included |

Config: `config/settings.py` (env via python-dotenv; DB is PostgreSQL only if
`DB_ENGINE`, `DB_NAME`, `DB_USERNAME` are all set and `SQLITE_PATH` is not; otherwise SQLite at
`SQLITE_PATH` or `db.sqlite3`).
Locale `es-bo`, TZ `America/La_Paz`, currency default `BOB`.

## Stack

Django 4.2.9 · Bootstrap 5 / Material Dashboard (Creative Tim) · ApexCharts · FullCalendar
(calendar events API) · `openai>=1.47` · `xhtml2pdf` + `Markdown` (PDF export) · WhiteNoise ·
Gunicorn. Playwright (Node) for the responsive test suite.

## Code organisation inside `apps/pages`

- `views.py` — all views; private helpers prefixed `_` near line 1636
  (`_get_professional`, `_is_secretary`, `_build_patient_context`, `_openai_client`,
  `_ensure_patient_vector_store`, …).
- `utils/availability.py` — `generate_slots()` (free-slot calculation).
- `forms.py` — ModelForms for notes, attachments, profile, contacts, exceptions, login.
- `management/commands/` — `clear_consultations`, `seed_availability`.
- `context_processors.py`, `templatetags/path_extras.py`.

Templates: `templates/pages/*.html` (+ `templates/pages/finance/`), layouts in
`templates/layouts/`, sidebar in `templates/includes/sidebar.html`.
