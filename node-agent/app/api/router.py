from fastapi import APIRouter

from app.api.routes import actions, health

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(actions.router, prefix="/actions", tags=["actions"])
