import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import structlog

from routers.listing import router as listing_router

logger = structlog.get_logger(__name__)

app = FastAPI(
    title="TrustGuard Authenticity & Integrity Agent",
    description="Agent for evaluating product listings for counterfeits and policy violations.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(listing_router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Authenticity & Integrity Agent")
    # Models are initialized inside the router file to keep it simple, 
    # but could be injected here.

@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "authenticity-agent"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("services.authenticity_agent.main:app", host="0.0.0.0", port=8002, reload=False)
