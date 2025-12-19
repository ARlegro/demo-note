import os
from collections.abc import AsyncGenerator
from dotenv import load_dotenv
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.models.base import Base

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL") or (
    f"postgresql+asyncpg://"
    f"{os.getenv('DB_USER', 'test')}:"
    f"{os.getenv('DB_PASSWORD', 'test1234')}@"
    f"{os.getenv('DB_HOST', 'localhost')}:"
    f"{os.getenv('DB_PORT', '5432')}/"
    f"{os.getenv('DB_NAME', 'note')}"
)


engine = create_async_engine(DATABASE_URL, echo=True)  # SQL 로그 보고 싶을 때
async_session_maker = async_sessionmaker(bind=engine, expire_on_commit=False)


# 등록된거 생성
async def create_db_and_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncGenerator[AsyncSession, None]:

    async with async_session_maker() as session:
        yield session
