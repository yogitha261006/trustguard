import { useState, useEffect, useRef } from 'react';
import { TrustGuardEvent } from '../types';

export function useSSE(url: string, maxEvents = 50) {
  const [events, setEvents] = useState<TrustGuardEvent[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const eventSourceRef = useRef<EventSource | null>(null);

  useEffect(() => {
    eventSourceRef.current = new EventSource(url);

    eventSourceRef.current.onopen = () => {
      setIsConnected(true);
    };

    eventSourceRef.current.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'connected') return;
        
        setEvents((prevEvents) => {
          const newEvents = [data, ...prevEvents];
          return newEvents.slice(0, maxEvents);
        });
      } catch (e) {
        console.error('Failed to parse SSE data', e);
      }
    };

    eventSourceRef.current.onerror = () => {
      setIsConnected(false);
      eventSourceRef.current?.close();
      
      // Auto-reconnect after 3 seconds
      setTimeout(() => {
        if (!isConnected) {
            // Reconnect logic would go here if we wanted to recreate the EventSource
            // For now, Next.js hot reload might cause issues, so we just let it be disconnected
        }
      }, 3000);
    };

    return () => {
      eventSourceRef.current?.close();
      setIsConnected(false);
    };
  }, [url, maxEvents]);

  return { events, isConnected };
}
