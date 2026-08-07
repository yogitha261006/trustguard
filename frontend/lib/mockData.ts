import { TrustGuardEvent, AuditEntry, FairnessMetrics, CostMetrics, AgentType, Decision } from './types';

const AGENTS: AgentType[] = ['Risk', 'Auth', 'Review'];
const DECISIONS: Decision[] = ['ALLOW', 'HOLD', 'DENY'];

export function generateDecisionEvent(): TrustGuardEvent {
  const isCheckout = Math.random() < 0.7;
  const isListing = !isCheckout && Math.random() < 0.66;
  const agent = isCheckout ? 'Risk' : (isListing ? 'Auth' : 'Review');
  
  const riskScore = Math.random() < 0.8 ? Math.random() * 0.3 : 0.6 + Math.random() * 0.35;
  let decision: Decision = 'ALLOW';
  if (riskScore > 0.85) decision = 'DENY';
  else if (riskScore > 0.6) decision = 'HOLD';

  return {
    id: `tx_${Math.random().toString(36).substr(2, 9)}`,
    agent,
    event_type: isCheckout ? 'checkout' : (isListing ? 'listing' : 'review'),
    decision,
    risk_score: riskScore,
    audit_id: `aud_${Math.random().toString(36).substr(2, 9)}`,
    inference_time_ms: Math.floor(Math.random() * 200 + 50),
    timestamp: new Date().toISOString(),
    features: [
      { name: 'velocity_1h', impact: Math.random() * 0.3 },
      { name: 'ip_risk', impact: Math.random() * 0.2 },
      { name: 'amount_anomaly', impact: Math.random() * 0.4 },
    ]
  };
}

export function generateAuditEntries(n: number): AuditEntry[] {
  return Array.from({ length: n }).map(() => {
    const event = generateDecisionEvent();
    return {
      id: event.audit_id,
      agent: event.agent,
      decision: event.decision,
      confidence: Math.random() * 20 + 80,
      modelVersion: `v${Math.floor(Math.random() * 2) + 1}.${Math.floor(Math.random() * 5)}`,
      timestamp: new Date(Date.now() - Math.random() * 10000000).toISOString(),
      chainValid: Math.random() > 0.05,
      features: event.features,
    };
  });
}

export function generateFairnessMetrics(): FairnessMetrics {
  const newSellers = { fpr: 0.045, txCount: 1500, fpCount: 67 };
  const establishedSellers = { fpr: 0.032, txCount: 8500, fpCount: 272 };
  
  return {
    newSellers,
    establishedSellers,
    gap: (newSellers.fpr - establishedSellers.fpr) * 100,
    history: Array.from({ length: 7 }).map((_, i) => ({
      date: new Date(Date.now() - (6 - i) * 86400000).toISOString().split('T')[0],
      gap: 1.0 + Math.random() * 0.8
    })).reverse(),
    tiers: [
      { tier: 'New (<90d)', txCount: 1500, fpCount: 67, fpr: 0.045 },
      { tier: 'Established', txCount: 8500, fpCount: 272, fpr: 0.032 },
    ]
  };
}

export function generateCostMetrics(): CostMetrics {
  return {
    riskFast: { cost: 0.000001, percentage: 94, inferences: 94000 },
    riskEscalated: { cost: 0.000090, percentage: 6, inferences: 6000 },
    auth: { cost: 0.000005, inferences: 20000 },
    review: { cost: 0.000003, inferences: 10000 },
    blended: 0.0000063,
    history: Array.from({ length: 30 }).map((_, i) => ({
      date: new Date(Date.now() - (29 - i) * 86400000).toISOString().split('T')[0],
      cost: 0.000006 + Math.random() * 0.000001
    })).reverse()
  };
}
