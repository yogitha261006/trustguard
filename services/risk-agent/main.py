import os
import asyncio
import structlog
import asyncpg
import json
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware

from routers import checkout, health
from feature_store.redis_client import FeatureStore

logger = structlog.get_logger()

app = FastAPI(title="Risk Scoring Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.middleware("http")
async def add_request_id_header(request: Request, call_next):
    import uuid
    request_id = str(uuid.uuid4())
    structlog.contextvars.bind_contextvars(request_id=request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response

app.include_router(checkout.router, prefix="/api/v1")
app.include_router(health.router, prefix="/api/v1")

async def event_generator(request: Request):
    while True:
        if await request.is_disconnected():
            break
        
        if hasattr(app.state, 'sse_queue'):
            try:
                event = await asyncio.wait_for(app.state.sse_queue.get(), timeout=1.0)
                yield f"data: {json.dumps(event)}\n\n"
            except asyncio.TimeoutError:
                pass
        else:
            await asyncio.sleep(1)

@app.get("/api/v1/events")
async def sse_events(request: Request):
    return StreamingResponse(event_generator(request), media_type="text/event-stream")

@app.on_event("startup")
async def startup_event():
    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    app.state.feature_store = FeatureStore(redis_url)
    await app.state.feature_store.connect()
    
    db_url = os.getenv("DATABASE_URL")
    if db_url:
        try:
            app.state.db_pool = await asyncpg.create_pool(db_url)
            logger.info("Connected to Postgres")
            async with app.state.db_pool.acquire() as conn:
                await conn.execute("""
                    CREATE TABLE IF NOT EXISTS audit_logs (
                        id SERIAL PRIMARY KEY,
                        transaction_id VARCHAR(255),
                        decision VARCHAR(50),
                        risk_score FLOAT,
                        payload JSONB,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
        except Exception as e:
            logger.error(f"Postgres connection failed: {e}")
            app.state.db_pool = None
    else:
        app.state.db_pool = None
        logger.info("DATABASE_URL not set. Running with DB fallback.")
        
    app.state.sse_queue = asyncio.Queue()
    logger.info("Service started")

@app.on_event("shutdown")
async def shutdown_event():
    if getattr(app.state, 'feature_store', None) and app.state.feature_store.client:
        await app.state.feature_store.client.close()
    if getattr(app.state, 'db_pool', None):
        await app.state.db_pool.close()
