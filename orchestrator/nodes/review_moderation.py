import httpx
from state import TrustGuardState
from handoffs import extract_review_handoff
from config import settings
import time


async def review_moderation_node(state: TrustGuardState) -> TrustGuardState:
    start = time.monotonic()
    handoff = extract_review_handoff(state)
    
    async with httpx.AsyncClient(timeout=1.0) as client:  # Hard 1s timeout
        response = await client.post(
            f'{settings.review_agent_url}/api/v1/review/moderate',
            json=handoff.model_dump()
        )
        response.raise_for_status()
    
    result = response.json()
    elapsed = (time.monotonic() - start) * 1000
    
    # Determine model tier from routing thresholds
    score = result.get('review_authenticity_score', 0.0)
    model_tier = 'fast'
    escalation_reason = None
    if settings.ambiguous_low <= score <= settings.ambiguous_high:
        model_tier = 'escalated'
        escalation_reason = f'Score {score:.3f} in ambiguous zone [{settings.ambiguous_low}, {settings.ambiguous_high}]'
    
    return {
        **state,
        'review_result': result,
        'routing_path': state.get('routing_path', []) + ['review_moderation'],
        'routing_metadata': {
            'model_tier': model_tier,
            'escalation_reason': escalation_reason,
            'total_cost_usd': result.get('cost_estimate_usd', 0),
            'total_time_ms': elapsed
        },
        'final_decision': result.get('decision'),
        'audit_entries': state.get('audit_entries', []) + [{'agent': 'review_moderation', 'audit_id': result.get('audit_id')}]
    }
