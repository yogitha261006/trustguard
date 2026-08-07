import type { Metadata } from "next";
import "./globals.css";
import Link from 'next/link';

export const metadata: Metadata = {
  title: "TrustGuard | AI Trust & Safety Platform",
  description: "Multi-agent autonomous Trust & Safety decisioning platform",
};

function ShieldIcon() {
  return (
    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ color: 'var(--accent-blue)' }}>
      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path>
    </svg>
  );
}

function NavIcon({ name }: { name: string }) {
  switch (name) {
    case 'Dashboard':
      return <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="7"></rect><rect x="14" y="3" width="7" height="7"></rect><rect x="14" y="14" width="7" height="7"></rect><rect x="3" y="14" width="7" height="7"></rect></svg>;
    case 'Audit Trail':
      return <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>;
    case 'Fairness':
      return <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 2v20"></path><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>;
    case 'Cost Analytics':
      return <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><line x1="12" y1="1" x2="12" y2="23"></line><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>;
    default:
      return null;
  }
}

import ThemeToggle from "../components/ThemeToggle";
import Clock from "../components/Clock";

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>
        <div className="layout">
          <aside className="sidebar">
            <div style={{ display: 'flex', alignItems: 'center', gap: '12px', marginBottom: '40px' }}>
              <ShieldIcon />
              <h1 style={{ fontSize: '1.25rem', fontWeight: 700, letterSpacing: '-0.025em' }}>TrustGuard</h1>
            </div>

            <nav style={{ display: 'flex', flexDirection: 'column', gap: '8px', flex: 1 }}>
              {[
                { name: 'Dashboard', path: '/' },
                { name: 'Audit Trail', path: '/audit' },
                { name: 'Fairness', path: '/fairness' },
                { name: 'Cost Analytics', path: '/cost' }
              ].map(item => (
                <Link key={item.path} href={item.path} className="nav-link" style={{
                  display: 'flex', alignItems: 'center', gap: '12px', padding: '10px 12px',
                  borderRadius: '8px', color: 'var(--text-secondary)',
                  transition: 'all 0.2s ease',
                  textDecoration: 'none'
                }}>
                  <NavIcon name={item.name} />
                  <span style={{ fontWeight: 500 }}>{item.name}</span>
                </Link>
              ))}
            </nav>

            <div style={{ marginTop: 'auto', paddingTop: '20px', borderTop: '1px solid var(--border-color)', fontSize: '0.75rem', color: 'var(--text-secondary)', textAlign: 'center' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '6px' }}>
                <span className="pulse-dot green" style={{ width: '6px', height: '6px' }}></span>
                System Online
              </div>
              <div style={{ marginTop: '8px', opacity: 0.7 }}>Powered by LangGraph</div>
            </div>
          </aside>

          <main className="main-content">
            <header className="topbar">
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'var(--surface-elevated)', padding: '4px 12px', borderRadius: '16px', fontSize: '0.875rem' }}>
                  <span>🇮🇳</span>
                  <span style={{ fontWeight: 500 }}>ap-south-1</span>
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '16px', fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                <Clock />
                <span style={{ background: 'var(--surface-elevated)', width: '1px', height: '16px' }}></span>
                <ThemeToggle />
              </div>
            </header>
            <div className="page-content">
              {children}
            </div>
          </main>
        </div>
      </body>
    </html>
  );
}
