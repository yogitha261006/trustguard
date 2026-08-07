export type Decision = 'ALLOW' | 'HOLD' | 'DENY';
export type AgentType = 'Risk' | 'Auth' | 'Review';

export interface TrustGuardEvent {
  id: string;
  agent: AgentType;
  event_type: string;
  decision: Decision;
  risk_score: number;
  audit_id: string;
  inference_time_ms: number;
  timestamp: string;
  features: { name: string; impact: number }[];
}

export interface AuditEntry {
  id: string;
  agent: AgentType;
  decision: Decision;
  confidence: number;
  modelVersion: string;
  timestamp: string;
  chainValid: boolean;
  features: { name: string; impact: number }[];
}

export interface FairnessMetrics {
  newSellers: { fpr: number; txCount: number; fpCount: number };
  establishedSellers: { fpr: number; txCount: number; fpCount: number };
  gap: number;
  history: { date: string; gap: number }[];
  tiers: {
    tier: string;
    txCount: number;
    fpCount: number;
    fpr: number;
  }[];
}

export interface CostMetrics {
  riskFast: { cost: number; percentage: number; inferences: number };
  riskEscalated: { cost: number; percentage: number; inferences: number };
  auth: { cost: number; inferences: number };
  review: { cost: number; inferences: number };
  blended: number;
  history: { date: string; cost: number }[];
}
