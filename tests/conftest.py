import pytest
from orchestrator.state import TrustGuardState

@pytest.fixture
def sample_checkout_request() -> TrustGuardState:
    return {
        'event_type': 'checkout',
        'event_id': 'evt_123',
        'event_payload': {
            'transaction_id': 'txn_123',
            'device_fp': 'dfp_123',
            'ip_address': '192.168.1.1',
            'payment_method': 'card',
            'order_value_inr': 1000.0,
            'cod_flag': False,
            'account_id': 'acc_123',
            'seller_id': 'sel_123',
            'items': []
        },
        'risk_result': None,
        'authenticity_result': None,
        'review_result': None,
        'routing_path': [],
        'routing_metadata': {'model_tier': 'fast', 'escalation_reason': None, 'total_cost_usd': 0.0, 'total_time_ms': 0.0},
        'audit_entries': [],
        'final_decision': None,
        'error': None
    }

@pytest.fixture
def sample_listing_request() -> TrustGuardState:
    return {
        'event_type': 'listing',
        'event_id': 'evt_124',
        'event_payload': {
            'listing_id': 'lst_124',
            'seller_id': 'sel_124',
            'title': 'Test Item',
            'description': 'Test Desc',
            'brand': 'TestBrand',
            'category': 'Electronics',
            'listed_price_inr': 5000.0,
            'images_base64': [],
            'brand_authorized': True
        },
        'risk_result': None,
        'authenticity_result': None,
        'review_result': None,
        'routing_path': [],
        'routing_metadata': {'model_tier': 'fast', 'escalation_reason': None, 'total_cost_usd': 0.0, 'total_time_ms': 0.0},
        'audit_entries': [],
        'final_decision': None,
        'error': None
    }

@pytest.fixture
def sample_review_request() -> TrustGuardState:
    return {
        'event_type': 'review',
        'event_id': 'evt_125',
        'event_payload': {
            'review_id': 'rev_125',
            'product_id': 'prod_125',
            'reviewer_id': 'usr_125',
            'text': 'Great product',
            'rating': 5,
            'timestamp': '2023-10-01T12:00:00Z',
            'account_age_days': 100,
            'verified_purchase': True,
            'ip_address': '10.0.0.1',
            'review_velocity_24h': 1
        },
        'risk_result': None,
        'authenticity_result': None,
        'review_result': None,
        'routing_path': [],
        'routing_metadata': {'model_tier': 'fast', 'escalation_reason': None, 'total_cost_usd': 0.0, 'total_time_ms': 0.0},
        'audit_entries': [],
        'final_decision': None,
        'error': None
    }

@pytest.fixture
def mock_redis_client():
    class MockRedis:
        def get(self, key):
            return b'{"feature": 1}'
    return MockRedis()

@pytest.fixture
def mock_audit_logger():
    class MockLogger:
        def log(self, entry):
            pass
    return MockLogger()
