from pydantic import BaseModel
from state import TrustGuardState

class CheckoutHandoff(BaseModel):
    """Structured handoff from router to risk scoring agent"""
    transaction_id: str
    device_fp: str
    ip_address: str
    payment_method: str
    order_value_inr: float
    cod_flag: bool
    account_id: str
    seller_id: str
    items: list[dict]

class ListingHandoff(BaseModel):
    """Structured handoff from router to authenticity agent"""
    listing_id: str
    seller_id: str
    title: str
    description: str
    brand: str
    category: str
    listed_price_inr: float
    images_base64: list[str]
    brand_authorized: bool

class ReviewHandoff(BaseModel):
    """Structured handoff from router to review moderation agent"""
    review_id: str
    product_id: str
    reviewer_id: str
    text: str
    rating: int
    timestamp: str
    account_age_days: int
    verified_purchase: bool
    ip_address: str
    review_velocity_24h: int

def extract_checkout_handoff(state: TrustGuardState) -> CheckoutHandoff:
    return CheckoutHandoff(**state['event_payload'])

def extract_listing_handoff(state: TrustGuardState) -> ListingHandoff:
    return ListingHandoff(**state['event_payload'])

def extract_review_handoff(state: TrustGuardState) -> ReviewHandoff:
    return ReviewHandoff(**state['event_payload'])
