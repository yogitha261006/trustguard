import structlog
from typing import Dict, Any

logger = structlog.get_logger(__name__)

class PriceChecker:
    def __init__(self, db_url: str = None):
        self.msrp_table = self.get_hardcoded_msrp()
        self.below_threshold = 0.30  # Flag if > 30% below MSRP
        self.above_threshold = 0.50  # Flag if > 50% above MSRP
        if db_url:
            logger.info("Database URL provided, but using hardcoded MSRPs for demo", db_url=db_url)
    
    async def check_price(self, brand: str, category: str, listed_price: float) -> Dict[str, Any]:
        key = (brand.lower(), category.lower())
        msrp = self.msrp_table.get(key)
        
        if not msrp:
            # If MSRP is unknown, we cannot confidently flag the price
            return {
                "flagged": False,
                "reason": "MSRP unknown",
                "msrp": 0.0,
                "deviation_pct": 0.0
            }
            
        deviation = (listed_price - msrp) / msrp
        
        flagged = False
        reason = "Price is within normal range"
        
        if deviation < -self.below_threshold:
            flagged = True
            reason = f"Price is suspiciously low ({abs(deviation)*100:.1f}% below MSRP)"
        elif deviation > self.above_threshold:
            flagged = True
            reason = f"Price is excessively high ({deviation*100:.1f}% above MSRP)"
            
        return {
            "flagged": flagged,
            "reason": reason,
            "msrp": msrp,
            "deviation_pct": float(deviation)
        }
    
    def get_hardcoded_msrp(self) -> Dict[tuple[str, str], float]:
        # {(brand, category): msrp_inr}
        return {
            ("techpro", "electronics"): 50000.0,
            ("sneakpeak", "footwear"): 12000.0,
            ("fitgear", "apparel"): 3000.0,
            ("luxelife", "accessories"): 25000.0,
            ("generic", "electronics"): 1000.0,
        }
