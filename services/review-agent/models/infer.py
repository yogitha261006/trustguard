import hashlib
import structlog
from typing import Dict

logger = structlog.get_logger(__name__)

class ReviewClassifier:
    def __init__(self, model_path: str = None):
        self.model_loaded = False
        if model_path:
            logger.info("Attempting to load model", path=model_path)
            # Add mock model load
        else:
            logger.warning("No model path provided, using mock classifier")
            
    def predict(self, text: str, account_age_days: int, verified_purchase: bool) -> Dict[str, float]:
        # Seeded by hash of text for determinism
        seed_str = f"{text}_{account_age_days}_{verified_purchase}"
        seed = int(hashlib.md5(seed_str.encode()).hexdigest()[:8], 16)
        
        text_length = len(text)
        punctuation_count = sum(1 for c in text if c in "!?,.")
        
        # Features for mock evaluation
        is_ai_generated = False
        fake_prob = 0.5
        
        # Signals: very short reviews, excessive punctuation
        if text_length < 20 and not verified_purchase:
            fake_prob += 0.3
        
        if text_length > 0 and (punctuation_count / text_length) > 0.1:
            fake_prob += 0.2
            
        if account_age_days < 7:
            fake_prob += 0.2
            
        if verified_purchase:
            fake_prob -= 0.3
            
        # Suspiciously perfect grammar / AI generated mock
        if "perfectly" in text.lower() and "furthermore" in text.lower():
            is_ai_generated = True
            fake_prob += 0.4
            
        # Apply deterministic jitter
        jitter = (seed % 100) / 1000.0 - 0.05
        fake_prob += jitter
        
        fake_prob = max(0.0, min(1.0, fake_prob))
        genuine_prob = 1.0 - fake_prob
        
        return {
            "fake_probability": round(fake_prob, 4),
            "genuine_probability": round(genuine_prob, 4),
            "is_ai_generated": is_ai_generated
        }
