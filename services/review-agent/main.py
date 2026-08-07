import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from routers.review import router as review_router

logger = structlog.get_logger(__name__)

app = FastAPI(
    title="TrustGuard Review Moderation Agent",
    description="Agent for evaluating product reviews for rings, fake content, and AI generation.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(review_router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Review Moderation Agent")

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "review-agent"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("services.review_agent.main:app", host="0.0.0.0", port=8003, reload=False)
