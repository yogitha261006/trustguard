from fastapi import APIRouter, Request
from models.infer import risk_model

router = APIRouter(prefix="/health", tags=["health"])

@router.get("/")
async def health_check(req: Request):
    feature_store = req.app.state.feature_store
    redis_status = "connected" if feature_store and feature_store.client else "disconnected"
    db_status = "connected" if getattr(req.app.state, 'db_pool', None) else "disconnected"
    
    return {
        "status": "ok",
        "model_loaded": not risk_model.use_mock,
        "redis_status": redis_status,
        "db_status": db_status
    }
