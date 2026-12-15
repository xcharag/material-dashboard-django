# Data model

`apps/pages/models.py` and `apps/finance/models.py`.

```
User 1──1 Professional >──< Specialty
Professional 1──< Patient (optional, SET_NULL)
Patient 1──< Consultation >──1 Professional
Consultation >──1 Consultorio (consultorio_fk, SET_NULL) + legacy char field `consultory`
Consultation 1──< ConsultationNote        (created_by → User)
Consultation 1──< ConsultationAttachment  (uploaded_by → User, openai_file_id)
Consultation 1──1 PaymentRequest 1──< Payment (created_by → User)
Professional 1──< ProfessionalContact | WeeklyAvailability (unique per weekday)
             | AvailabilityException (unique per date) | ProfessionalMedia
(Professional, Patient) 1──1 PatientAIThread 1──< PatientAIMessage
Patient 1──< EEGSession 1──< EEGReading
```

## Key fields

- **Patient**: names, email, phone, DOB, address, `professional`, `color` (#RRGGBB).
- **Professional**: `role` ∈ psychologist/psychiatrist/secretary, `specialty` (legacy char,
  kept for migration) + `specialties` (M2M), extended profile (photo, bio, gender, ID type
  ci/passport/ci_extranjero, license, education, years_experience, languages).
- **Consultation**: date, time, `duration` (min, default 60), `charge` (default 0, real money
  lives in finance), `status` ∈ pending/attended/completed/no_show/cancelled.
- **ConsultationAttachment**: `file_type` ∈ notas/examenes/resultados/documentos;
  `display_name` defaults to file basename on save.
- **PatientAIThread**: `context`, `model` (DB default `gpt-4o-mini`, runtime migrates to
  `gpt-5-mini`), `openai_conversation_id`, `openai_vector_store_id`, dirty-check counters
  `context_consult_count/note_count/attachment_count`, `context_last_consultation`.
- **PatientAIMessage**: role system/user/assistant, `is_summary` (the summary used by PDF).
- **EEGSession**: patient, operator_name, started_at, ended_at, `dominant_emotion`
  (POSITIVE/NEUTRAL/NEGATIVE/''), properties `duration_seconds`, `duration_display`.
- **EEGReading**: timestamp, attention, meditation (0–100), delta…gamma floats,
  `emotion_label`, `emotion_confidence`.
- **PaymentRequest**: `expected_amount`, `currency` (BOB); properties `amount_paid`,
  `balance`, `status` (pending/partial/paid) — computed, each a DB query.
- **Payment**: amount, method cash/card/qr, reference, paid_at.
