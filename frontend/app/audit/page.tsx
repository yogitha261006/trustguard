"use client";
import { useState, useEffect, useMemo } from 'react';
import { generateAuditEntries } from '@/lib/mockData';
import { AuditEntry } from '@/lib/types';

export default function AuditTrail() {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [mounted, setMounted] = useState(false);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [agentFilter, setAgentFilter] = useState("All Agents");
  const [decisionFilter, setDecisionFilter] = useState("All Decisions");
  const [integrityFilter, setIntegrityFilter] = useState("All Integrity");
  
  // Selected entry for SHAP modal
  const [selectedEntry, setSelectedEntry] = useState<AuditEntry | null>(null);

  const pageSize = 10;

  useEffect(() => {
    // Generate some deterministic data to demonstrate broken entries
    const rawEntries = generateAuditEntries(100);
    
    // Inject at least 2 broken entries to make it easy to find and demo
    if (rawEntries.length > 5) {
      rawEntries[2].chainValid = false; // Page 1 entry
      rawEntries[15].chainValid = false; // Page 2 entry
    }
    
    setEntries(rawEntries);
    setMounted(true);
  }, []);

  // Filtered entries
  const filteredEntries = useMemo(() => {
    return entries.filter(e => {
      // 1. Search filter
      if (search && !e.id.toLowerCase().includes(search.toLowerCase())) return false;
      
      // 2. Agent filter
      if (agentFilter !== "All Agents") {
        const shortAgent = agentFilter.includes("Risk") ? "Risk" : (agentFilter.includes("Auth") ? "Auth" : "Review");
        if (e.agent !== shortAgent) return false;
      }
      
      // 3. Decision filter
      if (decisionFilter !== "All Decisions" && e.decision !== decisionFilter) return false;
      
      // 4. Integrity filter
      if (integrityFilter === "Broken" && e.chainValid) return false;
      if (integrityFilter === "Valid" && !e.chainValid) return false;
      
      return true;
    });
  }, [entries, search, agentFilter, decisionFilter, integrityFilter]);

  // Paginated visible entries
  const paginatedEntries = useMemo(() => {
    const start = (page - 1) * pageSize;
    return filteredEntries.slice(start, start + pageSize);
  }, [filteredEntries, page]);

  // Warning check: are there ANY broken entries in the ENTIRE filtered list?
  const hasBrokenEntry = useMemo(() => {
    return filteredEntries.some(e => !e.chainValid);
  }, [filteredEntries]);

  // Total pages
  const totalPages = Math.ceil(filteredEntries.length / pageSize);

  useEffect(() => {
    // Reset page if filters filter out everything
    if (page > totalPages && totalPages > 0) {
      setPage(totalPages);
    }
  }, [filteredEntries, page, totalPages]);

  if (!mounted) return null;

  return (
    <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: '24px' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <h1 className="text-gradient" style={{ fontSize: '1.875rem', fontWeight: 700 }}>Audit Trail</h1>
          <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>Cryptographically verifiable decision logs</p>
        </div>
      </div>

      {!hasBrokenEntry ? (
        <div className="glass animate-fade-in" style={{ padding: '16px', display: 'flex', alignItems: 'center', gap: '16px', backgroundColor: 'rgba(16, 185, 129, 0.05)', borderColor: 'rgba(16, 185, 129, 0.2)' }}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--accent-green)" strokeWidth="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"></path><polyline points="22 4 12 14.01 9 11.01"></polyline></svg>
          <div>
            <div style={{ fontWeight: 600, color: 'var(--accent-green)' }}>Hash Chain Integrity Verified</div>
            <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>All records in current filter mathematically proven untampered.</div>
          </div>
        </div>
      ) : (
        <div className="glass animate-pulse" style={{ padding: '16px', display: 'flex', alignItems: 'center', gap: '16px', backgroundColor: 'rgba(239, 68, 68, 0.08)', borderColor: 'rgba(239, 68, 68, 0.3)' }}>
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="var(--accent-red)" strokeWidth="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"></path><line x1="12" y1="9" x2="12" y2="13"></line><line x1="12" y1="17" x2="12.01" y2="17"></line></svg>
          <div>
            <div style={{ fontWeight: 600, color: 'var(--accent-red)' }}>Warning: Audit Chain Tampering Detected</div>
            <div style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>One or more historical audit records failed cryptographic chain validation. Filter by "Broken" below to locate them.</div>
          </div>
        </div>
      )}

      <div className="glass" style={{ display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        {/* Filters */}
        <div style={{ padding: '16px', borderBottom: '1px solid var(--border-color)', display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
          <select 
            value={agentFilter} 
            onChange={(e) => setAgentFilter(e.target.value)}
            style={{ background: 'var(--surface-elevated)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '8px 12px', borderRadius: '6px', minWidth: '130px' }}
          >
            <option>All Agents</option>
            <option>Risk Assessment</option>
            <option>Authenticity Review</option>
          </select>
          
          <select 
            value={decisionFilter} 
            onChange={(e) => setDecisionFilter(e.target.value)}
            style={{ background: 'var(--surface-elevated)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '8px 12px', borderRadius: '6px', minWidth: '130px' }}
          >
            <option>All Decisions</option>
            <option>ALLOW</option>
            <option>HOLD</option>
            <option>DENY</option>
          </select>

          <select 
            value={integrityFilter} 
            onChange={(e) => setIntegrityFilter(e.target.value)}
            style={{ background: 'var(--surface-elevated)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '8px 12px', borderRadius: '6px', minWidth: '130px' }}
          >
            <option>All Integrity</option>
            <option>Valid</option>
            <option>Broken</option>
          </select>

          <input 
            type="text" 
            placeholder="Search Tx ID..." 
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ background: 'var(--surface-elevated)', border: '1px solid var(--border-color)', color: 'var(--text-primary)', padding: '8px 12px', borderRadius: '6px', flex: 1, minWidth: '180px' }} 
          />
        </div>

        {/* Table */}
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse' }}>
            <thead>
              <tr>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Audit ID</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Timestamp</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Agent</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Decision</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Confidence</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Model Ver</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}>Integrity</th>
                <th style={{ textAlign: 'left', padding: '12px 16px' }}></th>
              </tr>
            </thead>
            <tbody>
              {paginatedEntries.map((entry) => (
                <tr key={entry.id} style={{ borderBottom: '1px solid var(--border-color)' }}>
                  <td style={{ fontFamily: 'monospace', padding: '12px 16px' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                      {entry.id}
                      <button 
                        onClick={() => navigator.clipboard.writeText(entry.id)} 
                        className="btn-ghost" 
                        title="Copy to clipboard"
                        style={{ padding: '4px', cursor: 'pointer' }}
                      >
                        📋
                      </button>
                    </div>
                  </td>
                  <td style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', padding: '12px 16px' }}>
                    {new Date(entry.timestamp).toLocaleString()}
                  </td>
                  <td style={{ padding: '12px 16px' }}>{entry.agent}</td>
                  <td style={{ padding: '12px 16px' }}>
                    <span className={`badge badge-${entry.decision.toLowerCase()}`}>
                      {entry.decision}
                    </span>
                  </td>
                  <td style={{ padding: '12px 16px' }}>{(entry.confidence).toFixed(1)}%</td>
                  <td style={{ color: 'var(--text-secondary)', padding: '12px 16px' }}>{entry.modelVersion}</td>
                  <td style={{ padding: '12px 16px' }}>
                    {entry.chainValid ? 
                      <span style={{ color: 'var(--accent-green)', fontWeight: 500 }}>✓ Valid</span> : 
                      <span style={{ color: 'var(--accent-red)', fontWeight: 600 }}>⚠ Broken</span>
                    }
                  </td>
                  <td style={{ padding: '12px 16px', textAlign: 'right' }}>
                    <button 
                      onClick={() => setSelectedEntry(entry)}
                      className="btn-ghost" 
                      style={{ fontSize: '0.75rem', padding: '4px 8px', cursor: 'pointer' }}
                    >
                      View SHAP
                    </button>
                  </td>
                </tr>
              ))}
              {paginatedEntries.length === 0 && (
                <tr>
                  <td colSpan={8} style={{ textAlign: 'center', padding: '40px', color: 'var(--text-secondary)' }}>
                    No audit records found matching the active filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        
        {/* Pagination Info & Controls */}
        <div style={{ padding: '16px', borderTop: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', alignItems: 'center', color: 'var(--text-secondary)', fontSize: '0.875rem' }}>
          <span>
            Showing {filteredEntries.length > 0 ? (page - 1) * pageSize + 1 : 0}-
            {Math.min(page * pageSize, filteredEntries.length)} of {filteredEntries.length} entries
          </span>
          <div style={{ display: 'flex', gap: '8px' }}>
            <button 
              className="btn btn-ghost" 
              onClick={() => setPage(p => Math.max(1, p - 1))} 
              disabled={page === 1}
              style={{ cursor: page === 1 ? 'not-allowed' : 'pointer' }}
            >
              Previous
            </button>
            <span style={{ display: 'flex', alignItems: 'center', padding: '0 8px' }}>
              Page {page} of {totalPages || 1}
            </span>
            <button 
              className="btn btn-ghost" 
              onClick={() => setPage(p => Math.min(totalPages, p + 1))} 
              disabled={page === totalPages || totalPages === 0}
              style={{ cursor: (page === totalPages || totalPages === 0) ? 'not-allowed' : 'pointer' }}
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* SHAP Modal Overlay */}
      {selectedEntry && (
        <div 
          style={{
            position: 'fixed',
            top: 0, left: 0, right: 0, bottom: 0,
            background: 'rgba(0, 0, 0, 0.7)',
            backdropFilter: 'blur(5px)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            zIndex: 1000,
            animation: 'fadeIn 0.2s ease-out'
          }} 
          onClick={() => setSelectedEntry(null)}
        >
          <div 
            className="glass" 
            style={{
              width: '90%',
              maxWidth: '500px',
              background: 'var(--surface-color)',
              border: '1px solid var(--border-color)',
              padding: '24px',
              borderRadius: '12px',
              display: 'flex',
              flexDirection: 'column',
              gap: '20px',
              boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.3)'
            }} 
            onClick={(e) => e.stopPropagation()}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <h3 style={{ fontSize: '1.25rem', fontWeight: 650 }}>SHAP Feature Attribution</h3>
              <button 
                className="btn btn-ghost" 
                onClick={() => setSelectedEntry(null)} 
                style={{ padding: '4px', fontSize: '1.25rem', height: '32px', width: '32px', display: 'flex', alignItems: 'center', justifyContent: 'center', borderRadius: '50%' }}
              >
                ✕
              </button>
            </div>
            
            <div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>Audit ID</div>
              <div style={{ fontFamily: 'monospace', fontSize: '1rem', color: 'var(--text-primary)', marginTop: '4px' }}>{selectedEntry.id}</div>
            </div>

            <div>
              <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: '12px' }}>Decision Drivers (SHAP)</div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                {selectedEntry.features && selectedEntry.features.map(f => {
                  const isPositive = f.impact > 0;
                  const absVal = Math.abs(f.impact);
                  const percentage = Math.min(100, Math.round(absVal * 100));

                  return (
                    <div key={f.name}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.875rem', marginBottom: '6px' }}>
                        <span style={{ fontWeight: 500, fontFamily: 'monospace' }}>{f.name}</span>
                        <span style={{ color: isPositive ? 'var(--accent-red)' : 'var(--accent-green)', fontWeight: 600 }}>
                          {isPositive ? '+' : '-'}{absVal.toFixed(3)}
                        </span>
                      </div>
                      <div className="progress-bg" style={{ height: '8px' }}>
                        <div 
                          className="progress-fill" 
                          style={{
                            width: `${percentage}%`,
                            backgroundColor: isPositive ? 'var(--accent-red)' : 'var(--accent-green)',
                          }}
                        ></div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', background: 'var(--surface-elevated)', padding: '12px', borderRadius: '8px', lineHeight: '1.4' }}>
              💡 <strong>Interpretation:</strong> Red (+ positive) bars represent features that increased the risk scoring decision (fraud risk). Green (- negative) bars represent features that decreased the risk score, indicating trusted behavior.
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
