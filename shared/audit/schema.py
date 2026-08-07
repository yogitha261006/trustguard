from pydantic import BaseModel
from typing import Literal, Optional
from datetime import datetime

class AuditChainVerificationResult(BaseModel):
    is_valid: bool
    total_entries: int
    first_entry_timestamp: Optional[datetime]
    last_entry_timestamp: Optional[datetime]
    broken_at_entry: Optional[str]  # ID of entry where chain breaks
    error: Optional[str]

class AuditEntry(BaseModel):
    id: str  # UUID
    agent: Literal['risk_scoring', 'authenticity', 'review_moderation']
    input_features_hash: str  # SHA256 of serialized input features
    model_version: str
    decision: str
    confidence: float
    feature_attribution: dict
    timestamp: datetime
    human_readable_reason: Optional[str]
    model_tier: str
    cost_estimate_usd: float
    # Hash chain fields
    prev_hash: str  # SHA256 of previous entry, '0' for first
    entry_hash: str  # SHA256(prev_hash || agent || input_features_hash || decision || timestamp.isoformat())
    # PII fields (tagged)
    seller_id: Optional[str]  # @pii
    buyer_id: Optional[str]   # @pii
    # India region tag
    data_region: str = 'in-only'
