import hashlib
import os
import uuid
import json
from contextlib import asynccontextmanager

from dotenv import load_dotenv
load_dotenv()  # reads backend/.env before any other import touches os.environ

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from openai import OpenAI, AuthenticationError, APIConnectionError

from api_service import init_ml_engine, process_file_in_memory
from auth.router import router as auth_router
from routes.ingest import router as ingest_router
from routes.public_api import router as public_api_router

# ---------------------------------------------------------------------------
# OpenAI client — reads OPENAI_API_KEY from environment (loaded by dotenv above)
# ---------------------------------------------------------------------------
_openai_client = OpenAI()

_BRIEFING_SYSTEM_PROMPT = (
    "You are a Multi-Agent AI C-Suite for a major Telecom. "
    "You are analyzing today's complaint data. "
    "Agent 1 is the Chief Retention Officer (Focus: stopping churn). "
    "Agent 2 is the VP of Network Engineering (Focus: technical root causes). "
    "Agent 3 is the Director of Finance (Focus: Anatel fines, revenue leaks). "
    "Based on the provided data, output a JSON object with exactly three keys: "
    "'retention_strategy', 'engineering_strategy', and 'finance_strategy'. "
    "Each must be a highly specific, 2-sentence actionable directive."
)

class BriefingRequest(BaseModel):
    total_records: int
    automation_rate: float
    risk_distribution: list   # [{tier: str, count: int}, ...] — matches api_service output
    top_categories: list      # [{category: str, count: int}, ...]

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
    os.makedirs(TEMP_DIR, exist_ok=True)
    init_ml_engine()
    yield

# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Complaint Intelligence API",
    description="Wraps the ComplaintClassifier ML engine to provide REST endpoints for the MVP dashboard.",
    version="2.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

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
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth_router)
app.include_router(ingest_router)
app.include_router(public_api_router)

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
async def analyze(
    request: Request,
    file: UploadFile = File(...),
):
    # Resolve optional tenant context from session cookie.
    # When absent the endpoint runs in its original stateless mode.
    tenant_id = None
    session_token = request.cookies.get("session_token")
    if session_token:
        from auth.security import decode_session_token
        payload = decode_session_token(session_token)
        if payload:
            tenant_id = payload.get("tenant_id")

    try:
        file_bytes = await file.read()

        # Content-based token: same bytes → same token → idempotent DB writes.
        # Using SHA-256 hex (64 chars) as the file_token / download key.
        token = hashlib.sha256(file_bytes).hexdigest()

        result = process_file_in_memory(
            file_bytes,
            tenant_id=tenant_id,
            source_id=None,
            file_token=token,
        )

        # Pop the DataFrame — it must not be serialised as JSON
        df_classified = result.pop("df_classified")

        output_path = os.path.join(TEMP_DIR, f"{token}.xlsx")
        df_classified.to_excel(output_path, index=False)

        result["download_token"] = token
        return result

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(exc)}")

# ---------------------------------------------------------------------------
# POST /api/generate-briefing
# ---------------------------------------------------------------------------
@app.post("/api/generate-briefing")
async def generate_briefing(req: BriefingRequest):
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key or api_key == "your_key_here":
        raise HTTPException(
            status_code=500,
            detail=(
                "AI Strategy Board unavailable: OPENAI_API_KEY is not configured. "
                "Add your key to backend/.env and restart the server."
            ),
        )

    try:
        user_content = (
            f"Total complaint records analyzed: {req.total_records}\n"
            f"Automation rate (AI confidence ≥ 0.80): {req.automation_rate:.1%}\n"
            f"Risk distribution: {req.risk_distribution}\n"
            f"Top complaint categories: {req.top_categories}"
        )
        response = _openai_client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _BRIEFING_SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
        )
        return json.loads(response.choices[0].message.content)

    except AuthenticationError:
        raise HTTPException(
            status_code=500,
            detail=(
                "AI Strategy Board unavailable: OPENAI_API_KEY is invalid or expired. "
                "Update your key in backend/.env and restart the server."
            ),
        )
    except APIConnectionError:
        raise HTTPException(
            status_code=500,
            detail="AI Strategy Board unavailable: could not reach OpenAI API. Check your network connection.",
        )
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI Strategy Board error: {str(exc)}")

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
