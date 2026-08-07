import os
from pydantic_settings import BaseSettings

class OrchestratorSettings(BaseSettings):
    risk_agent_url: str = 'http://localhost:8001'
    authenticity_agent_url: str = 'http://localhost:8002'
    review_agent_url: str = 'http://localhost:8003'
    postgres_url: str = 'postgresql://trustguard:trustguard@localhost:5432/trustguard'
    redis_url: str = 'redis://localhost:6379'
    region: str = 'in-only'
    ambiguous_low: float = 0.35
    ambiguous_high: float = 0.65
    easy_case_low: float = 0.20
    easy_case_high: float = 0.80

    class Config:
        env_file = '.env'

settings = OrchestratorSettings()
