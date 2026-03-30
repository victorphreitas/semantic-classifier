# Product Requirements Document (PRD)

**Project:** Semantic AI Categorization & Insights Platform (Executive MVP Demo)
**Document Status:** Approved for MVP Development

## 1. Executive Summary

A B2B web-based demonstration platform that showcases the power of semantic AI to automatically classify unstructured text (customer complaints, support tickets, feedback) into structured, actionable insights. The MVP allows a user to upload raw data, processes it against an AI knowledge base, and instantly generates an interactive business intelligence dashboard.

## 2. Business Goals & Value Proposition

- **Goal:** Provide a frictionless, visually impressive demo to potential global clients and executives, proving the AI's accuracy and speed.
- **Value Proposition:** Transform unstructured chaos into structured data in seconds, reducing manual triage time by up to 80%.
- **Success Metric:** A client can upload a 1,000-row spreadsheet and receive a fully categorized dashboard and downloadable report in under 30 seconds.

## 3. Scope & Constraints

**In Scope for MVP:**

- Drag-and-drop file upload for raw data (`.xlsx` or `.csv`).
- Integration of the existing `ComplaintClassifier` Python engine (FAISS + MiniLM).
- Fast, in-memory processing returning JSON analytics.
- A React-based Dashboard displaying business KPIs and charts.
- Ability to download the processed, categorized Excel file.

**Refactoring Constraints for Backend Wrapper:**

- **Dynamic Inputs:** The backend must accept the uploaded file dynamically, discarding the hardcoded `BASE_PENDENTE_FILE` paths in the original script.
- **Stateless Operation:** To prevent server crashes during demos, the AI should process the file and return results without permanently rewriting the master `BASE_APRENDIZADO_FILE` on the server.

## 4. Architecture & Tech Stack

- **Frontend:** React (Vite), Tailwind CSS (for modern UI), Recharts (for data visualization).
- **Backend:** Python / FastAPI. Provides RESTful endpoints and wraps the existing Machine Learning pipeline.
- **AI Engine:** `sentence-transformers` (all-MiniLM-L6-v2) for embeddings, `faiss-cpu` for vector similarity search, `pandas` for data manipulation.

## 5. User Journey & UI Specifications

1. **The Upload Screen:** \* Clean, modern interface with a central drag-and-drop zone.
   - Text: "Upload unstructured data to generate semantic insights."
2. **The "Magic" Loading State:**
   - Animated steps to communicate value: "Reading data..." -> "Vectorizing text..." -> "Running semantic search..." -> "Generating insights..."
3. **The Executive Dashboard:**
   - **KPI Row:**
     - _Total Records Processed_
     - _Automation Rate_ (% of records categorized with >80% confidence).
     - _Exceptions_ (% requiring human review).
   - **Visualizations:**
     - _Bar Chart:_ Top 10 identified categories/issues.
     - _Donut Chart:_ Confidence Distribution (High, Medium, Low).
   - **Data Preview Table:**
     - Columns: Original Text | AI Categorization | Confidence Score.
     - Color-coded badges for Confidence Scores (Green for High, Yellow/Red for Low).
4. **Export:**
   - A prominent "Download Processed Data" button to export the final `.xlsx` file containing the new AI columns.

## 6. API Endpoints (For AI Coding Assistant)

- `POST /api/analyze`:
  - **Accepts:** Multipart form data (the Excel file).
  - **Action:** Passes the file to the modified `processar_classificacao()` logic.
  - **Returns:** JSON payload containing dashboard statistics (top categories, score distributions) AND a temporary download token/URL.
- `GET /api/download/{token}`:
  - **Returns:** The fully processed `_CLASSIFICADO.xlsx` file.
