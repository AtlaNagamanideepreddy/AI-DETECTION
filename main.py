import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

load_dotenv()

from routers import image, text, video
from utils.database import get_supabase_client, get_recent_detections

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Lifespan: runs startup / shutdown logic
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: warm up models + test Supabase. Shutdown: log."""

    # ── Startup ──────────────────────────────────────────────────────────

    # 1. Warm up the image model (already loaded at import time via
    #    services/image_service.py).  Running a tiny dummy inference here
    #    ensures the first real request is fast.
    try:
        from services.image_service import warm_up as warmup_image
        warmup_image()
    except Exception as exc:
        logger.warning("⚠️  Image model warm-up failed: %s", exc)

    # 2. Warm up the text model (loaded at import via services/text_service.py)
    try:
        from services.text_service import warm_up as warmup_text
        warmup_text()
    except Exception as exc:
        logger.warning("⚠️  Text model warm-up failed: %s", exc)

    # 3. Test Supabase connectivity
    try:
        client = get_supabase_client()
        client.table("detections").select("id").limit(1).execute()
        logger.info("✅  Supabase connection successful — 'detections' table is reachable.")
    except ValueError as exc:
        logger.warning("⚠️  Supabase not configured: %s", exc)
    except Exception as exc:
        logger.error("❌  Supabase connection FAILED: %s", exc)

    yield  # application is now running

    # ── Shutdown ─────────────────────────────────────────────────────────
    logger.info("AI Detection API shut down.")


# ---------------------------------------------------------------------------
# App instance
# ---------------------------------------------------------------------------

app = FastAPI(
    title="AI Content Detection API",
    description="Detect whether images, videos, or text content is AI-generated.",
    version="1.0.0",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # Restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Register routers
# ---------------------------------------------------------------------------
app.include_router(image.router, prefix="/detect", tags=["Image Detection"])
app.include_router(text.router,  prefix="/detect", tags=["Text Detection"])
app.include_router(video.router, prefix="/detect", tags=["Video Detection"])


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"])
async def health_check():
    """Simple liveness probe."""
    return {"status": "ok", "message": "AI Detection API is running"}


# ---------------------------------------------------------------------------
# Recent Detections
# ---------------------------------------------------------------------------
@app.get("/detections", tags=["Detections"])
async def get_detections():
    """Fetch recent detections for the frontend dashboard."""
    try:
        records = get_recent_detections(limit=5)
        return {"status": "success", "data": records}
    except Exception as exc:
        return {"status": "error", "message": f"Failed to fetch detections: {exc}"}

# ---------------------------------------------------------------------------
# Serve Custom 3D Frontend (Must be at the bottom)
# ---------------------------------------------------------------------------
app.mount("/", StaticFiles(directory="static", html=True), name="static")
