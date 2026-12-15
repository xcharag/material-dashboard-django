# .claude/docs — Working notes for Claude

Condensed, code-verified reference for working in this repo. The long-form,
Spanish, user-facing documentation lives in `docs/` (built with MkDocs into
`site/`); these files are the short version, oriented to *editing code safely*.

| File | What it covers |
|---|---|
| [architecture.md](architecture.md) | The two-app system (Django web + EEG desktop), shared DB, stack, request flow |
| [features.md](features.md) | Every user-facing feature, mapped to URL → view → template |
| [data-model.md](data-model.md) | All models, fields that matter, relationships, derived properties |
| [roles-permissions.md](roles-permissions.md) | Staff / secretary / professional rules and where they are enforced |
| [ai-rag.md](ai-rag.md) | `/report/sessions/` OpenAI pipeline (Files, Vector Stores, Conversations, Responses) |
| [eeg-integration.md](eeg-integration.md) | How the desktop app writes `EEGSession`/`EEGReading` and how the web reads them |
| [gotchas.md](gotchas.md) | Non-obvious behaviour, template leftovers, known weak spots |

Project name used in the docs: **CereDB**. Language of UI and user docs: Spanish (`es-bo`).

Regenerate the functionality PDF: `venv/Scripts/python.exe .claude/docs/build_features_pdf.py docs/CereDB-Funcionalidades.pdf`
