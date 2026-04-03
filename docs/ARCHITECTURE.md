# Semantic AI Insights — System Architecture

**Project:** Semantic AI Categorization & Insights Platform  
**Version:** 1.0.0 — Production MVP  
**Status:** ✅ All 5 Phases Complete  
**Last Updated:** Phase 5 — Hybrid Cognitive Architecture

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [The Core Engine — Local ML](#2-the-core-engine--local-ml)
3. [The Business Logic Layer](#3-the-business-logic-layer)
4. [The Generative Multi-Agent Layer](#4-the-generative-multi-agent-layer)
5. [The Frontend Presentation Layer](#5-the-frontend-presentation-layer)
6. [API Contract Reference](#6-api-contract-reference)
7. [Security & Environment Setup](#7-security--environment-setup)
8. [Operational Runbook](#8-operational-runbook)
9. [Phase Status Tracker](#9-phase-status-tracker)

---

## 1. Executive Summary

This platform implements a **Hybrid Cognitive Architecture** — a two-tier AI system that pairs two fundamentally different intelligence paradigms, each deployed for the job it is best suited for.

```
┌──────────────────────────────────────────────────────────────────────────┐
│                       HYBRID COGNITIVE ARCHITECTURE                      │
│                                                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │             TIER 1 — LOCAL DETERMINISTIC ML ENGINE               │    │
│  │                                                                   │    │
│  │  sentence-transformers · all-MiniLM-L6-v2 · FAISS IndexFlatIP   │    │
│  │  185,440 training vectors · 384-dim embeddings · CPU-only        │    │
│  │  Fully offline · Zero variable cost · Privacy-compliant          │    │
│  │                                                                   │    │
│  │  Job: High-volume, deterministic complaint classification         │    │
│  │       Raw text → Structured category + confidence score          │    │
│  └───────────────────────────┬─────────────────────────────────────┘    │
│                               │                                          │
│               Structured JSON summary (totals, tiers, top categories)   │
│               Raw PII never leaves the local machine                     │
│                               │                                          │
│                               ▼                                          │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │             TIER 2 — CLOUD GENERATIVE LLM LAYER                  │    │
│  │                                                                   │    │
│  │  OpenAI GPT-4o-mini · JSON mode enforced · python-dotenv auth   │    │
│  │  Multi-agent system prompt · 3 C-suite executive personas        │    │
│  │                                                                   │    │
│  │  Job: Lightweight prescriptive analytics                         │    │
│  │       Structured summary → Cross-functional executive directives  │    │
│  └─────────────────────────────────────────────────────────────────┘    │
│                                                                          │
└──────────────────────────────────────────────────────────────────────────┘
```

### Why This Architecture Beats a Single-Model Approach

| Concern | Tier 1 — Local ML | Tier 2 — Cloud LLM |
|---------|-------------------|---------------------|
| Data volume | 1,000s of rows per request | ~200-token summary only |
| Latency | Sub-second per batch | 1–3 s (on-demand, acceptable) |
| Cost | Zero — CPU, fully offline | Minimal — tiny prompt, mini model |
| Privacy | Raw complaint text never leaves machine | Only aggregated stats sent externally |
| Determinism | Required for audit trail & reproducibility | Not required — generative insight is the point |
| Hallucination risk | Zero — cosine similarity match against known labels | Acceptable — directional strategy, not factual claims |

---

## 2. The Core Engine — Local ML

**File:** `backend/core_engine.py` — **STRICT NO-TOUCH POLICY. DO NOT MODIFY.**

### 2.1 Model

| Attribute | Value |
|-----------|-------|
| Architecture | `sentence-transformers/all-MiniLM-L6-v2` |
| Embedding dimension | **384** |
| Loading policy | **Offline only** — loaded from `backend/all-MiniLM-L6-v2/` at startup |
| Live downloads | **Prohibited** — no HuggingFace requests during API runtime |
| Normalization | `normalize_embeddings=True` — enables cosine similarity via inner product |

The model is loaded lazily by `SemanticEngine.load_model()` on first use and held in memory for the lifetime of the process.

### 2.2 Training Knowledge Base

| Attribute | Value |
|-----------|-------|
| File | `backend/data/Base Analitica - Janeiro.24 a Setembro.25.xlsx` |
| Records | **185,440** labeled complaint examples |
| Required columns | `observacao` (complaint text), `Detalhamento` (category label) |
| Load behavior | Read once at startup; duplicates and nulls dropped before vectorization |

### 2.3 Vector Index

The classifier uses **FAISS `IndexFlatIP`** (exact inner-product search) over the full training corpus. Because embeddings are L2-normalized, inner product is equivalent to cosine similarity.

```
query text
    → SemanticPreprocessor.clean()    # strip, whitespace-normalize
    → SemanticEngine.encode()         # 384-dim embedding, normalized
    → faiss_index.search(query, k=1)  # top-1 nearest neighbor
    → cosine score + matched training row
```

**Similarity threshold:** `SIMILARITY_THRESHOLD = 0.70`

| Score | Classification |
|-------|----------------|
| ≥ 0.80 | **High confidence** — fully automated, no review needed |
| 0.70 – 0.79 | **Medium confidence** — automated, flagged for spot-check |
| < 0.70 | **`BAIXA CONFIANÇA - REVISAR`** — human review required |

### 2.4 Cache System

Building the FAISS index from 185,440 records takes ~43 minutes on CPU (first cold start only). The cache eliminates this on all subsequent starts.

| File | Contents |
|------|----------|
| `model_cache_semantic/cache_data.joblib` | `base_vectors` (numpy array) + `df_base` (DataFrame) + metadata dict |
| `model_cache_semantic/cache_metadata.json` | Human-readable metadata: timestamp, model name, record count, vector dim, MD5 hash |

**Cache validation:** On startup, the engine computes an MD5 hash of the training Excel file and compares it against the cached hash. If they differ (training data was updated), the cache is automatically invalidated and rebuilt. This guarantees the index is always in sync with the knowledge base.

### 2.5 Output Columns Written Per Classification

| Column | Type | Description |
|--------|------|-------------|
| `Classificação Sugerida` | string | AI-assigned category (or `BAIXA CONFIANÇA - REVISAR`) |
| `Score Semantico` | float (0.0–1.0) | Cosine similarity to the best training match |
| `Observação de Referência (Match)` | string | The matched training record that produced this classification |

### 2.6 Strict Read-Only Guardrail

The `process_file_in_memory()` function in `api_service.py` calls only `classify_batch()`. The methods `add_to_base_batch()`, `add_to_base()`, and `save_cache()` are **never invoked** via the API. The knowledge base is immutable at runtime.

---

## 3. The Business Logic Layer

**File:** `backend/api_service.py`

This layer bridges the raw ML output from `core_engine.py` and the JSON contract expected by the frontend. It owns all KPI calculations, risk stratification, and ROI estimation.

### 3.1 Risk Tier Mapping

Fourteen named complaint categories are mapped to four executive risk tiers. Any category not in this table defaults to `"Standard Inquiry"`.

| Executive Risk Tier | Mapped Categories |
|---------------------|-------------------|
| **Critical Churn Risk** | Quebra de Fidelização, Multa por Quebra de Fidelização, Churn Pré Pago, Cancelamento |
| **Revenue Risk** | Inadimplência, Sem registro de Pgto e/ou Bloqueio/Cancelamento por Inadimplência, Price Up, Contestação de Fatura, Desconhece/discorda mecânica da oferta |
| **CX Friction** | Recebimento de Ligações/Mensagens Publicitárias, Outbound, GRE, CRC, Falha de Rede mapeada com QA |
| **Standard Inquiry** | All other categories (default) |

The `risk_distribution` output is a list ordered as: Critical Churn Risk → Revenue Risk → CX Friction → Standard Inquiry. Tiers with zero tickets are omitted.

### 3.2 KPI Calculations

All KPIs are derived from the scores returned by `classify_batch()`.

```
total_records      = count of non-empty observacao rows

high_count         = scores >= 0.80
medium_count       = 0.70 <= scores < 0.80
low_count          = scores < 0.70

automation_rate    = (high_count + medium_count) / total_records   → float 0–1
exception_rate     = low_count / total_records                     → float 0–1
```

> **Design note:** Automation rate counts both High and Medium confidence as "automated" because both are correctly classified — only Low requires human review.

### 3.3 ROI Metric — Estimated Hours Saved

```
hours_saved = (automated_count × 3 minutes) / 60
```

Assumption: each automated ticket eliminates approximately 3 minutes of manual analyst review time. This is surfaced on the dashboard as the "Est. Hours Saved" hero KPI.

### 3.4 Full Response Payload (POST /api/analyze)

```json
{
  "total_records":           1000,
  "automation_rate":         0.8700,
  "exception_rate":          0.0500,
  "hours_saved":             43.5,
  "top_categories":          [{"category": "Cancelamento", "count": 198}, ...],
  "confidence_distribution": {"high": 720, "medium": 150, "low": 130},
  "risk_distribution":       [
    {"tier": "Critical Churn Risk", "count": 312},
    {"tier": "Revenue Risk",        "count": 228},
    {"tier": "CX Friction",         "count": 415},
    {"tier": "Standard Inquiry",    "count": 45}
  ],
  "preview":                 [{"text": "...", "category": "...", "score": 0.91}, ...],
  "download_token":          "uuid4-string"
}
```

`top_categories` returns the top 10 categories by volume. `preview` returns the first 50 classified rows. `df_classified` (the full DataFrame) is popped from this dict in `main.py` before serialization and persisted to `temp/{token}.xlsx` for download.

---

## 4. The Generative Multi-Agent Layer

**File:** `backend/main.py` — `POST /api/generate-briefing`

This is the "Last Mile" of analytics. The local ML engine produces structured data; the Multi-Agent Layer produces human-strategic insight from it.

### 4.1 Privacy Architecture

The endpoint receives only the **aggregated summary** from Tier 1. Raw complaint text and any personally identifiable information from the uploaded file are **never forwarded** to the OpenAI API. Only these four aggregate fields are transmitted externally:

| Field | Type | Example |
|-------|------|---------|
| `total_records` | int | `1240` |
| `automation_rate` | float (0–1) | `0.87` |
| `risk_distribution` | list of `{tier, count}` | see Section 3.4 |
| `top_categories` | list of `{category, count}` | top 10 categories |

### 4.2 The Multi-Agent System Prompt

```
You are a Multi-Agent AI C-Suite for a major Telecom. You are analyzing
today's complaint data.

Agent 1 is the Chief Retention Officer (Focus: stopping churn).
Agent 2 is the VP of Network Engineering (Focus: technical root causes).
Agent 3 is the Director of Finance (Focus: Anatel fines, revenue leaks).

Based on the provided data, output a JSON object with exactly three keys:
'retention_strategy', 'engineering_strategy', and 'finance_strategy'.
Each must be a highly specific, 2-sentence actionable directive.
```

### 4.3 OpenAI Call Configuration

| Parameter | Value |
|-----------|-------|
| Model | `gpt-4o-mini` |
| Response format | `{"type": "json_object"}` — enforces valid JSON output |
| Auth | `OPENAI_API_KEY` from environment, loaded via `python-dotenv` |
| Client | Synchronous `openai.OpenAI()` — appropriate for FastAPI async handler |

### 4.4 Response Structure

```json
{
  "retention_strategy":    "2-sentence directive from the Chief Retention Officer.",
  "engineering_strategy":  "2-sentence directive from the VP of Network Engineering.",
  "finance_strategy":      "2-sentence directive from the Director of Finance."
}
```

### 4.5 Error Handling

The endpoint implements three distinct failure modes:

| Condition | HTTP Status | Message |
|-----------|-------------|---------|
| `OPENAI_API_KEY` missing or set to placeholder | 500 | Instructions to configure `backend/.env` |
| `openai.AuthenticationError` | 500 | Instructions to update key in `.env` |
| `openai.APIConnectionError` | 500 | Network connectivity guidance |
| Any other exception | 500 | Raw error message forwarded to frontend |

---

## 5. The Frontend Presentation Layer

**Stack:** Vite 8 · React 19 · Tailwind CSS v4 · axios · lucide-react · Recharts

> **Tailwind v4 note:** Configuration is CSS-based via `@import "tailwindcss"` in `src/index.css`. The `tailwind.config.js` file in the repo is a non-functional stub from the scaffold. Do not add PostCSS config — the Vite plugin handles everything.

### 5.1 Component Map

```
frontend/src/
├── App.jsx                    # Root: view-state machine + dark mode + API orchestration
│                              # States: idle → uploading → complete | error
└── components/
    ├── UploadZone.jsx         # Drag-and-drop / click-to-browse (.xlsx, .csv)
    │                          # Loading state: pulsing glow ring + progress bar
    ├── KPICards.jsx           # 4-column hero metrics grid
    │                          # Total Records · Automation Rate · Exceptions · Hours Saved
    ├── Charts.jsx             # 3 Recharts visualizations (see below)
    ├── ExecutiveWarRoom.jsx   # Multi-Agent C-Suite strategy board (Module 5)
    └── DataTable.jsx          # First 50 classified rows with confidence badges
```

**Dashboard render order:**
```
KPICards  →  Charts  →  ExecutiveWarRoom  →  Download Button  →  DataTable
```

### 5.2 Charts

All charts use a shared dark-mode-aware tooltip style (`background: #0f172a`, `border: #1e293b`).

| Chart | Type | Data Source | Color Scheme |
|-------|------|-------------|--------------|
| Top Categories | Vertical bar | `top_categories` | Indigo `#6366f1` |
| Confidence Distribution | Donut (inner 52%, outer 72%) | `confidence_distribution` | High=`#34d399` · Medium=`#fbbf24` · Low=`#f87171` |
| Churn & Risk Exposure | Horizontal bar | `risk_distribution` | Critical=`#ef4444` · Revenue=`#f97316` · CX=`#3b82f6` · Standard=`#64748b` |

### 5.3 KPI Cards

| Card | Value | Color |
|------|-------|-------|
| Total Records | `total_records` formatted with locale string | Slate (neutral) |
| Automation Rate | `automation_rate × 100`% | Emerald |
| Exceptions | `exception_rate × 100`% | Amber |
| Est. Hours Saved | `hours_saved` (1 decimal) | Indigo gradient (hero card) |

### 5.4 Executive War Room Component

`ExecutiveWarRoom.jsx` implements a four-state machine: `idle → loading → success | error`.

**Idle state:** Glowing indigo "Summon Multi-Agent Strategy Board" button (inline box-shadow glow: `rgba(99,102,241,0.35)`).

**Loading state:** Spinner + "Agents synthesizing cross-functional telemetry..." + animated indigo progress bar + per-agent status labels in monospace (rose / blue / emerald).

**Success state:** Three glassmorphism terminal cards in a responsive `grid-cols-1 md:grid-cols-3` layout:

| Agent | Key | Theme | Icon |
|-------|-----|-------|------|
| Chief Retention Officer (AGENT 01 — CRO) | `retention_strategy` | Rose/Red | `Users` |
| VP of Network Engineering (AGENT 02 — VPE) | `engineering_strategy` | Blue | `Server` |
| Director of Regulatory & Finance (AGENT 03 — DRF) | `finance_strategy` | Emerald | `Landmark` |

Each card: colored accent top-bar, monospace badge, glassmorphism `bg-gradient-to-br` background, directive text in `bg-slate-950/50` terminal block, pulsing "DIRECTIVE ACTIVE" dot footer. Directive text is guarded with `?? 'No directive received for this agent.'` to prevent render crashes on unexpected GPT response shapes.

**Error state:** Prominent red card with `AlertTriangle` icon, full error message in monospace, and a **Retry** button that re-invokes `summonAgents()`.

### 5.5 Data Table — Confidence Badge Logic

```
score >= 0.80  →  Green  · label "High"
score >= 0.70  →  Amber  · label "Medium"
score <  0.70  →  Red    · label "Review"
```

Each badge renders the label pill and the raw numeric score in tabular-nums monospace side by side.

### 5.6 Dark Mode

Dark mode is managed at the root level in `App.jsx` via React state (`isDarkMode`, default `true`). Toggle adds/removes the `dark` class on `document.documentElement`, enabling Tailwind's `dark:` variant across all components. The theme preference persists for the session only.

---

## 6. API Contract Reference

**Base URL:** `http://localhost:8000`

### GET /health
```json
{ "status": "ok", "message": "Semantic API is running" }
```

### POST /api/analyze
- **Input:** Multipart form data, field `file`, accepts `.xlsx` or `.csv`
- **Required column:** `observacao` (exact match, case-sensitive)
- **On missing column:** `400 Bad Request` — `{ "detail": "Missing required column: 'observacao'" }`
- **Response:** Full KPI payload (see Section 3.4)

### POST /api/generate-briefing
- **Input:** JSON body matching `BriefingRequest`
- **`BriefingRequest` schema:**
  ```python
  total_records:     int
  automation_rate:   float          # 0.0–1.0
  risk_distribution: list           # [{tier: str, count: int}, ...]
  top_categories:    list           # [{category: str, count: int}, ...]
  ```
- **Critical:** `risk_distribution` is a **list**, not a dict. Sending an object will cause a `422 Unprocessable Entity`.
- **Response:** `{ "retention_strategy": "...", "engineering_strategy": "...", "finance_strategy": "..." }`

### GET /api/download/{token}
- **Input:** UUID token from `/api/analyze` response
- **Returns:** `.xlsx` file — `Classified_Complaints.xlsx`
- **On missing token:** `404 Not Found`

### CORS Policy
```python
allow_origins = ["http://localhost:5173"]   # Vite dev server only
allow_methods = ["*"]
allow_headers = ["*"]
```
Update `allow_origins` before any public deployment.

---

## 7. Security & Environment Setup

### API Key Management
```
backend/
├── .env              # ⚠️ NOT committed — contains OPENAI_API_KEY
├── .env.example      # ✅ Safe template — committed to version control
└── .gitignore        # Excludes .env, venv/, model_cache_semantic/, temp/*.xlsx
```

**Setup:**
```bash
cp backend/.env.example backend/.env
# Edit backend/.env and set:
# OPENAI_API_KEY=sk-...
```

The backend calls `load_dotenv()` as the very first statement in `main.py`, before any other imports touch `os.environ`. This ensures the key is available to the `OpenAI()` client constructor regardless of invocation method.

---

## 8. Operational Runbook

### First-Time Setup

```bash
# 1. Backend — create venv and install dependencies
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# 2. Configure secrets
cp .env.example .env
# Set OPENAI_API_KEY in .env

# 3. Start the API server
# PYTHONPATH must point at the ML venv that has sentence-transformers/faiss-cpu/torch
PYTHONPATH="/path/to/ml-venv/lib/python3.12/site-packages" \
  uvicorn main:app --host 127.0.0.1 --port 8000

# 4. Frontend
cd ../frontend
npm install
npm run dev    # dev server at http://localhost:5173
```

### Cold Start Warning
On the very first boot with no cache, the engine must vectorize 185,440 training records. This takes **approximately 43 minutes on CPU** at ~1.12 batches/second. After that, `model_cache_semantic/cache_data.joblib` is written and all subsequent starts load from cache in seconds. **Never delete the cache folder between restarts.**

### Integration Test
```bash
# With server running:
cd backend && source venv/bin/activate
python test_multiagent.py
```
This sends a valid dummy payload to `/api/generate-briefing` and prints the status code and JSON response.

---

## 9. Phase Status Tracker

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Frontend init, Vite + React + Tailwind v4 scaffold, component files | ✅ 100% Complete |
| Phase 2 | FastAPI setup, ML engine wrapper, `/api/analyze` and `/api/download` endpoints | ✅ 100% Complete |
| Phase 3 | React component logic, API integration, KPIs, charts, data table | ✅ 100% Complete |
| Phase 4 | End-to-end testing, dark mode polish, `.xlsx` download flow | ✅ 100% Complete |
| Phase 5 | Hybrid Cognitive Architecture — Multi-Agent Executive War Room, OpenAI integration, secret management | ✅ 100% Complete |
