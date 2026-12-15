# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**CereDB**: a Django 4.2 clinical management system for mental-health professionals in Bolivia (thesis project), built on Material Dashboard 5 (Bootstrap 5). It covers patients, professionals, appointments, a consulting-room calendar, session notes and attachments, finance, AI clinical reports (RAG over OpenAI) and EEG emotion statistics.

It is **one of two apps that share a single PostgreSQL database** (`ceredb`). The sibling repo `EEGDesktopApp` (pywebview + TensorFlow) reads a Neurosky EEG headset, classifies emotions with a Conv1D CNN and writes **raw SQL** into `pages_eegsession` / `pages_eegreading` / reads `pages_patient`. Renaming those models, fields or the `pages` app label breaks the desktop app.

## Detailed notes — read these first

`.claude/docs/` holds condensed, code-verified notes for this repo:
- `architecture.md`: apps, stack, the two-app/shared-DB design
- `features.md`: every feature mapped to URL → view → template
- `data-model.md`: models, relationships, derived properties
- `roles-permissions.md`: admin / secretary / professional rules
- `ai-rag.md`: the OpenAI RAG pipeline
- `eeg-integration.md`: the desktop ↔ web contract
- `gotchas.md`: side-effecting GETs, signals, legacy fields, template leftovers

`docs/` is the long-form Spanish documentation (MkDocs, `mkdocs.yml`); `site/` is its generated build output, so do not edit it by hand.

## Common Commands

```bash
# Development server
python manage.py runserver

# Database
python manage.py migrate
python manage.py makemigrations

# Static files (production)
python manage.py collectstatic --no-input

# Admin user
python manage.py createsuperuser

# Django shell
python manage.py shell

# Docker (with Nginx reverse proxy on port 5085)
docker-compose up --build
```

Unit tests (pricing, availability, booking views) run on in-memory SQLite. `settings.py` forces that whenever the command is `test`. `apps/` is a namespace package, so pass module labels:

```bash
venv/Scripts/python.exe manage.py test apps.finance.tests apps.pages.tests
venv/Scripts/python.exe manage.py check
```

**Responsive UI test suite (Playwright)** in `tests/responsive/`:

```bash
npm install && npx playwright install chromium   # once
npm run test:responsive                          # all pages × 3 roles × phone/tablet/desktop
npm run test:responsive:report                   # HTML report with a screenshot of every page
```

`tests/responsive/start-server.mjs` runs migrate, then `seed_demo`, then `runserver` on port 8765, against a throwaway SQLite file in the OS temp folder. Keep it out of the repo: inside the repo, SQLite commits hung while Playwright was running. Setting `SQLITE_PATH` makes `settings.py` ignore `DB_ENGINE`, so the suite never touches the real database. `seed_demo` also refuses to run on anything other than SQLite. The tests fail on HTTP errors, horizontal overflow, uncaught JS errors, and the sidebar overlapping content. They also check the mobile drawer, POST logout, and that the removed demo routes return 404. The server runs with `--noreload`, so Django's cached template loader does not see template edits: restart the server (or let Playwright start a fresh one) after changing templates.

```bash
# Documentation site (docs/ -> site/)
mkdocs serve
mkdocs build
```

## Environment Setup

Copy `env.sample` to `.env` and fill in:

```
DEBUG=True
SECRET_KEY=<generate with get_random_secret_key()>
OPENAI_API_KEY=sk-...
# Database defaults to SQLite if DB_ENGINE is not set
DB_ENGINE=postgresql
DB_HOST=...
DB_NAME=...
DB_USERNAME=...
DB_PASS=...
DB_PORT=5432
# Email for password reset
EMAIL_HOST=smtp.gmail.com
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
```

## Architecture

### Django Apps

| App | Purpose |
|-----|---------|
| `apps.pages` | Core: patients, professionals, consultations, sessions, calendar, profile, AI reports, EEG stats, auth |
| `apps.finance` | Payment requests and individual payment transactions. `signals.py` keeps one `PaymentRequest` per consultation, priced by `pricing.py` |

Config lives in `config/` (settings.py, urls.py, wsgi.py). All app views are function-based. `apps/pages/views.py` (~2200 lines) holds almost everything, with private helpers (`_get_professional`, `_is_secretary`, the OpenAI helpers) starting around line 1636. Slot calculation lives in `apps/pages/utils/availability.py`.

### Roles

Access is enforced inside views, not through Django permission groups:
- `is_staff`: admin, sees everything.
- `Professional.role == 'secretary'`: treated as admin for the dashboard, appointments, calendar and finance. Blocked from the session workspace, patient history and AI reports. Can see EEG statistics.
- psychologist or psychiatrist: sees only their own patients and consultations.

For a new view, add `@login_required`, scope querysets by professional, and decide explicitly whether secretaries get access.

### Key Model Relationships

```
Professional --< Patient (optional assignment)
Professional >--< Specialty (ManyToMany)
Patient --< Consultation >-- Professional
Consultation --< ConsultationNote
Consultation --< ConsultationAttachment (stores openai_file_id)
Professional >-- PatientAIThread >-- PatientAIMessage
Patient >-- PatientAIThread
Consultation -- PaymentRequest (1:1) --< Payment
Consultation >-- Consultorio (consultorio_fk; legacy char field `consultory` still used as fallback)
Professional --< WeeklyAvailability / AvailabilityException / ProfessionalContact / ProfessionalMedia
Patient --< EEGSession --< EEGReading   (written by EEGDesktopApp)
```

**Pricing:** `ClinicSettings` (singleton, `ClinicSettings.load()`) holds the clinic price per 30 min (default 250 BOB), edited in Parámetros. `Professional.price_per_30min` is an optional override, edited on the professional's edit page. The price is rate × minutes ÷ 30 (`apps/finance/pricing.py`). The signal recalculates `expected_amount` when duration or professional changes, and only while the request has no payments (`Consultation.pricing_changed()` compares against the values loaded from the DB).

**Appointment times:** forms send `time` (start) and `end_time`, and the server derives `duration` in `_appointment_minutes`. Lengths are 15 min to 8 h on a 15-minute grid (`apps/pages/utils/availability.py` constants). `_schedule_conflict` rejects overlaps with the same professional or room; cancelled appointments don't block. `static/js/appointment-time.js` drives the start/end pickers and the live price. It uses `/api/available-slots/?duration=15&step=15[&exclude=<id>]`, which also returns `free_ranges` and `rate`.

Consultation status lifecycle: `pending` → `attended` (when the session workspace is first opened) → `completed` (end-session). There are also `no_show` (set automatically when `/consult/` is loaded and the slot is in the past) and `cancelled`. `PaymentRequest.status` (pending/partial/paid) is a computed property and is never stored.

**PatientAIThread** is central to the AI feature: it holds one `openai_conversation_id` (Responses API) and one `openai_vector_store_id` (RAG) per professional–patient pair.

### AI Integration (OpenAI)

The `/report/sessions/` flow:
1. Professional selects a patient → system builds clinical context from consultations, notes, and attachments.
2. A `PatientAIThread` is created or reused (stores `openai_conversation_id` + `openai_vector_store_id`).
3. Attachments are uploaded via the Files API; their `openai_file_id` is persisted on `ConsultationAttachment`.
4. Chat uses the OpenAI Responses API with server-side conversation history; messages are also persisted locally in `PatientAIMessage`.
5. PDF export available via xhtml2pdf.

**Model default:** `gpt-5-mini` with `reasoning={"effort": "low"}` (views migrate legacy `gpt-4o-mini`/`gpt-5` threads automatically). Both `openai` (>=1.47.0) and `anthropic` (0.34.2) SDKs are installed, but only OpenAI is active in views.

To reset AI state for a patient:
```python
from apps.pages.models import PatientAIThread, PatientAIMessage
PatientAIMessage.objects.filter(thread__patient_id=<id>).delete()
PatientAIThread.objects.filter(patient_id=<id>).update(openai_conversation_id='', openai_vector_store_id='', context='')
```

### URL Structure

Main namespaces in `apps/pages/urls.py`:
- `/` — Dashboard
- `/patients/`, `/professionals/`, `/consult/` — CRUD management
- `/start-session/<id>/`, `/end-session/<id>/` — Session workspace
- `/mis-pacientes/` — Professional's own patient list and history
- `/report/sessions/` — AI report generator + chat + PDF
- `/patients/<id>/history-manager/`: notes and attachments from attended sessions
- `/parameters/`, `/config/consultorios/`: specialties and consulting rooms (staff)
- `/config/consultorios/calendario/`: room calendar (day/week/month, 07:00–21:00, 30-min rows)
- `/profile/`: user profile (info, specialties, weekly schedule, exceptions, contacts, media, password)
- `/report/eeg/`: EEG statistics (ApexCharts) and the desktop installer download
- `/finance/`, `/finance/requests/`, `/finance/payments/`: finance (staff or secretary)
- `/api/available-slots/`, `/api/calendar/events/`, `/consult/{edit,cancel,delete,update-time}/<id>/`: JSON APIs

### Frontend

- Bootstrap 5 via Material Dashboard (Creative Tim) + Jazzmin for Django admin
- Custom JS/CSS in `static/`: `custom-combo.js`, `page-loader.js`, `toasts.js`
- `package.json` exists only for the Playwright suite; there is no front-end build step. Theme CSS and JS come pre-built from the `admin_material` package's static files.
- `templates/includes/head.html` and `scripts.html` override the `admin_material` versions, and `base.html` owns the `<title>` block. `admin_material` stays in `INSTALLED_APPS` for its static files, template tags and admin theme, but its URLs are **not** included.
- Global styling lives in `static/css/app.css` (design tokens, sidebar/topbar, mobile fixes). `static/js/app.js` handles the mobile drawer (`#sidenavOpen`/`#sidenavClose`/backdrop) and wraps unwrapped tables in `.table-responsive`.
- Keep `#sidenavBackdrop` **after** `<main>` in `base.html`: the theme offsets content with `.sidenav + .main-content`.
- Sidebar links use `{% include "includes/nav_link.html" with seg=… url_name=… icon=… label=… %}`. Logout is `POST /accounts/logout/` (forms in the sidebar and user menu).
- Auth pages extend `layouts/auth_card.html` and render fields with `includes/auth_field.html`.
- Templates in `templates/pages/` (finance under `templates/pages/finance/`), layouts in `templates/layouts/`, menu in `templates/includes/sidebar.html`.
- Language: Spanish (locale `es-bo`, timezone `America/La_Paz`)

### Management Commands

- `python manage.py clear_consultations` — Clear consultation data
- `python manage.py seed_availability` — Populate weekly availability schedules
- `python manage.py seed_demo [--fixtures-out file.json]` — Demo data for the test suite (SQLite only)

### Deployment

- `build.sh` — Runs pip install, collectstatic, migrate (used by Render)
- `render.yaml` — Render.com config (gunicorn, DEBUG=False, WEB_CONCURRENCY=4)
- `docker-compose.yml` — Django + Nginx on port 5085
- `gunicorn-cfg.py` — Binds 0.0.0.0:5005, 1 worker
