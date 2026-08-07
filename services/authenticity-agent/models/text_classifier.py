import re
import structlog
from typing import Dict, Any, List

logger = structlog.get_logger(__name__)

COUNTERFEIT_PATTERNS = [
    r'\b(replica|replika|1:1 copy|inspired by|first copy|aaa quality|grade a copy)\b',
    r'\b(original replica|fake original|super copy|master copy)\b',
    r'\b(lookalike|look.?alike|similar to|same as original)\b',
]

SUSPICIOUS_DISCLAIMERS = [
    'not original', 'for display only', 'quality guaranteed', 'identical to'
]

class TextClassifier:
    def __init__(self):
        self.counterfeit_regex = [re.compile(p, re.IGNORECASE) for p in COUNTERFEIT_PATTERNS]
        self.disclaimer_regex = [re.compile(re.escape(d), re.IGNORECASE) for d in SUSPICIOUS_DISCLAIMERS]

    def analyze(self, title: str, description: str, brand: str) -> Dict[str, Any]:
        reasons: List[str] = []
        flagged = False
        confidence = 0.0
        
        full_text = f"{title} {description}"
        
        # 1. Regex pattern matching
        for pattern in self.counterfeit_regex:
            if pattern.search(full_text):
                reasons.append("Counterfeit keywords detected")
                confidence += 0.4
                flagged = True
                
        for pattern in self.disclaimer_regex:
            if pattern.search(full_text):
                reasons.append("Suspicious disclaimers detected")
                confidence += 0.3
                flagged = True
                
        # 2. Brand name used in unrelated category detection (mock heuristic)
        # Assuming we know generic mismatch (simplified)
        if brand.lower() == "rolex" and "shoe" in full_text.lower():
            reasons.append("Brand and category mismatch")
            confidence += 0.3
            flagged = True
            
        # 3. All-caps brand names (often counterfeit signal)
        if brand.upper() == brand and len(brand) > 3 and brand in full_text:
            # It's a weak signal, won't flag on its own but boosts confidence
            confidence += 0.1
            
        # 4. Excessive keyword stuffing
        words = full_text.split()
        if len(words) > 0 and (words.count(brand) / len(words)) > 0.15:
            reasons.append("Excessive brand keyword stuffing")
            confidence += 0.2
            flagged = True
            
        confidence = min(1.0, confidence)
        
        return {
            "flagged": flagged,
            "reasons": reasons,
            "confidence": round(confidence, 2)
        }
