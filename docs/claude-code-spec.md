# Claude Code Implementation Specification

**Project:** Semantic AI Categorization MVP
**Mode:** Strict Spec-Driven Execution

## 1. Mission Context

You are an expert full-stack developer (FastAPI + React). Your mission is to wrap an EXISTING, highly-optimized Python machine learning script (`brain.py`) into a web-based MVP.

## 2. Strict Rules of Engagement (Anti-Hallucination)

- **DO NOT rewrite the ML logic:** The embedding generation (`sentence-transformers`), FAISS indexing, and pandas dataframe manipulations in `brain.py` are strictly off-limits for logic changes.
- **DO NOT use a database:** No PostgreSQL, SQLite, or MongoDB. The system will use the in-memory FAISS index and temporary file processing for the MVP.
- **DO NOT invent UI components:** Use standard Tailwind CSS and Recharts for the React frontend. Keep it functional, clean, and B2B-focused.
- **DO NOT execute the whole project at once:** You must stop at the end of each Phase and ask the user for confirmation before proceeding to the next Phase.

## 3. Target Architecture & File Structure

Ensure the project matches this exact structure. You are currently operating inside `/semantic-classifier-mvp`:

/semantic-classifier-mvp
/docs
PRD.md
claude-code-spec.md
/backend
main.py # FastAPI app setup and endpoints
core_engine.py # Refactored brain.py (adapted for API use)
requirements.txt # Python dependencies
/data # Stores the reference Excel files
/model_cache_semantic # AI cache directory (generated at runtime)
/frontend
package.json # React dependencies
tailwind.config.js  
 /src
App.jsx # Main dashboard UI
/components
UploadZone.jsx # Drag and drop file upload
KPICards.jsx # Dashboard metrics
Charts.jsx # Recharts visualizations
DataTable.jsx # Table showing processed results
