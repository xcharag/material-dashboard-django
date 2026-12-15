# AI clinical reports (RAG over OpenAI)

Views: `report_sessions`, `report_sessions_chat`, `report_sessions_reupload`,
`report_sessions_pdf` in `apps/pages/views.py` (~line 1636–2110). Long-form explanation:
`docs/06-ia-analisis-pacientes.md` and `docs/chat_pacientes_tecnico.md`.

## Flow
1. Professional selects a patient (secretaries are rejected).
2. `PatientAIThread` get_or_create for (professional, patient). Empty/legacy model
   (`gpt-4o-mini`, `gpt-5`) is rewritten to `gpt-5-mini`.
3. **Dirty check:** compare counts of consultations/notes/attachments and last consultation
   with the thread's `context_*` fields. If unchanged and no `force=1`, reuse the stored summary.
4. Otherwise: `_build_patient_context()` serialises the record to text →
   `_ensure_openai_file()` uploads attachments (persists `openai_file_id`) →
   `_ensure_patient_vector_store()` (re)creates the patient's Vector Store (expires 90 days
   after last activity; old store deleted) → new Conversation → Responses API call with the
   `file_search` tool and `reasoning={"effort": "low"}` produces the structured summary, saved
   as `PatientAIMessage(is_summary=True)`.
5. Chat turns continue the same `openai_conversation_id` with `file_search`; each turn is
   also saved locally in `PatientAIMessage` (UI + PDF read from the local copy).
6. PDF: summary Markdown → HTML (`markdown`) → `xhtml2pdf` with
   `pages/report_sessions_pdf.html`.

## Reset AI state for a patient
```python
from apps.pages.models import PatientAIThread, PatientAIMessage
PatientAIMessage.objects.filter(thread__patient_id=<id>).delete()
PatientAIThread.objects.filter(patient_id=<id>).update(openai_conversation_id='', openai_vector_store_id='', context='')
```

Requires `OPENAI_API_KEY`. Clinical data is sent to OpenAI — relevant for privacy discussion.
