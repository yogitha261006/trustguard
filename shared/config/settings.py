from pydantic_settings import BaseSettings
from typing import Literal
import logging

logger = logging.getLogger(__name__)

class TrustGuardSettings(BaseSettings):
    # Region enforcement — DPDP Act / data residency
    region: Literal['in-only', 'global'] = 'in-only'
    
    # Database
    postgres_url: str = 'postgresql://trustguard:trustguard@localhost:5432/trustguard'
    redis_url: str = 'redis://localhost:6379'
    
    # Services
    risk_agent_url: str = 'http://risk-agent:8001'
    authenticity_agent_url: str = 'http://authenticity-agent:8002'
    review_agent_url: str = 'http://review-agent:8003'
    
    # LLM
    gemini_api_key: str = ''
    llm_model: str = 'gemini-1.5-flash'
    
    # Security
    pii_encryption_key: str = ''  # base64 encoded 32 bytes
    
    # Fairness
    fairness_gap_threshold: float = 0.02
    
    # Model routing thresholds
    easy_case_high: float = 0.80  # score > this = deny (easy)
    easy_case_low: float = 0.20   # score < this = allow (easy)
    ambiguous_low: float = 0.35   # score in [0.35, 0.65] = escalate to LLM
    ambiguous_high: float = 0.65
    
    # Cost tracking (USD)
    tree_inference_cost: float = 0.000001
    clip_inference_cost: float = 0.000005
    roberta_inference_cost: float = 0.000003
    llm_cost_per_token: float = 0.000003
    
    class Config:
        env_file = '.env'
    
    def validate_region(self):
        if self.region == 'in-only':
            # Validate all DB URLs point to in-region endpoints
            # For local dev, log a notice that region enforcement is simulated
            logger.info("Notice: Region enforcement (in-only) is simulated for local dev.")
            pass

settings = TrustGuardSettings()
settings.validate_region()
