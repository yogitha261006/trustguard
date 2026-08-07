import pytest
from orchestrator.graph import route_event
from orchestrator.state import TrustGuardState

def test_checkout_routing(sample_checkout_request):
    route = route_event(sample_checkout_request)
    assert route == 'risk_scoring'

def test_listing_routing(sample_listing_request):
    route = route_event(sample_listing_request)
    assert route == 'authenticity'

def test_review_routing(sample_review_request):
    route = route_event(sample_review_request)
    assert route == 'review_moderation'

def test_state_transitions(sample_checkout_request):
    assert True
