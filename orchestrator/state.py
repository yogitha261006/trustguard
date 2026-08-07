from typing import TypedDict, Optional, Literal, List
from pydantic import BaseModel
from datetime import datetime

class RiskDecision(TypedDict):
    transaction_id: str
    risk_score: float
    decision: str  # allow/hold/deny
    confidence: float
    feature_attribution: dict
    audit_id: str
    model_version: str
    model_tier: str
    inference_time_ms: float
    cost_estimate_usd: float

class AuthenticityDecision(TypedDict):
    listing_id: str
    authenticity_score: float
    image_similarity_score: float
    price_flag: bool
    text_flag: bool
    flagged_reasons: list
    decision: str  # publish/hold/reject
    confidence: float
    audit_id: str
    inference_time_ms: float
    cost_estimate_usd: float

class ModerationDecision(TypedDict):
    review_id: str
    review_authenticity_score: float
    is_ai_generated: bool
    ring_cluster_id: Optional[str]
    ring_confidence: float
    flagged_reasons: list
    decision: str  # approve/hold/reject
    confidence: float
    audit_id: str
    inference_time_ms: float
    cost_estimate_usd: float

class RoutingMetadata(TypedDict):
    model_tier: str  # fast/escalated
    escalation_reason: Optional[str]
    total_cost_usd: float
    total_time_ms: float

class TrustGuardState(TypedDict):
    # Event routing
    event_type: Literal['checkout', 'listing', 'review']
    event_id: str
    event_payload: dict
    
    # Agent results
    risk_result: Optional[RiskDecision]
    authenticity_result: Optional[AuthenticityDecision]
    review_result: Optional[ModerationDecision]
    
    # Orchestration metadata
    routing_path: List[str]  # Ordered list of nodes visited
    routing_metadata: RoutingMetadata
    
    # Audit
    audit_entries: List[dict]
    final_decision: Optional[str]
    error: Optional[str]
