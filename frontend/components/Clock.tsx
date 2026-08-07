"use client";
import { useEffect, useState } from 'react';

export default function Clock() {
  const [time, setTime] = useState<Date | null>(null);

  useEffect(() => {
    // Set initial time on client mount
    setTime(new Date());

    // Update time every second
    const interval = setInterval(() => {
      setTime(new Date());
    }, 1000);

    return () => clearInterval(interval);
  }, []);

  // Avoid Next.js server-side hydration mismatch
  if (!time) {
    return (
      <div style={{ display: 'flex', alignItems: 'center', gap: '16px', opacity: 0.5 }}>
        <span>Loading time...</span>
      </div>
    );
  }

  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
      <span>{time.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })}</span>
      <span style={{ background: 'var(--surface-elevated)', width: '1px', height: '16px' }}></span>
      <span style={{ fontFamily: 'monospace' }}>
        {time.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
      </span>
    </div>
  );
}
