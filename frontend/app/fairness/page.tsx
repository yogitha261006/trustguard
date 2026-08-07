"use client";
import { useState, useEffect, useMemo } from 'react';
import { useSSE } from '@/lib/hooks/useSSE';
import { generateFairnessMetrics } from '@/lib/mockData';
import { FairnessMetrics } from '@/lib/types';

export default function FairnessDashboard() {
  const { events } = useSSE('/api/sse');
  const [mounted, setMounted] = useState(false);
  const [isEvaluating, setIsEvaluating] = useState(false);

  // Initialize from baseline metrics
  const [newTx, setNewTx] = useState(1500);
  const [newFp, setNewFp] = useState(67);
  
  const [estTx, setEstTx] = useState(8500);
  const [estFp, setEstFp] = useState(272);

  const [history, setHistory] = useState<{ date: string; gap: number }[]>([]);

  useEffect(() => {
    const baseline = generateFairnessMetrics();
    setNewTx(baseline.newSellers.txCount);
    setNewFp(baseline.newSellers.fpCount);
    setEstTx(baseline.establishedSellers.txCount);
    setEstFp(baseline.establishedSellers.fpCount);
    setHistory(baseline.history);
    setMounted(true);
  }, []);

  // Update metrics dynamically based on live events stream
  useEffect(() => {
    if (events.length > 0) {
      const latestEvent = events[0];
      
      // Randomly assign the transaction to either New or Established seller cohort
      const isNewSeller = Math.random() < 0.15; // 15% New, 85% Established

      if (isNewSeller) {
        setNewTx(prev => prev + 1);
        // If it was blocked/held, there's a chance it's a simulated False Positive
        if ((latestEvent.decision === 'DENY' || latestEvent.decision === 'HOLD') && Math.random() < 0.25) {
          setNewFp(prev => prev + 1);
        }
      } else {
        setEstTx(prev => prev + 1);
        if ((latestEvent.decision === 'DENY' || latestEvent.decision === 'HOLD') && Math.random() < 0.20) {
          setEstFp(prev => prev + 1);
        }
      }
    }
  }, [events]);

  // Compute live FPR and gap
  const liveMetrics = useMemo(() => {
    const newFpr = newTx > 0 ? newFp / newTx : 0;
    const estFpr = estTx > 0 ? estFp / estTx : 0;
    const gap = Math.abs(newFpr - estFpr) * 100; // in percentage points

    return {
      newSellers: { fpr: newFpr, txCount: newTx, fpCount: newFp },
      establishedSellers: { fpr: estFpr, txCount: estTx, fpCount: estFp },
      gap: gap,
      tiers: [
        { tier: 'New (<90d)', txCount: newTx, fpCount: newFp, fpr: newFpr },
        { tier: 'Established', txCount: estTx, fpCount: estFp, fpr: estFpr },
      ]
    };
  }, [newTx, newFp, estTx, estFp]);

  const runEval = () => {
    setIsEvaluating(true);
    // Simulate running evaluation of the cohort models and updating logs
    setTimeout(() => {
      setIsEvaluating(false);
      // Slightly fluctuate history or reset back to baseline to show clean re-eval
      setHistory(prev => {
        return prev.map(h => ({
          ...h,
          gap: Math.max(0.5, h.gap + (Math.random() - 0.5) * 0.2)
        }));
      });
    }, 1500);
  };

  if (!mounted) return null;

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 className="text-gradient" style={{ fontSize: '1.875rem', fontWeight: 700 }}>Fairness Monitoring</h1>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginTop: '8px' }}>
            <span className="badge" style={{ background: 'var(--accent-blue)', color: 'white' }}>DPDP Compliant</span>
            <span style={{ color: 'var(--text-secondary)', fontSize: '0.875rem' }}>Automated bias detection across cohorts</span>
          </div>
        </div>
        <button className="btn btn-primary" onClick={runEval} disabled={isEvaluating}>
          {isEvaluating ? 'Evaluating...' : 'Run Fairness Eval'}
        </button>
      </div>

      {/* Cohort Comparison */}
      <div className="glass" style={{ padding: '24px', display: 'flex', alignItems: 'stretch', gap: '24px' }}>
        <div style={{ flex: 1, textAlign: 'center', padding: '16px', background: 'var(--surface-elevated)', borderRadius: '8px' }}>
          <div style={{ color: 'var(--text-secondary)', marginBottom: '8px' }}>New Sellers (&lt;90 days)</div>
          <div style={{ fontSize: '3rem', fontWeight: 700 }}>{(liveMetrics.newSellers.fpr * 100).toFixed(2)}%</div>
          <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>False Positive Rate (FPR)</div>
        </div>
        
        <div style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center', alignItems: 'center' }}>
          <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '4px' }}>Disparity Gap</div>
          <div style={{ 
            fontSize: '1.5rem', fontWeight: 700, 
            color: liveMetrics.gap > 2.0 ? 'var(--accent-red)' : 'var(--accent-green)',
            background: 'var(--surface-color)', padding: '8px 16px', borderRadius: '24px', border: '1px solid var(--border-color)',
            transition: 'color 0.3s ease'
          }}>
            {liveMetrics.gap.toFixed(2)}pp
          </div>
        </div>

        <div style={{ flex: 1, textAlign: 'center', padding: '16px', background: 'var(--surface-elevated)', borderRadius: '8px' }}>
          <div style={{ color: 'var(--text-secondary)', marginBottom: '8px' }}>Established Sellers</div>
          <div style={{ fontSize: '3rem', fontWeight: 700 }}>{(liveMetrics.establishedSellers.fpr * 100).toFixed(2)}%</div>
          <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>False Positive Rate (FPR)</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        {/* Table Cohorts Breakdown */}
        <div className="glass" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '16px' }}>Cohort Breakdown</h3>
          <table>
            <thead>
              <tr>
                <th>Cohort</th>
                <th>Volume</th>
                <th>FPs</th>
                <th>FPR %</th>
              </tr>
            </thead>
            <tbody>
              {liveMetrics.tiers.map((tier, i) => (
                <tr key={i} className="animate-slide-up">
                  <td style={{ fontWeight: 500 }}>{tier.tier}</td>
                  <td>{tier.txCount.toLocaleString()}</td>
                  <td>{tier.fpCount.toLocaleString()}</td>
                  <td>{(tier.fpr * 100).toFixed(2)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        
        {/* Historical Gap Bar Chart */}
        <div className="glass" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '16px' }}>Historical Gap (7d)</h3>
          <div style={{ height: '200px', display: 'flex', alignItems: 'flex-end', gap: '8px', padding: '20px 0 0' }}>
            {history.map((pt, i) => (
              <div key={i} style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '8px', height: '100%', justifyContent: 'flex-end' }}>
                <div style={{ 
                  width: '100%', 
                  height: `${Math.min(100, (pt.gap / 3.0) * 100)}%`, 
                  background: pt.gap > 2.0 ? 'var(--accent-red)' : 'var(--accent-green)',
                  borderRadius: '4px 4px 0 0',
                  opacity: 0.8,
                  transition: 'height 0.4s ease'
                }}></div>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{pt.date.split('-')[2]}</div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: '16px', fontSize: '0.875rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
            Target threshold: &lt; 2.0pp difference (Demographic Parity)
          </div>
        </div>
      </div>
    </div>
  );
}
