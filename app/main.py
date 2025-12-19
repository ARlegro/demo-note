from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.exception_handlers import register_exception_handlers
from app.core.database import create_db_and_tables

app = FastAPI(
    title="Markdown Editor API",
    description="Backend API for markdown editor app",
    version="0.1.0",
)

register_exception_handlers(app)
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     await create_db_and_tables()
#     yield


@app.get("/")
async def root():
    return {"message": "Markdown Editor API"}


@app.get("/health")
async def health_check():

    return {"status": "healthy"}


app.include_router(api_router)
