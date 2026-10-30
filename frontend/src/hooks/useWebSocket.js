import { useEffect, useRef, useState } from 'react';

export function useWebSocket() {
  const [snapshot, setSnapshot] = useState(null);
  const [connection, setConnection] = useState('connecting');
  const lastMessage = useRef(0);
  useEffect(() => {
    let socket, retry, watchdog, disposed = false, attempts = 0;
    function connect() {
      setConnection(attempts ? 'reconnecting' : 'connecting');
      socket = new WebSocket((location.protocol === 'https:' ? 'wss://' : 'ws://') + location.host + '/ws/live');
      socket.onopen = () => { attempts = 0; lastMessage.current = Date.now(); setConnection('connected'); };
      socket.onmessage = event => {
        try {
          const data = JSON.parse(event.data);
          if (!Array.isArray(data.targets) || !data.status) return;
          lastMessage.current = Date.now();
          setConnection('connected');
          setSnapshot(data);
        } catch { setConnection('invalid data'); }
      };
      socket.onerror = () => socket.close();
      socket.onclose = () => {
        if (disposed) return;
        setConnection('reconnecting');
        retry = setTimeout(connect, Math.min(15000, 1000 * 2 ** attempts++) + Math.random()*300);
      };
    }
    connect();
    watchdog = setInterval(() => {
      if (socket?.readyState === WebSocket.OPEN && Date.now()-lastMessage.current > 6000) setConnection('stale');
    }, 1000);
    return () => { disposed = true; clearTimeout(retry); clearInterval(watchdog); socket?.close(); };
  }, []);
  return { snapshot, setSnapshot, connection };
}

