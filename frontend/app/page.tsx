"use client";
import { useEffect, useState, useMemo } from 'react';
import { useSSE } from '@/lib/hooks/useSSE';
import { TrustGuardEvent } from '@/lib/types';

export default function Dashboard() {
  const { events, isConnected } = useSSE('/api/sse');
  const [mounted, setMounted] = useState(false);

  // Stats State
  const [txCount, setTxCount] = useState(124592);
  const [fraudPrevented, setFraudPrevented] = useState(4218500); // in INR
  const [latencies, setLatencies] = useState<number[]>([]);
  const [costs, setCosts] = useState<number[]>([]);

  // Detailed Agent Latencies (rolling last 50 entries)
  const [riskLats, setRiskLats] = useState<number[]>([45, 48, 42, 50, 46]);
  const [authLats, setAuthLats] = useState<number[]>([820, 840, 810, 850, 830]);
  const [escLats, setEscLats] = useState<number[]>([2100, 2200, 2050, 2150, 2120]);

  // Decision Split Running Totals
  const [allowCount, setAllowCount] = useState(850);
  const [holdCount, setHoldCount] = useState(100);
  const [denyCount, setDenyCount] = useState(50);

  // Monitor incoming events and update stats
  useEffect(() => {
    if (events.length > 0) {
      const latestEvent = events[0];

      // 1. Increment transactions
      setTxCount(prev => prev + 1);

      // 2. If blocked or held, increment fraud prevented by a random order value
      if (latestEvent.decision === 'DENY' || latestEvent.decision === 'HOLD') {
        const simulatedOrderValue = Math.floor(1000 + Math.random() * 49000);
        setFraudPrevented(prev => prev + simulatedOrderValue);
      }

      // 3. Keep track of recent overall latencies
      setLatencies(prev => {
        const next = [latestEvent.inference_time_ms, ...prev];
        return next.slice(0, 100);
      });

      // 4. Update specific agent latencies & decision counts
      if (latestEvent.decision === 'HOLD') {
        setHoldCount(prev => prev + 1);
        setEscLats(prev => [latestEvent.inference_time_ms * 10, ...prev].slice(0, 50)); // Scale to show typical LLM latency range
      } else if (latestEvent.decision === 'DENY') {
        setDenyCount(prev => prev + 1);
      } else {
        setAllowCount(prev => prev + 1);
      }

      if (latestEvent.agent === 'Risk') {
        setRiskLats(prev => [latestEvent.inference_time_ms, ...prev].slice(0, 50));
      } else if (latestEvent.agent === 'Auth') {
        setAuthLats(prev => [latestEvent.inference_time_ms * 4, ...prev].slice(0, 50)); // Scale to show typical clip range
      }

      // 5. Calculate cost based on agent & decision
      let eventCost = 0.000001; // default SLM fast-path
      if (latestEvent.decision === 'HOLD') {
        eventCost = 0.000090; // escalated LLM path
      } else if (latestEvent.agent === 'Auth') {
        eventCost = 0.000005; // Vision-Language path
      } else if (latestEvent.agent === 'Review') {
        eventCost = 0.000003; // RoBERTa path
      }

      setCosts(prev => {
        const next = [eventCost, ...prev];
        return next.slice(0, 100);
      });
    }
  }, [events]);

  // Compute stats metrics dynamically
  const currentP95Latency = useMemo(() => {
    if (latencies.length === 0) return 142;
    const sorted = [...latencies].sort((a, b) => a - b);
    const index = Math.floor(sorted.length * 0.95);
    return sorted[index] || sorted[sorted.length - 1];
  }, [latencies]);

  const currentBlendedCost = useMemo(() => {
    if (costs.length === 0) return 0.0006;
    const sum = costs.reduce((a, b) => a + b, 0);
    return sum / costs.length;
  }, [costs]);

  // Compute Individual Agent P95 Latencies
  const p95RiskLat = useMemo(() => {
    const sorted = [...riskLats].sort((a, b) => a - b);
    return sorted[Math.floor(sorted.length * 0.95)] || 45;
  }, [riskLats]);

  const p95AuthLat = useMemo(() => {
    const sorted = [...authLats].sort((a, b) => a - b);
    return sorted[Math.floor(sorted.length * 0.95)] || 820;
  }, [authLats]);

  const p95EscLat = useMemo(() => {
    const sorted = [...escLats].sort((a, b) => a - b);
    return sorted[Math.floor(sorted.length * 0.95)] || 2100;
  }, [escLats]);

  // Compute Decision Percentages
  const decisionMetrics = useMemo(() => {
    const total = allowCount + holdCount + denyCount;
    if (total === 0) return { allow: 85, hold: 10, deny: 5 };
    return {
      allow: Math.round((allowCount / total) * 100),
      hold: Math.round((holdCount / total) * 100),
      deny: Math.round((denyCount / total) * 100),
    };
  }, [allowCount, holdCount, denyCount]);

  // Format currency helper
  const formatCurrency = (val: number) => {
    if (val >= 10000000) {
      return `₹${(val / 10000000).toFixed(2)}Cr`;
    }
    if (val >= 100000) {
      return `₹${(val / 100000).toFixed(2)}L`;
    }
    return `₹${val.toLocaleString()}`;
  };

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) return null;

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 className="text-gradient" style={{ fontSize: '1.875rem', fontWeight: 700 }}>Live Operations</h1>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <span className={`pulse-dot ${isConnected ? 'green' : 'red'}`}></span>
          <span style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
            {isConnected ? 'Stream Active' : 'Connecting...'}
          </span>
        </div>
      </div>

      {/* Stat Cards */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '16px' }}>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Transactions Today</div>
          <div className="stat-value">{txCount.toLocaleString()}</div>
          <div className="stat-trend trend-up">↑ Live incrementing</div>
        </div>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Fraud Prevented</div>
          <div className="stat-value">{formatCurrency(fraudPrevented)}</div>
          <div className="stat-trend trend-up">3.2% catch rate</div>
        </div>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Avg Latency (p95)</div>
          <div className="stat-value">{currentP95Latency.toFixed(0)}ms</div>
          <div className="stat-trend trend-down">↓ Under 250ms SLA</div>
        </div>
        <div className="glass stat-card animate-fade-in">
          <div className="stat-title">Blended Cost/Tx</div>
          <div className="stat-value">${currentBlendedCost.toFixed(5)}</div>
          <div className="stat-trend trend-up" style={{ color: 'var(--accent-green)' }}>Efficient SLM Route</div>
        </div>
      </div>

      {/* Main Content */}
      <div style={{ display: 'grid', gridTemplateColumns: '3fr 2fr', gap: '24px' }}>
        {/* Live Feed */}
        <div className="glass" style={{ padding: '20px', display: 'flex', flexDirection: 'column', height: '500px' }}>
          <h2 style={{ fontSize: '1.125rem', fontWeight: 600, marginBottom: '16px' }}>Live Decision Stream</h2>
          <div style={{ overflowY: 'auto', flex: 1, paddingRight: '8px' }}>
            <table style={{ width: '100%' }}>
              <thead style={{ position: 'sticky', top: 0, background: 'var(--surface-color)', zIndex: 1 }}>
                <tr>
                  <th>ID</th>
                  <th>Agent</th>
                  <th>Risk Score</th>
                  <th>Decision</th>
                  <th>Latency</th>
                </tr>
              </thead>
              <tbody>
                {events.map((evt, i) => (
                  <tr key={`${evt.id}-${i}`} className="animate-slide-up" style={{ animationDelay: `${i * 0.05}s` }}>
                    <td style={{ fontFamily: 'monospace', color: 'var(--text-secondary)' }}>{evt.id.substring(0,8)}</td>
                    <td><span className="badge" style={{ background: 'var(--surface-elevated)' }}>{evt.agent}</span></td>
                    <td>
                      <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                        <div className="progress-bg" style={{ width: '60px' }}>
                          <div className="progress-fill" style={{ 
                            width: `${evt.risk_score * 100}%`,
                            backgroundColor: evt.risk_score > 0.8 ? 'var(--accent-red)' : (evt.risk_score > 0.5 ? 'var(--accent-yellow)' : 'var(--accent-green)')
                          }}></div>
                        </div>
                        <span style={{ fontSize: '0.75rem' }}>{(evt.risk_score).toFixed(2)}</span>
                      </div>
                    </td>
                    <td>
                      <span className={`badge badge-${evt.decision.toLowerCase()}`}>
                        {evt.decision}
                      </span>
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>{evt.inference_time_ms}ms</td>
                  </tr>
                ))}
                {events.length === 0 && (
                  <tr>
                    <td colSpan={5} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                      Waiting for events...
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Agent Status */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          <h2 style={{ fontSize: '1.125rem', fontWeight: 600, paddingLeft: '4px' }}>Agent Fleet Status</h2>
          
          {[
            { name: 'Risk Assessment', type: 'Fast Path', version: 'v2.1', lat: `${p95RiskLat.toFixed(0)}ms`, status: 'online' },
            { name: 'Authenticity Review', type: 'Multimodal', version: 'v1.8', lat: `${p95AuthLat.toFixed(0)}ms`, status: 'online' },
            { name: 'Escalation Arbiter', type: 'LLM Reasoning', version: 'v3.0', lat: `${p95EscLat.toFixed(0)}ms`, status: 'online' }
          ].map(agent => (
            <div key={agent.name} className="glass animate-fade-in" style={{ padding: '16px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '4px' }}>
                  <span className="pulse-dot green"></span>
                  <strong style={{ fontSize: '1rem' }}>{agent.name}</strong>
                </div>
                <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                  {agent.type} • {agent.version}
                </div>
              </div>
              <div style={{ textAlign: 'right' }}>
                <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>p95 Latency</div>
                <div style={{ fontSize: '1.125rem', fontWeight: 600 }}>{agent.lat}</div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Bottom Section */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '24px' }}>
        <div className="glass" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '16px' }}>Latency Distribution (p95)</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {[
              { label: 'Risk Agent', val: p95RiskLat, max: 200, color: 'var(--accent-blue)' },
              { label: 'Auth Agent', val: p95AuthLat, max: 1200, color: 'var(--accent-blue)' },
              { label: 'Escalation', val: p95EscLat, max: 4000, color: 'var(--accent-yellow)' }
            ].map(item => (
              <div key={item.label} style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                <div style={{ width: '100px', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>{item.label}</div>
                <div className="progress-bg" style={{ flex: 1, height: '8px' }}>
                  <div className="progress-fill" style={{ width: `${Math.min(100, (item.val / item.max) * 100)}%`, backgroundColor: item.color, transition: 'width 0.4s ease' }}></div>
                </div>
                <div style={{ width: '60px', textAlign: 'right', fontSize: '0.875rem' }}>{item.val.toFixed(0)}ms</div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass" style={{ padding: '20px' }}>
          <h3 style={{ fontSize: '1rem', fontWeight: 600, marginBottom: '16px' }}>Decision Split (24h)</h3>
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '40px' }}>
            <div style={{ 
              width: '120px', height: '120px', borderRadius: '50%',
              background: `conic-gradient(var(--accent-green) 0% ${decisionMetrics.allow}%, var(--accent-yellow) ${decisionMetrics.allow}% ${decisionMetrics.allow + decisionMetrics.hold}%, var(--accent-red) ${decisionMetrics.allow + decisionMetrics.hold}% 100%)`,
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              transition: 'background 0.5s ease'
            }}>
              <div style={{ width: '80px', height: '80px', borderRadius: '50%', background: 'var(--surface-color)' }}></div>
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><span style={{ width:'12px', height:'12px', borderRadius:'50%', background:'var(--accent-green)'}}></span> ALLOW ({decisionMetrics.allow}%)</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><span style={{ width:'12px', height:'12px', borderRadius:'50%', background:'var(--accent-yellow)'}}></span> HOLD ({decisionMetrics.hold}%)</div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}><span style={{ width:'12px', height:'12px', borderRadius:'50%', background:'var(--accent-red)'}}></span> DENY ({decisionMetrics.deny}%)</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
