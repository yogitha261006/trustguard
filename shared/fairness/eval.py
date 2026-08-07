from enum import Enum
from pydantic import BaseModel
from datetime import datetime, timezone

class SellerTier(Enum):
    NEW = 'new'        # account_age < 90 days OR tx_count < 50
    ESTABLISHED = 'established'

class FairnessMetrics(BaseModel):
    new_seller_fpr: float
    established_seller_fpr: float
    fpr_gap: float
    new_seller_total: int
    established_seller_total: int
    new_seller_false_positives: int
    established_seller_false_positives: int
    threshold_violated: bool  # True if gap > 0.02 (2 percentage points)
    eval_timestamp: datetime
    agent: str

class FairnessViolationError(Exception):
    def __init__(self, metrics: FairnessMetrics):
        super().__init__(f"Fairness violation detected: Gap {metrics.fpr_gap:.4f} > Threshold")
        self.metrics = metrics

class FairnessEvaluator:
    def __init__(self, gap_threshold: float = 0.02):
        self.gap_threshold = gap_threshold
    
    def compute_metrics(self, predictions: list[dict], agent: str = "risk_scoring") -> FairnessMetrics:
        new_total = 0
        est_total = 0
        new_fp = 0
        est_fp = 0
        
        for pred in predictions:
            # Determine tier
            tier = pred.get('seller_tier')
            if not tier:
                age = pred.get('account_age_days', 0)
                tx = pred.get('tx_count', 0)
                tier = SellerTier.NEW.value if age < 90 or tx < 50 else SellerTier.ESTABLISHED.value
                
            is_new = tier == SellerTier.NEW.value
            
            true_label = pred.get('true_label', 'genuine')
            decision = pred.get('decision', 'allow')
            
            is_negative_class = true_label == 'genuine'
            is_false_positive = is_negative_class and decision in ('hold', 'deny')
            
            if is_new:
                if is_negative_class: new_total += 1
                if is_false_positive: new_fp += 1
            else:
                if is_negative_class: est_total += 1
                if is_false_positive: est_fp += 1
                
        new_fpr = new_fp / new_total if new_total > 0 else 0.0
        est_fpr = est_fp / est_total if est_total > 0 else 0.0
        gap = abs(new_fpr - est_fpr)
        
        return FairnessMetrics(
            new_seller_fpr=new_fpr,
            established_seller_fpr=est_fpr,
            fpr_gap=gap,
            new_seller_total=new_total,
            established_seller_total=est_total,
            new_seller_false_positives=new_fp,
            established_seller_false_positives=est_fp,
            threshold_violated=gap > self.gap_threshold,
            eval_timestamp=datetime.now(timezone.utc),
            agent=agent
        )
    
    def assert_fairness(self, metrics: FairnessMetrics) -> None:
        if metrics.threshold_violated:
            raise FairnessViolationError(metrics)
