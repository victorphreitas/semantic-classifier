# Architecture & Source of Truth

**Project:** Semantic AI Categorization & Insights Platform (MVP)
**Last Updated:** Phase 2 Complete
**Purpose:** This document is the definitive reference for all phases of development. It prevents context drift and hallucination by codifying every structural decision. When in doubt, consult this file first.

---

## 1. Current System State

### Frontend — `frontend/` ✅ Phase 1 Complete

| Item | Detail |
|------|--------|
| Build tool | Vite 8 (`npm create vite@latest . -- --template react`) |
| UI framework | React 18 |
| Styling | Tailwind CSS **v4** via `@tailwindcss/vite` plugin (NOT PostCSS) |
| Charts | Recharts |
| HTTP client | axios |
| Icons | lucide-react |
| Config note | `tailwind.config.js` is a non-functional stub. v4 config is CSS-based via `@import "tailwindcss"` in `src/index.css`. |
| Build status | `npm run build` passes clean — 0 errors, 0 warnings |

**Scaffolded component files (boilerplate only — no logic yet):**

```
frontend/src/
  App.jsx                        # Root — view-state machine (upload | loading | dashboard)
  index.css                      # Tailwind v4 import + base styles
  components/
    UploadZone.jsx               # Drag-and-drop file upload (.xlsx / .csv)
    KPICards.jsx                 # KPI row: Total Records, Automation Rate, Exceptions
    Charts.jsx                   # BarChart (top 10 categories) + PieChart donut (confidence)
    DataTable.jsx                # Table: Original Text | AI Categorization | Confidence badge
```

### Backend — `backend/` ✅ Phase 2 Complete

```
backend/
  core_engine.py                 # ⚠️ THE BRAIN — SEE SECTION 2. DO NOT MODIFY ML LOGIC.
  main.py                        # FastAPI app — lifespan startup, CORS, endpoints
  api_service.py                 # Engine wrapper — init_ml_engine(), process_file_in_memory()
  requirements.txt               # Python dependencies
  venv/                          # Project virtualenv (API layer; ML packages via PYTHONPATH)
  data/
    Base Analitica - Janeiro.24 a Setembro.25.xlsx   # ✅ In place — 185,440 training records
  all-MiniLM-L6-v2/             # ✅ In place — loaded offline at startup
  model_cache_semantic/          # Auto-generated after first cold boot (speeds up restart)
  temp/                          # Processed .xlsx files keyed by UUID token
    .gitignore                   # Ignores all files — temp outputs never committed
```

### Backend — How to Start

```bash
cd backend

# First time only — build the project venv (API layer only)
python3 -m venv venv
source venv/bin/activate
pip install fastapi==0.115.6 "uvicorn[standard]==0.32.1" python-multipart==0.0.19

# Run — PYTHONPATH points at your existing ML venv's site-packages
PYTHONPATH="/path/to/ml-venv/lib/python3.12/site-packages" \
  uvicorn main:app --host 127.0.0.1 --port 8000
```

> **Cold-start warning (first run only):** On the first boot with no cache, the engine
> must vectorise 185,440 training records (~43 min on CPU at 1.12 batches/s).
> After that, `model_cache_semantic/cache_data.joblib` is written and all subsequent
> starts load from cache in seconds. Never delete the cache folder between restarts.

---

## 2. The "Brain" Protocol — STRICT NO-TOUCH POLICY

> **This section is non-negotiable. Read before touching any backend code.**

The file `backend/core_engine.py` contains a pre-existing, validated ML pipeline. The following classes and methods are **completely off-limits** for logic changes:

| Component | Status |
|-----------|--------|
| `SemanticPreprocessor` | 🔒 NO-TOUCH |
| `SemanticEngine` (model loading, `encode()`) | 🔒 NO-TOUCH |
| `ComplaintClassifier.__init__()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.load_training_data()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.build_index()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.save_cache()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.load_cache()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.classify_batch()` | 🔒 NO-TOUCH |
| `ComplaintClassifier.add_to_base_batch()` | 🔒 NO-TOUCH |
| FAISS indexing logic | 🔒 NO-TOUCH |
| Pandas dataframe manipulations | 🔒 NO-TOUCH |
| `sentence-transformers` embedding calls | 🔒 NO-TOUCH |

**What IS permitted in Phase 2:**
- Writing a NEW, thin function in `main.py` (or as an addition to `core_engine.py`) that calls `classify_batch()` with a file received from FastAPI — without triggering the write-back behavior.
- Adapting `processar_classificacao()` as a **reference only** — it must NOT be called by the API directly because it writes back to `BASE_APRENDIZADO_FILE` (lines 659–696 in core_engine.py), which violates the stateless constraint.

**Helper modules:** `exceptions.py`, `validators.py`, and `model_manager.py` do NOT exist. The fallback stubs inside `core_engine.py` (lines 18–57) handle all error types. Do not create these files — use the stubs as-is to keep the MVP lean.

---

## 3. Data & Column Contract

### Training File
- **Path:** `backend/data/Base Analitica - Janeiro.24 a Setembro.25.xlsx`
- **Must contain columns:** `observacao`, `Detalhamento`
- **Loaded once at server startup** into the FAISS index (or from cache if valid)

### Uploaded "Pending" File (per API request)
- **Accepted formats:** `.xlsx`, `.csv`
- **Required column:** `observacao` (exact match, case-sensitive)
- **Missing column behavior:** Return HTTP 400 immediately with body:
  ```json
  { "error": "Missing required column: 'observacao'" }
  ```

### Output Columns Added by Classification
| Column Name | Description |
|-------------|-------------|
| `Classificação Sugerida` | AI-assigned category |
| `Score Semantico` | Float 0.0–1.0 cosine similarity |
| `Observação de Referência (Match)` | Matched text from training base |

### Confidence Thresholds (for UI badges and KPIs)
| Level | Score Range | UI Color |
|-------|-------------|----------|
| High | ≥ 0.80 | Green |
| Medium | 0.70 – 0.79 | Yellow |
| Low | < 0.70 (caught as "BAIXA CONFIANÇA - REVISAR") | Red |

> **Automation Rate KPI** = % of records with Score ≥ 0.80
> **Exceptions KPI** = % of records with score < 0.70

---

## 4. AI Model — Offline-Only Policy

- **Model:** `all-MiniLM-L6-v2`
- **Required location:** `backend/all-MiniLM-L6-v2/` (local folder)
- **Policy:** The model MUST be loaded from local disk at runtime. No live HuggingFace downloads during API requests.
- **One-time setup:** If the folder does not exist, a setup script (`backend/download_model.py`) may be run ONCE to download and persist the model locally. This script is a dev/setup tool only — not part of the API runtime.
- **Current state:** Folder absent. Must be created before Phase 2 testing.

---

## 5. API Contract

**Base URL (localhost):** `http://localhost:8000`

### `POST /api/analyze`
- **Input:** Multipart form data — field name `file`, accepts `.xlsx` or `.csv`
- **Process:** Validate column → classify via `classify_batch()` → compute stats → write output to `/tmp/{token}.xlsx` → return JSON
- **Response:**
  ```json
  {
    "total_records": 1000,
    "automation_rate": 0.87,
    "exception_rate": 0.05,
    "top_categories": [{"category": "...", "count": 120}, ...],
    "confidence_distribution": {"high": 870, "medium": 80, "low": 50},
    "download_token": "uuid4-string",
    "preview": [ { "text": "...", "category": "...", "score": 0.91 }, ... ]
  }
  ```

### `GET /api/download/{token}`
- **Input:** UUID token from `/api/analyze` response
- **Returns:** `.xlsx` file download (`_CLASSIFICADO.xlsx`)
- **Token storage:** In-memory dict on the FastAPI process (no DB)
- **TTL:** Files stored in `/tmp/` — no active cleanup for MVP (acceptable for localhost demo)

---

## 6. CORS Configuration

```python
allow_origins = ["http://localhost:5173"]  # Vite dev server
allow_methods = ["GET", "POST"]
allow_headers = ["*"]
```

> Localhost-only for MVP. Update before any production/hosted deployment.

---

## 7. Phase Status Tracker

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Frontend init, Tailwind config, component scaffold | ✅ 100% Complete |
| Phase 2 | FastAPI setup, backend scaffolding, API endpoints | ✅ 100% Complete |
| Phase 3 | React component logic, API integration, full UI | ✅ 100% Complete |
| Phase 4 | End-to-end testing, polish, download flow | ✅ 100% Complete |
