"""API v1 라우터"""

from fastapi import APIRouter

from app.config import settings
from app.api.v1.endpoints import auth
from app.api.v1.endpoints import folders
from app.api.v1.endpoints import notes
from app.api.v1.endpoints import share_links

api_router = APIRouter(prefix=settings.API_V1_PREFIX)
api_router.include_router(auth.router)
api_router.include_router(notes.router)
api_router.include_router(folders.router)
api_router.include_router(share_links.router)
