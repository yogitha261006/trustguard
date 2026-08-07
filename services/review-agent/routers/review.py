import uuid
import time
from datetime import datetime
from typing import List, Literal, Optional
from fastapi import APIRouter
from pydantic import BaseModel
import structlog

from models.infer import ReviewClassifier
from models.graph_anomaly import ReviewGraphAnalyzer

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/review", tags=["review"])

class ReviewRequest(BaseModel):
    review_id: str
    product_id: str
    reviewer_id: str
    text: str
    rating: int  # 1-5
    timestamp: datetime
    account_age_days: int
    verified_purchase: bool
    ip_address: str
    review_velocity_24h: int

class ModerationDecision(BaseModel):
    review_id: str
    review_authenticity_score: float  # 0-1, higher = more authentic
    is_ai_generated: bool
    ring_cluster_id: Optional[str]
    ring_confidence: float
    flagged_reasons: List[str]
    decision: Literal['approve', 'hold', 'reject']
    confidence: float
    audit_id: str
    inference_time_ms: float
    cost_estimate_usd: float
    timestamp: str

# Instantiate models
classifier = ReviewClassifier()
graph_analyzer = ReviewGraphAnalyzer()
graph_analyzer.seed_demo_graph()

@router.post('/moderate', response_model=ModerationDecision)
async def moderate_review(request: ReviewRequest):
    start_time = time.time()
    audit_id = str(uuid.uuid4())
    logger.info("Processing review", review_id=request.review_id, audit_id=audit_id)
    
    flagged_reasons = []
    
    # 1. Update Graph
    graph_analyzer.add_review_event(
        request.reviewer_id, 
        request.product_id, 
        request.ip_address, 
        request.timestamp
    )
    
    # 2. Classifier Predict
    pred = classifier.predict(request.text, request.account_age_days, request.verified_purchase)
    roberta_genuine_prob = pred['genuine_probability']
    is_ai_generated = pred['is_ai_generated']
    if is_ai_generated:
        flagged_reasons.append("AI generation detected")
        
    # 3. Graph Ring Detection
    ring_confidence = graph_analyzer.get_reviewer_ring_score(request.reviewer_id)
    ring_cluster_id = None
    if ring_confidence > 0:
        ring_cluster_id = f"RING_{request.reviewer_id[:5]}" # mock id
        flagged_reasons.append(f"Review ring activity detected (confidence {ring_confidence:.2f})")
        
    # 4. Feature Factors
    account_age_factor = min(1.0, request.account_age_days / 365.0)
    velocity_factor = max(0.0, 1.0 - (request.review_velocity_24h / 10.0))
    verified_purchase_bonus = 1.0 if request.verified_purchase else 0.0
    
    if request.review_velocity_24h > 5:
        flagged_reasons.append("High review velocity in 24h")
        
    # 5. Score Calculation
    review_authenticity_score = (roberta_genuine_prob * 0.5) + \
                                (account_age_factor * 0.2) + \
                                (velocity_factor * 0.2) + \
                                (verified_purchase_bonus * 0.1)
                                
    # 6. Decision Logic
    if ring_confidence > 0.7:
        decision = 'reject'
    elif review_authenticity_score < 0.4:
        decision = 'hold'
    else:
        decision = 'approve'
        
    inference_time_ms = (time.time() - start_time) * 1000
    
    return ModerationDecision(
        review_id=request.review_id,
        review_authenticity_score=round(review_authenticity_score, 4),
        is_ai_generated=is_ai_generated,
        ring_cluster_id=ring_cluster_id,
        ring_confidence=round(ring_confidence, 4),
        flagged_reasons=flagged_reasons,
        decision=decision,
        confidence=round(abs(review_authenticity_score - 0.5) * 2, 4),
        audit_id=audit_id,
        inference_time_ms=round(inference_time_ms, 2),
        cost_estimate_usd=0.001,
        timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    )
