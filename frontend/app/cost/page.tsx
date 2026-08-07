"use client";
import { useState, useEffect, useMemo } from 'react';
import { useSSE } from '@/lib/hooks/useSSE';
import { generateCostMetrics } from '@/lib/mockData';
import { CostMetrics } from '@/lib/types';

export default function CostAnalytics() {
  const { events } = useSSE('/api/sse');
  const [mounted, setMounted] = useState(false);
  const [gmv, setGmv] = useState(10000000);
  const [fraudRate, setFraudRate] = useState(3.5);

  // Cost Metrics State (init from baseline)
  const [riskFast, setRiskFast] = useState(94000);
  const [riskEsc, setRiskEsc] = useState(6000);
  const [authInfs, setAuthInfs] = useState(20000);
  const [reviewInfs, setReviewInfs] = useState(10000);

  // Baseline unit costs
  const costRiskFast = 0.000001;
  const costRiskEsc = 0.000090;
  const costAuth = 0.000005;
  const costReview = 0.000003;

  useEffect(() => {
    const baseline = generateCostMetrics();
    setRiskFast(baseline.riskFast.inferences);
    setRiskEsc(baseline.riskEscalated.inferences);
    setAuthInfs(baseline.auth.inferences);
    setReviewInfs(baseline.review.inferences);
    setMounted(true);
  }, []);

  // Update cost counts dynamically based on incoming live events stream
  useEffect(() => {
    if (events.length > 0) {
      const latestEvent = events[0];
      
      if (latestEvent.agent === 'Risk') {
        if (latestEvent.decision === 'HOLD') {
          setRiskEsc(prev => prev + 1);
        } else {
          setRiskFast(prev => prev + 1);
        }
      } else if (latestEvent.agent === 'Auth') {
        setAuthInfs(prev => prev + 1);
      } else if (latestEvent.agent === 'Review') {
        setReviewInfs(prev => prev + 1);
      }
    }
  }, [events]);

  // Compute live cost metrics
  const liveCostMetrics = useMemo(() => {
    const totalDailyInferences = riskFast + riskEsc + authInfs + reviewInfs;
    const dailyCost = (riskFast * costRiskFast) + 
                       (riskEsc * costRiskEsc) + 
                       (authInfs * costAuth) + 
                       (reviewInfs * costReview);
                       
    const blendedCost = totalDailyInferences > 0 ? dailyCost / totalDailyInferences : 0.000006;
    const fastRatio = (riskFast + riskEsc) > 0 ? Math.round((riskFast / (riskFast + riskEsc)) * 100) : 94;
    const monthlySpend = dailyCost * 30;

    return {
      totalInferences: totalDailyInferences,
      blended: blendedCost,
      fastRatio: fastRatio,
      monthlySpend: monthlySpend,
      dailyCost: dailyCost,
      riskFastCost: riskFast * costRiskFast,
      riskEscCost: riskEsc * costRiskEsc,
      authCost: authInfs * costAuth,
      reviewCost: reviewInfs * costReview
    };
  }, [riskFast, riskEsc, authInfs, reviewInfs]);

  // ROI computations
  const currentFraudCost = useMemo(() => {
    return gmv * (fraudRate / 100);
  }, [gmv, fraudRate]);

  const totalTx = 100000;
  const operationalCost = useMemo(() => {
    return totalTx * liveCostMetrics.blended;
  }, [totalTx, liveCostMetrics.blended]);

  const netSavings = useMemo(() => {
    return currentFraudCost - operationalCost;
  }, [currentFraudCost, operationalCost]);

  const roi = useMemo(() => {
    return operationalCost > 0 ? (netSavings / operationalCost) * 100 : 0;
  }, [netSavings, operationalCost]);

  if (!mounted) return null;

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 className="text-gradient" style={{ fontSize: '1.875rem', fontWeight: 700 }}>Cost Analytics</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Inference optimization and ROI</p>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '24px' }}>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Blended Cost / Tx</div>
          <div className="stat-value text-gradient">${liveCostMetrics.blended.toFixed(6)}</div>
          <div className="stat-trend">Across all live agent invocations</div>
        </div>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Fast Path Ratio</div>
          <div className="stat-value">{liveCostMetrics.fastRatio}%</div>
          <div className="stat-trend trend-up">SLM Routing Efficiency</div>
        </div>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Estimated Monthly Spend</div>
          <div className="stat-value">${liveCostMetrics.monthlySpend.toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
          <div className="stat-trend trend-down">Projected (30-day rate)</div>
        </div>
      </div>

      <div className="glass" style={{ padding: '20px' }}>
        <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '16px' }}>Agent Cost Breakdown</h3>
        <table>
          <thead>
            <tr>
              <th>Agent</th>
              <th>Model Tier</th>
              <th>Inferences/Day</th>
              <th>Cost/Inference</th>
              <th>Daily Cost</th>
            </tr>
          </thead>
          <tbody>
            <tr className="animate-slide-up">
              <td>Risk Assessment</td>
              <td><span className="badge" style={{ background: 'var(--surface-elevated)' }}>Fast (SLM)</span></td>
              <td>{riskFast.toLocaleString()}</td>
              <td>${costRiskFast.toFixed(6)}</td>
              <td>${liveCostMetrics.riskFastCost.toFixed(2)}</td>
            </tr>
            <tr className="animate-slide-up">
              <td>Risk Assessment</td>
              <td><span className="badge" style={{ background: 'rgba(245, 158, 11, 0.1)', color: 'var(--accent-yellow)' }}>Escalated (LLM)</span></td>
              <td>{riskEsc.toLocaleString()}</td>
              <td>${costRiskEsc.toFixed(6)}</td>
              <td>${liveCostMetrics.riskEscCost.toFixed(2)}</td>
            </tr>
            <tr className="animate-slide-up">
              <td>Auth Review</td>
              <td><span className="badge" style={{ background: 'var(--surface-elevated)' }}>Vision-Language</span></td>
              <td>{authInfs.toLocaleString()}</td>
              <td>${costAuth.toFixed(6)}</td>
              <td>${liveCostMetrics.authCost.toFixed(2)}</td>
            </tr>
            <tr className="animate-slide-up">
              <td>Review Moderation</td>
              <td><span className="badge" style={{ background: 'var(--surface-elevated)' }}>Classifier</span></td>
              <td>{reviewInfs.toLocaleString()}</td>
              <td>${costReview.toFixed(6)}</td>
              <td>${liveCostMetrics.reviewCost.toFixed(2)}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div className="glass" style={{ padding: '24px' }}>
        <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '24px' }}>ROI Calculator</h3>
        
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '40px' }}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <div>
              <label style={{ display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Daily GMV ($)</label>
              <input type="number" value={gmv} onChange={e => setGmv(Number(e.target.value))} 
                style={{ width: '100%', background: 'var(--surface-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '12px', borderRadius: '8px' }} />
            </div>
            <div>
              <label style={{ display: 'block', marginBottom: '8px', color: 'var(--text-secondary)' }}>Current Fraud Rate (%)</label>
              <input type="number" step="0.1" value={fraudRate} onChange={e => setFraudRate(Number(e.target.value))} 
                style={{ width: '100%', background: 'var(--surface-color)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '12px', borderRadius: '8px' }} />
            </div>
          </div>
          
          <div style={{ background: 'var(--surface-elevated)', padding: '20px', borderRadius: '12px', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '12px', fontSize: '0.875rem' }}>
              <span style={{ color: 'var(--text-secondary)' }}>Without TrustGuard (Fraud Loss):</span>
              <span style={{ color: 'var(--accent-red)', fontWeight: 500 }}>-${currentFraudCost.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '16px', fontSize: '0.875rem', paddingBottom: '16px', borderBottom: '1px solid var(--border-color)' }}>
              <span style={{ color: 'var(--text-secondary)' }}>TrustGuard Operational Cost:</span>
              <span style={{ color: 'white' }}>-${operationalCost.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '1.125rem', fontWeight: 500 }}>Net Savings / Day:</span>
              <span style={{ fontSize: '1.5rem', fontWeight: 700, color: 'var(--accent-green)' }}>+${netSavings.toLocaleString(undefined, { maximumFractionDigits: 2 })}</span>
            </div>
            <div style={{ marginTop: '16px', textAlign: 'right', color: 'var(--accent-blue)', fontWeight: 600 }}>
              ROI: {roi.toLocaleString(undefined, { maximumFractionDigits: 0 })}%
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
