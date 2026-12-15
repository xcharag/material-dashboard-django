# Roles & permissions

There is no Django Group/permission setup; access is decided in each view.

| Actor | How detected | Can |
|---|---|---|
| **Admin** | `user.is_staff` | Everything; sees all patients/consultations |
| **Secretary** | `Professional.role == 'secretary'` (`_is_secretary()`) | Treated as admin for dashboard, consultations, calendar, finance; **blocked** from session workspace, patient history, AI reports, `my_patients` (redirected) |
| **Professional** (psychologist/psychiatrist) | Has a `Professional` linked to the user | Only own patients/consultations; own notes/attachments; AI chat on own patients |

Enforcement helpers:
- `apps/pages/views.py`: `is_admin` (+ `@user_passes_test`) for professionals/parameters;
  `staff_required` decorator (staff or secretary) for consultorios config;
  `_is_secretary`, `_get_professional` inside views.
- `apps/finance/views.py`: its own `_is_secretary` + `staff_required`.
- AI views also check the thread belongs to the current professional.

When adding a view: decorate with `@login_required`, then scope querysets by
`professional` unless staff, and decide explicitly whether secretaries are allowed.
Note `eeg_stats` only requires login: every role, secretaries included, sees all patients' EEG data, and the link is in everyone's sidebar.
