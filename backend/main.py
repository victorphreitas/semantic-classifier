import os
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from api_service import init_ml_engine, process_file_in_memory

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(_BACKEND_DIR, "temp")

# ---------------------------------------------------------------------------
# Lifespan — load FAISS index + model before accepting requests
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_ml_engine()
    yield

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Semantic AI Categorization API",
    description="Wraps the ComplaintClassifier ML engine to provide REST endpoints for the MVP dashboard.",
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow the Vite dev server only (localhost demo)
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Semantic API is running"}

# ---------------------------------------------------------------------------
# POST /api/analyze
# ---------------------------------------------------------------------------
@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    try:
        file_bytes = await file.read()
        result = process_file_in_memory(file_bytes)

        # Pop the DataFrame — it must not be serialised as JSON
        df_classified = result.pop("df_classified")

        # Persist the classified file for download
        token = str(uuid.uuid4())
        output_path = os.path.join(TEMP_DIR, f"{token}.xlsx")
        df_classified.to_excel(output_path, index=False)

        result["download_token"] = token
        return result

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(exc)}")

# ---------------------------------------------------------------------------
# GET /api/download/{token}
# ---------------------------------------------------------------------------
@app.get("/api/download/{token}")
def download(token: str):
    file_path = os.path.join(TEMP_DIR, f"{token}.xlsx")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found or token expired.")
    return FileResponse(
        path=file_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="Classified_Complaints.xlsx",
    )
