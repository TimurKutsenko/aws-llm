import os, time, uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator, Annotated
from uuid import UUID

from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.engine.url import make_url, URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.structure import MessageLogs

root = Path(__file__).parent.parent
load_dotenv(root / ".env")

postgres_url = os.getenv("DB_URL")
if not postgres_url:
    raise RuntimeError("DB_URL environment variable is not set")

DB_URL: URL = make_url(postgres_url).set(drivername="postgresql+asyncpg")

engine: AsyncEngine | None = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global engine, AsyncSessionLocal
    engine = create_async_engine(
        DB_URL,
        pool_pre_ping=True,
        echo=os.getenv("SQL_ECHO", "0") == "1",
    )
    AsyncSessionLocal = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except Exception:
        await engine.dispose()
        raise
    yield
    await engine.dispose()

app = FastAPI(title="Mock LLM API", lifespan=lifespan)
router = APIRouter(prefix="/api")

# --- DI ---
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    assert AsyncSessionLocal is not None, "Session factory not initialized"
    async with AsyncSessionLocal() as session:
        yield session

DBDep = Annotated[AsyncSession, Depends(get_db)]

class GenRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=2000)

class GenResponse(BaseModel):
    id: UUID
    prompt: str
    output: str
    model: str
    latency_ms: int

# --- Routes ---
@router.get("/healthz")
async def healthz(db: DBDep):
    await db.execute(text("SELECT 1"))
    return {"ok": True}

@router.post("/generate", response_model=GenResponse)
async def generate(req: GenRequest, db: DBDep):
    t0 = time.perf_counter()
    request_id = uuid.uuid4()
    completion = f"[mock-qwen] I hear you: “{req.prompt}”. Placeholder response."

    async with db.begin():
        log = MessageLogs(id=request_id, prompt=req.prompt, response=completion)
        db.add(log)

    latency_ms = int((time.perf_counter() - t0) * 1000)
    return GenResponse(
        id=request_id,
        prompt=req.prompt,
        output=completion,
        model="qwen-mock",
        latency_ms=latency_ms,
    )

app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host='0.0.0.0', port=8000)
