import { useEffect, useState } from "react";

// Placeholder shell. Guard view and admin view are built in Phase 1-2 (PRD sections 6.2, 6.3).
export default function App() {
  const [apiStatus, setApiStatus] = useState("checking...");

  useEffect(() => {
    fetch("/api/health")
      .then((r) => r.json())
      .then((d) => setApiStatus(d.status))
      .catch(() => setApiStatus("unreachable"));
  }, []);

  return (
    <main style={{ fontFamily: "system-ui", padding: 24 }}>
      <h1>Gate Vehicle Entry System</h1>
      <p>API status: {apiStatus}</p>
    </main>
  );
}
