import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

load_dotenv()

from routers import image, text, video, document, support
from utils.database import get_supabase_client, get_recent_detections

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: background warm up + test Supabase."""

    # ── Startup (Backgrounded) ───────────────────────────────────────────
    
    async def run_warmups():
        # Load heavy transformers in a background thread to keep FastAPI main thread responsive
        try:
            from services.image_service import warm_up as warmup_image
            await asyncio.to_thread(warmup_image)
        except Exception as exc:
            logger.warning("⚠️  Background image warm-up failed: %s", exc)

        try:
            from services.text_service import warm_up as warmup_text
            await asyncio.to_thread(warmup_text)
        except Exception as exc:
            logger.warning("⚠️  Background text warm-up failed: %s", exc)

    # Spawn the background warm-up task without blocking 'yield'
    asyncio.create_task(run_warmups())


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
app.include_router(document.router, prefix="/detect", tags=["Document Detection"])
app.include_router(support.router, prefix="/support", tags=["Support Bot"])


# ---------------------------------------------------------------------------
# Health & Config
# ---------------------------------------------------------------------------
@app.get("/health", tags=["Health"])
async def health_check():
    """Simple liveness probe."""
    return {"status": "ok", "message": "API running"}

@app.get("/auth/config", tags=["System"])
async def get_auth_config():
    import os
    return {
        "url": os.getenv("SUPABASE_URL", ""),
        "key": os.getenv("SUPABASE_KEY", "")
    }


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
