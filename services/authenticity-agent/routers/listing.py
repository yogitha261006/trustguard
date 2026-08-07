import uuid
import time
import base64
import io
import PIL.Image
from typing import List, Literal, Optional
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import structlog

from models.clip_embedder import CLIPEmbedder
from models.embedding_index import ReferenceEmbeddingIndex
from models.price_checker import PriceChecker
from models.text_classifier import TextClassifier

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/listing", tags=["listing"])

class ListingRequest(BaseModel):
    listing_id: str
    seller_id: str
    title: str
    description: str
    brand: str
    category: str
    listed_price_inr: float
    images_base64: List[str]  # Base64 encoded images (max 5)
    brand_authorized: bool  # Seller has brand authorization

class AuthenticityDecision(BaseModel):
    listing_id: str
    authenticity_score: float  # 0-1, higher = more authentic
    image_similarity_score: float
    price_flag: bool
    text_flag: bool
    flagged_reasons: List[str]
    decision: Literal['publish', 'hold', 'reject']
    confidence: float
    audit_id: str
    inference_time_ms: float
    cost_estimate_usd: float
    timestamp: str

# Instantiate models for the router scope
clip_embedder = CLIPEmbedder()
embedding_index = ReferenceEmbeddingIndex()
embedding_index.seed_demo_index(clip_embedder)
price_checker = PriceChecker()
text_classifier = TextClassifier()

@router.post('/check', response_model=AuthenticityDecision)
async def check_listing(request: ListingRequest):
    start_time = time.time()
    audit_id = str(uuid.uuid4())
    logger.info("Processing listing", listing_id=request.listing_id, audit_id=audit_id)
    
    flagged_reasons = []
    
    # Process Images
    image_similarity_score = 0.5  # Default neutral
    if request.images_base64:
        similarities = []
        for idx, img_b64 in enumerate(request.images_base64[:5]):
            try:
                img_data = base64.b64decode(img_b64)
                img = PIL.Image.open(io.BytesIO(img_data)).convert('RGB')
                emb = clip_embedder.embed_image(img)
                matches = embedding_index.search(emb, k=1)
                if matches:
                    similarities.append(matches[0]['similarity'])
            except Exception as e:
                logger.error("Failed to process image", error=str(e), image_idx=idx)
        
        if similarities:
            image_similarity_score = max(similarities)
            # Clip between 0 and 1
            image_similarity_score = max(0.0, min(1.0, image_similarity_score))
            
    # Process Text
    text_analysis = text_classifier.analyze(request.title, request.description, request.brand)
    text_flag = text_analysis['flagged']
    if text_flag:
        flagged_reasons.extend(text_analysis['reasons'])
        
    # Process Price
    price_analysis = await price_checker.check_price(request.brand, request.category, request.listed_price_inr)
    price_flag = price_analysis['flagged']
    if price_flag:
        flagged_reasons.append(price_analysis['reason'])
        
    # Decision Logic
    text_ok = 1.0 if not text_flag else max(0.0, 1.0 - text_analysis['confidence'])
    price_ok = 1.0 if not price_flag else max(0.0, 1.0 - abs(price_analysis['deviation_pct']))
    
    authenticity_score = (image_similarity_score * 0.5) + (price_ok * 0.25) + (text_ok * 0.25)
    
    # Determine Decision
    if authenticity_score >= 0.75 and not (price_flag and text_flag):
        decision = 'publish'
    elif authenticity_score < 0.45 or (price_flag and text_flag and not request.brand_authorized):
        decision = 'reject'
    else:
        decision = 'hold'
        
    if not request.brand_authorized and decision == 'publish':
        # Add a minor flag for analytics
        flagged_reasons.append("Missing explicit brand authorization")
        
    inference_time_ms = (time.time() - start_time) * 1000
    cost_estimate_usd = 0.001  # Mock inference cost
    
    return AuthenticityDecision(
        listing_id=request.listing_id,
        authenticity_score=round(authenticity_score, 4),
        image_similarity_score=round(image_similarity_score, 4),
        price_flag=price_flag,
        text_flag=text_flag,
        flagged_reasons=flagged_reasons,
        decision=decision,
        confidence=round(abs(authenticity_score - 0.5) * 2, 4),  # Confidence in the decision extremity
        audit_id=audit_id,
        inference_time_ms=round(inference_time_ms, 2),
        cost_estimate_usd=cost_estimate_usd,
        timestamp=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    )
