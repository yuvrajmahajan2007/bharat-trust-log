import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine, ensure_sqlite_additive_columns
from app.services.monitor import run_monitor_cycle
from app.services.retry_queue import process_pending_queue
from app.services.seed import seed_demo_records_if_empty, seed_demo_users_if_empty

settings = get_settings()


async def _witness_retry_worker() -> None:
    """Periodically retry pending/retrying witness checkpoints in order."""
    while True:
        await asyncio.sleep(settings.WITNESS_WORKER_POLL_SECONDS)
        db = SessionLocal()
        try:
            process_pending_queue(db, force_all=False)
        except Exception:
            pass
        finally:
            db.close()


async def _integrity_monitor_worker() -> None:
    """Periodically run full integrity audit + witness cross-check and persist open alerts."""
    while True:
        await asyncio.sleep(settings.MONITOR_INTERVAL_SECONDS)
        db = SessionLocal()
        try:
            run_monitor_cycle(db)
        except Exception:
            pass
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database tables, seed synthetic demo data, and start retry worker."""
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_additive_columns(engine)
    db = SessionLocal()
    try:
        seed_demo_records_if_empty(db)
        seed_demo_users_if_empty(db)
    finally:
        db.close()

    worker_task = asyncio.create_task(_witness_retry_worker())
    monitor_task = asyncio.create_task(_integrity_monitor_worker())
    try:
        yield
    finally:
        for task in (worker_task, monitor_task):
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="A National Transparency Log for Government Records using SHA-256, Merkle Trees, and Ed25519.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    """Return structured JSON for unexpected server errors without leaking internals."""
    detail = str(exc) if settings.DEBUG else "Internal server error"
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": detail},
    )


@app.get("/")
def root() -> dict:
    """Root metadata endpoint."""
    return {
        "name": settings.APP_NAME,
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
