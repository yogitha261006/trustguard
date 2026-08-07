from langgraph.graph import StateGraph, END
from state import TrustGuardState
from nodes.risk_scoring import risk_scoring_node
from nodes.authenticity import authenticity_node
from nodes.review_moderation import review_moderation_node
import structlog

logger = structlog.get_logger()

def route_event(state: TrustGuardState) -> str:
    """Deterministic routing — no free-form prompting"""
    event_type = state['event_type']
    logger.info('routing_event', event_type=event_type, event_id=state['event_id'])
    
    routing_map = {
        'checkout': 'risk_scoring',
        'listing': 'authenticity',
        'review': 'review_moderation'
    }
    
    return routing_map.get(event_type, END)

def build_graph() -> StateGraph:
    graph = StateGraph(TrustGuardState)
    
    # Add nodes
    graph.add_node('router', lambda s: {**s, 'routing_path': ['router']})
    graph.add_node('risk_scoring', risk_scoring_node)
    graph.add_node('authenticity', authenticity_node)
    graph.add_node('review_moderation', review_moderation_node)
    
    # Set entry point
    graph.set_entry_point('router')
    
    # Deterministic conditional routing
    graph.add_conditional_edges(
        'router',
        route_event,
        {
            'risk_scoring': 'risk_scoring',
            'authenticity': 'authenticity',
            'review_moderation': 'review_moderation'
        }
    )
    
    # All agents go to END
    graph.add_edge('risk_scoring', END)
    graph.add_edge('authenticity', END)
    graph.add_edge('review_moderation', END)
    
    return graph.compile()

# Compile once at module level
trust_guard_graph = build_graph()
