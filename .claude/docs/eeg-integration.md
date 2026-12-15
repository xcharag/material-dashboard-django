# EEG integration (desktop app ↔ web)

Desktop repo: `EEGDesktopApp` (also a working directory in some sessions). Layers:
`presentation/api.py` (pywebview bridge) → `application/session_manager.py` →
`domain/predictor.py`, `domain/feature_extractor.py` → `infrastructure/eeg_connector.py`,
`infrastructure/db_client.py`; `common/observer.py`.

## Write path (desktop, raw SQL via psycopg2)
- start: `INSERT INTO pages_eegsession (...) RETURNING id`
- each reading (~5/s, queued, single worker thread): `INSERT INTO pages_eegreading`
- stop: `UPDATE pages_eegsession SET ended_at, dominant_emotion` (most common label);
  also a JSON backup in `data/sessions/`.
- Patient selector reads `pages_patient`.

## Emotion model
Conv1D CNN (3×[Conv1D 64 → MaxPool → SpatialDropout 0.3] → Flatten → Dense 64 → Dense 3
softmax), input 2548 features, StandardScaler persisted. 97.66 % test accuracy on the
Muse-based Kaggle dataset; on Neurosky (1 channel) predictions are flagged `estimated`.
A heuristic predictor (alpha+beta vs delta+theta ratio + eSense) is used while TensorFlow loads.

## Read path (web)
`eeg_stats` view aggregates with the ORM (`Avg` per session, last 20) and renders ApexCharts
in `pages/eeg_stats.html`. Installer download from `media/downloads/EEGMonitor_Setup.zip`.

**Contract:** do not rename these tables/columns without updating `db_client.py` in the
desktop repo.
