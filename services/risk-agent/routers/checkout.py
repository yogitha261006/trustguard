import time
import json
import asyncio
from typing import Literal
from fastapi import APIRouter, BackgroundTasks, Request
from pydantic import BaseModel
import structlog

from models.infer import risk_model
from models.explainer import generate_explanation

router = APIRouter(prefix="/checkout", tags=["checkout"])
logger = structlog.get_logger()

class CheckoutRequest(BaseModel):
    transaction_id: str
    device_fp: str
    ip_address: str
    payment_method: Literal['upi', 'card', 'netbanking', 'cod']
    order_value_inr: float
    cod_flag: bool
    account_id: str
    seller_id: str
    items: list[dict]

class CheckoutDecision(BaseModel):
    transaction_id: str
    risk_score: float
    decision: Literal['allow', 'hold', 'deny']
    confidence: float
    feature_attribution: dict
    audit_id: str
    model_version: str
    model_tier: Literal['fast', 'escalated']
    inference_time_ms: float
    cost_estimate_usd: float
    timestamp: str

PAYMENT_MAP = {'upi': 0, 'card': 1, 'netbanking': 2, 'cod': 3}

async def async_log_audit(decision_data: dict, db_pool):
    if db_pool:
        try:
            async with db_pool.acquire() as conn:
                await conn.execute(
                    "INSERT INTO audit_logs (transaction_id, decision, risk_score, payload) VALUES ($1, $2, $3, $4)",
                    decision_data['transaction_id'], decision_data['decision'], decision_data['risk_score'], json.dumps(decision_data)
                )
        except Exception as e:
            logger.error(f"DB audit log failed: {e}")
    else:
        import os
        os.makedirs('/tmp/audit', exist_ok=True)
        with open(f"/tmp/audit/{decision_data['transaction_id']}.json", 'w') as f:
            json.dump(decision_data, f)

async def generate_explanation_task(risk_score, decision, shap_vals, combined_feats, sse_queue):
    explanation = await generate_explanation(risk_score, decision, shap_vals, combined_feats)
    logger.info("explanation_generated", explanation=explanation)
    if sse_queue:
        await sse_queue.put({"type": "explanation", "data": explanation})

@router.post('/score', response_model=CheckoutDecision)
async def score_checkout(request: CheckoutRequest, background_tasks: BackgroundTasks, req: Request):
    start_time = time.time()
    
    app_state = req.app.state
    feature_store = app_state.feature_store
    
    feats = await feature_store.pipeline_get_all(request.device_fp, request.ip_address, request.account_id)
    
    device_fp_hash = hash(request.device_fp) % (2**32)
    combined_feats = {
        'device_fp_hash': device_fp_hash,
        'ip_velocity_1h': feats.get('ip_velocity_1h', 0.0),
        'ip_velocity_24h': feats.get('ip_velocity_24h', 0.0),
        'payment_method': PAYMENT_MAP.get(request.payment_method, 0),
        'order_value_inr': request.order_value_inr,
        'cod_flag': 1 if request.cod_flag else 0,
        'account_tenure_days': feats.get('tenure_days', 0),
        'historical_return_rate': feats.get('return_rate', 0.0),
        'device_fraud_rate_7d': feats.get('device_fraud_rate_7d', 0.0)
    }
    
    risk_score, decision, shap_vals = risk_model.predict(combined_feats)
    
    model_tier = 'escalated' if 0.35 <= risk_score <= 0.65 else 'fast'
    
    end_time = time.time()
    inference_time_ms = (end_time - start_time) * 1000.0
    
    cost_estimate_usd = 0.000001
    
    decision_payload = {
        "transaction_id": request.transaction_id,
        "risk_score": risk_score,
        "decision": decision,
        "confidence": 0.95,
        "feature_attribution": shap_vals,
        "audit_id": f"aud_{int(time.time()*1000)}",
        "model_version": "v1.0" if not risk_model.use_mock else "mock_v1",
        "model_tier": model_tier,
        "inference_time_ms": inference_time_ms,
        "cost_estimate_usd": cost_estimate_usd,
        "timestamp": str(time.time())
    }
    
    background_tasks.add_task(async_log_audit, decision_payload, getattr(app_state, 'db_pool', None))
    
    if decision != 'allow':
        background_tasks.add_task(
            generate_explanation_task, risk_score, decision, shap_vals, combined_feats, getattr(app_state, 'sse_queue', None)
        )
        decision_payload['cost_estimate_usd'] += 100 * 0.000003
        
    if hasattr(app_state, 'sse_queue'):
        background_tasks.add_task(app_state.sse_queue.put, {"type": "decision", "data": decision_payload})
        
    return CheckoutDecision(**decision_payload)
