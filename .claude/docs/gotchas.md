# Gotchas & known weak spots

Behaviour that surprises when editing:

- **GET `/consult/` mutates data:** past `pending` consultations become `no_show` on each load.
- **Opening a session mutates status:** `start_session` turns `pending` into `attended`.
- **Finance signal** (`apps/finance/signals.py`) runs on every `Consultation` save. It creates the
  `PaymentRequest` priced from `ClinicSettings` or the professional's own rate, and re-prices it on
  duration or professional changes only while unpaid. `Consultation.charge` is unused (not the source of truth).
- `ClinicSettings` is a singleton: always use `ClinicSettings.load()`, and `save()` forces pk=1.
- `PaymentRequest.status/amount_paid/balance` are properties that hit the DB; the finance
  dashboard and request list compute them in Python per row (N+1). Prefer
  `annotate(Sum('payments__amount'))` as done in `index`.
- Two room fields on Consultation: `consultorio_fk` (current) and `consultory` (legacy name
  string). Calendar queries fall back to the string.
- `Professional.specialty` (char) is legacy; use `specialties` (M2M).
- `PatientAIThread.model` DB default is still `gpt-4o-mini`; views migrate it at runtime.
- Template leftovers (Product, charts/dyn_dt/dyn_api, demo pages, AppSeed `cli/`, public
  sign-up) were removed in Dec 2026. `admin_material` is still installed for static files,
  template tags and the admin theme; do not re-include `admin_material.urls`.
- `base.html`: the sidebar backdrop must stay after `<main>` (theme uses `.sidenav + .main-content`).
- Template `{{ some_json }}` inside `<script>` is HTML-escaped: use `|safe` for server-built JSON or `json_script`.
- The responsive test server runs with `--noreload`, so templates are cached: restart it after template edits.
- `username_recovery` lists usernames on screen for any email typed (account enumeration).
- `eeg_stats` is not role-scoped.
- No Python unit tests. Validate with `venv/Scripts/python.exe manage.py check` and `npm run test:responsive`.
- `docs/` (Spanish, MkDocs) is the user-facing doc set; `site/` is its generated output —
  regenerate with `mkdocs build` rather than editing `site/` by hand.
