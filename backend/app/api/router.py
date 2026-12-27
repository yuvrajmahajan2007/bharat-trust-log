from fastapi import APIRouter

from app.api.routes import audit, auth, checkpoints, demo, health, records, users, verify

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(records.router)
api_router.include_router(verify.router)
api_router.include_router(audit.router)
api_router.include_router(checkpoints.router)
api_router.include_router(demo.router)
