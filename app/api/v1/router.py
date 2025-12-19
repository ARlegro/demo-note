"""API v1 라우터"""

from fastapi import APIRouter

from app.config import settings
from app.api.v1.endpoints import auth

api_router = APIRouter(prefix=settings.API_V1_PREFIX)
api_router.include_router(auth.router)

