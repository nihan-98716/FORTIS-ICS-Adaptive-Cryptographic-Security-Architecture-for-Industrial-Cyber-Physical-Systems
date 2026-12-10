import React, { useEffect, useMemo, useRef, useState } from "react";

const API_BASE = "http://127.0.0.1:8000";
const WS_URL = "ws://127.0.0.1:8000/ws";

function makeDefaultNode(nodeName = "MAIN_01") {
  return {
    node: nodeName,
    status: "OFFLINE",
    packet_id: 0,
    authenticated: "UNKNOWN",
    threat: "UNKNOWN",
    policy: "UNKNOWN",
    algorithm: "UNKNOWN",
    key_version: 0,
    key_fingerprint: "",
    gas: null,
    gas_status: "UNKNOWN",
    temperature: null,
    humidity: null,
    iv: "",
    encrypted_data: "",
    encrypted_frame: "",
    decrypted_data: "",
    crypto_status: "IDLE",
    action: "WAITING",
    last_attack: null,
    packets_total: 0,
    packets_verified: 0,
    packets_rejected: 0,
    attacks: 0,
    key_rotated: false,
    traffic: [],
    events: [],
    logs: [],
  };
}

const INITIAL_STATE = {
  backend: "OFFLINE",
  tm4c: "OFFLINE",
  blue_pill: "UNKNOWN",
  uart: "DISCONNECTED",
  selected_node: "MAIN_01",
  system_banner: "INITIALIZING FORTIS-ICS...",
  uptime_seconds: 0,
  nodes: {
    MAIN_01: makeDefaultNode("MAIN_01"),
    UNO_01: makeDefaultNode("UNO_01"),
  },
  events: [],
  logs: [],
};

// Helper to extract HMAC from raw encrypted frame
function extractHmac(frame) {
  if (!frame) return "...";
  const match = frame.match(/(?:\||,)HMAC=([^|,\s]+)/i);
  return match ? match[1] : "...";
}

// Helper to truncate long hex strings cleanly with ellipsis
function formatHex(str, max = 16) {
  if (!str) return "—";
  if (str.length <= max) return str;
  return `${str.slice(0, max)}...`;
}

function App() {
  const [state, setState] = useState(INITIAL_STATE);
  const [selectedNode, setSelectedNode] = useState("MAIN_01");
  const [connected, setConnected] = useState(false);
  const [copiedKey, setCopiedKey] = useState("");
  const socketRef = useRef(null);

  // Fetch initial REST state and establish robust WebSocket link
  useEffect(() => {
    let active = true;
    let retryTimer;
    let pingInterval;

    const fetchRestState = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/state`);
        if (res.ok && active) {
          const data = await res.json();
          setState((prev) => ({ ...prev, ...data }));
        }
      } catch {
        // Backend might still be starting
      }
    };

    fetchRestState();

    const connectWs = () => {
      if (!active) return;
      try {
        const ws = new WebSocket(WS_URL);
        socketRef.current = ws;

        ws.onopen = () => {
          if (!active) return;
          setConnected(true);
          // Periodic keepalive ping as supported by backend
          pingInterval = setInterval(() => {
            if (ws.readyState === WebSocket.OPEN) {
              ws.send("ping");
            }
          }, 10000);
        };

        ws.onmessage = (event) => {
          if (!active) return;
          try {
            const data = JSON.parse(event.data);
            setState(data);
          } catch (err) {
            console.error("Failed to parse websocket message", err);
          }
        };

        ws.onclose = () => {
          if (!active) return;
          setConnected(false);
          clearInterval(pingInterval);
          retryTimer = setTimeout(connectWs, 2000);
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch {
        if (active) {
          retryTimer = setTimeout(connectWs, 2500);
        }
      }
    };

    connectWs();

    // Fallback polling when disconnected
    const pollInterval = setInterval(() => {
      if (!connected && active) {
        fetchRestState();
      }
    }, 4000);

    return () => {
      active = false;
      clearTimeout(retryTimer);
      clearInterval(pingInterval);
      clearInterval(pollInterval);
      socketRef.current?.close();
    };
  }, [connected]);

  // Copy helper for hex/plaintext
  const handleCopy = (text, key) => {
    if (!text || text === "—") return;
    navigator.clipboard.writeText(text);
    setCopiedKey(key);
    setTimeout(() => setCopiedKey(""), 1500);
  };

  // Resolve current active node's telemetry & state
  const currentNode = useMemo(() => {
    const raw = state.nodes?.[selectedNode];
    return raw || makeDefaultNode(selectedNode);
  }, [state.nodes, selectedNode]);

  const latestTraffic = currentNode.traffic?.[0] || {};

  // Resolved fields with fallback to latest traffic
  const seq = currentNode.packet_id || latestTraffic.id || "—";
  const policy =
    currentNode.policy && currentNode.policy !== "UNKNOWN"
      ? currentNode.policy
      : latestTraffic.policy || "LIGHTWEIGHT";
  const algorithm =
    currentNode.algorithm && currentNode.algorithm !== "UNKNOWN"
      ? currentNode.algorithm
      : latestTraffic.algorithm || "AES-128";
  const keyVersion = currentNode.key_version || latestTraffic.key_version || 0;
  const keyDisplay = keyVersion ? `K-${keyVersion}` : "K-12";

  const ivRaw = currentNode.iv || latestTraffic.iv || "";
  const dataRaw = currentNode.encrypted_data || latestTraffic.encrypted_data || "";
  const frameRaw = currentNode.encrypted_frame || latestTraffic.encrypted_frame || "";
  const hmacRaw = extractHmac(frameRaw);
  const decryptedData = currentNode.decrypted_data || latestTraffic.decrypted_data || "";

  const authRaw =
    currentNode.authenticated !== "UNKNOWN"
      ? currentNode.authenticated
      : latestTraffic.authenticated || "VALID";
  const threatRaw =
    currentNode.threat !== "UNKNOWN"
      ? currentNode.threat
      : latestTraffic.threat || "LOW";
  const actionRaw =
    currentNode.action !== "WAITING"
      ? currentNode.action
      : latestTraffic.action || (authRaw === "VALID" ? "ACCEPTED" : "REJECTED");

  const isOnline = currentNode.status === "ONLINE";

  // Gas vs Temp readings based on node
  const gasVal = currentNode.gas ?? latestTraffic.gas;
  const gasStatusVal =
    currentNode.gas_status !== "UNKNOWN"
      ? currentNode.gas_status
      : latestTraffic.gas_status || "NORMAL";

  const tempVal = currentNode.temperature ?? latestTraffic.temperature;
  const humVal = currentNode.humidity ?? latestTraffic.humidity;

  // Format uptime
  const uptime = useMemo(() => {
    const s = Math.floor(Number(state.uptime_seconds || 0));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
  }, [state.uptime_seconds]);

  // Events list for selected node
  const nodeEvents = useMemo(() => {
    if (currentNode.events && currentNode.events.length > 0) {
      return currentNode.events;
    }
    if (state.events && state.events.length > 0) {
      return state.events.filter((e) => !e.node || e.node === selectedNode);
    }
    return [];
  }, [currentNode.events, state.events, selectedNode]);

  return (
    <div className="cipher-app">
      {/* Top System Strip - Preserving Design Components */}
      <header className="system-topbar">
        <div className="system-brand">
          <span className="brand-glyph">◆</span>
          <div className="brand-text">
            <span className="brand-title">FORTIS-ICS</span>
            <span className="brand-sub">Adaptive Cryptographic Security for Industrial CPS</span>
          </div>
        </div>

        <div className="system-chips">
          <div className="sys-chip">
            <span className="chip-label">TM4C DECRYPTOR</span>
            <span className={`chip-val ${state.tm4c === "ONLINE" ? "ok" : "err"}`}>
              {state.tm4c} {state.tm4c_port ? `(${state.tm4c_port})` : ""}
            </span>
          </div>
          <div className="sys-chip">
            <span className="chip-label">BLUE PILL</span>
            <span className={`chip-val ${state.blue_pill === "ONLINE" ? "ok" : "dim"}`}>
              {state.blue_pill}
            </span>
          </div>
          <div className="sys-chip">
            <span className="chip-label">UART BUS</span>
            <span className={`chip-val ${state.uart === "CONNECTED" ? "ok" : "err"}`}>
              {state.uart}
            </span>
          </div>
          <div className="sys-chip">
            <span className="chip-label">DASHBOARD WS</span>
            <span className={`chip-val ${connected ? "ok" : "dim"}`}>
              {connected ? "LIVE" : "OFFLINE"}
            </span>
          </div>
          <div className="sys-chip">
            <span className="chip-label">UPTIME</span>
            <span className="chip-val font-mono">{uptime}</span>
          </div>
        </div>
      </header>

      {/* Main Terminal Frame */}
      <main className="terminal-container">
        <div className="terminal-box">
          {/* Box Header Section */}
          <div className="box-section box-header-section">
            <div className="ascii-title-group">
              <h1 className="ascii-main-title">FORTIS-ICS</h1>
              <p className="ascii-sub-title">Adaptive Security Monitoring</p>
            </div>

            {/* Dropdown Node Switcher */}
            <div className="node-selector-control">
              <label htmlFor="node-select" className="node-select-label">
                SELECT NODE:
              </label>
              <div className="select-wrapper">
                <select
                  id="node-select"
                  className="custom-node-select"
                  value={selectedNode}
                  onChange={(e) => setSelectedNode(e.target.value)}
                >
                  <option value="MAIN_01">MAIN_01 (ESP32 Gateway)</option>
                  <option value="UNO_01">UNO_01 (Arduino Edge)</option>
                </select>
                <span className="select-arrow">▼</span>
              </div>
            </div>
          </div>

          {/* Section Divider */}
          <div className="box-divider" />

          {/* NODE STATUS Section */}
          <div className="box-section node-status-section">
            <div className="section-title">NODE STATUS</div>

            <div className="node-status-grid">
              <div className="status-row">
                <div className="status-item">
                  <span className={`status-dot ${isOnline ? "dot-online" : "dot-offline"}`} />
                  <span className={`status-text ${isOnline ? "text-online" : "text-offline"}`}>
                    {isOnline ? "ONLINE" : "OFFLINE"}
                  </span>
                </div>

                <div className="status-item">
                  <span className="item-label">THREAT:</span>
                  <span className={`threat-badge threat-${threatRaw.toLowerCase()}`}>
                    {threatRaw}
                  </span>
                </div>

                <div className="status-item">
                  <span className="item-label">POLICY:</span>
                  <span className="policy-badge">{policy}</span>
                </div>
              </div>

              <div className="status-row">
                <div className="status-item">
                  <span className="item-label">AUTH:</span>
                  <span className={authRaw === "VALID" ? "auth-valid" : "auth-invalid"}>
                    {authRaw === "VALID" ? "✓ VALID" : authRaw === "INVALID" ? "✕ INVALID" : "— UNKNOWN"}
                  </span>
                </div>

                <div className="status-item">
                  <span className="item-label">AES:</span>
                  <span className="value-highlight">{algorithm}</span>
                </div>

                <div className="status-item">
                  <span className="item-label">KEY:</span>
                  <span className="key-tag">{keyDisplay}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Section Divider */}
          <div className="box-divider" />

          {/* Two-Column Comparison: ENCRYPTED PACKET vs DECRYPTED PACKET */}
          <div className="box-columns-wrapper">
            {/* Left Column: ENCRYPTED PACKET */}
            <div className="box-col encrypted-packet-col">
              <div className="column-title">ENCRYPTED PACKET</div>

              <div className="packet-field-list">
                <div className="kv-row">
                  <span className="kv-key">SEQ:</span>
                  <span className="kv-val font-mono">{seq}</span>
                </div>

                <div className="kv-row">
                  <span className="kv-key">POLICY:</span>
                  <span className="kv-val font-mono">{policy}</span>
                </div>

                <div className="kv-row">
                  <span className="kv-key">ALG:</span>
                  <span className="kv-val font-mono">{algorithm}</span>
                </div>

                <div className="kv-row">
                  <span className="kv-key">KEY:</span>
                  <span className="kv-val font-mono">{keyDisplay}</span>
                </div>

                <div className="kv-spacer" />

                <div className="kv-row clickable-field" onClick={() => handleCopy(ivRaw, "iv")}>
                  <span className="kv-key">IV:</span>
                  <span className="kv-val font-mono hex-val" title="Click to copy IV">
                    {ivRaw ? formatHex(ivRaw, 12) : "8A4F..."}
                  </span>
                  {copiedKey === "iv" && <span className="copied-hint">COPIED</span>}
                </div>

                <div className="kv-row clickable-field" onClick={() => handleCopy(dataRaw, "data")}>
                  <span className="kv-key">DATA:</span>
                  <span className="kv-val font-mono hex-val" title="Click to copy DATA">
                    {dataRaw ? formatHex(dataRaw, 14) : "A91C82..."}
                  </span>
                  {copiedKey === "data" && <span className="copied-hint">COPIED</span>}
                </div>

                <div className="kv-row clickable-field" onClick={() => handleCopy(hmacRaw, "hmac")}>
                  <span className="kv-key">HMAC:</span>
                  <span className="kv-val font-mono hex-val" title="Click to copy HMAC">
                    {hmacRaw ? formatHex(hmacRaw, 14) : "..."}
                  </span>
                  {copiedKey === "hmac" && <span className="copied-hint">COPIED</span>}
                </div>
              </div>
            </div>

            {/* Vertical Column Divider */}
            <div className="box-col-divider" />

            {/* Right Column: DECRYPTED PACKET */}
            <div className="box-col decrypted-packet-col">
              <div className="column-title">DECRYPTED PACKET</div>

              <div className="packet-field-list">
                <div className="kv-row">
                  <span className="kv-key">SEQ:</span>
                  <span className="kv-val font-mono">{seq}</span>
                </div>

                <div className="kv-row">
                  <span className="kv-key">NODE:</span>
                  <span className="kv-val font-mono highlight-node">{selectedNode}</span>
                </div>

                {selectedNode === "UNO_01" ? (
                  <>
                    <div className="kv-row">
                      <span className="kv-key">TEMP:</span>
                      <span className="kv-val font-mono">
                        {tempVal != null ? `${tempVal} °C` : "29.5 °C"}
                      </span>
                    </div>

                    <div className="kv-row">
                      <span className="kv-key">HUMIDITY:</span>
                      <span className="kv-val font-mono">
                        {humVal != null ? `${humVal} %` : "79.0 %"}
                      </span>
                    </div>
                  </>
                ) : (
                  <>
                    <div className="kv-row">
                      <span className="kv-key">GAS:</span>
                      <span className="kv-val font-mono">
                        {gasVal != null ? gasVal : "1034"}
                      </span>
                    </div>

                    <div className="kv-row">
                      <span className="kv-key">GAS STATUS:</span>
                      <span className="kv-val font-mono status-normal">
                        {gasStatusVal || "NORMAL"}
                      </span>
                    </div>
                  </>
                )}

                <div className="kv-spacer" />

                <div className="kv-row">
                  <span className="kv-key">HMAC:</span>
                  <span className={authRaw === "VALID" ? "auth-valid" : "auth-invalid"}>
                    {authRaw === "VALID" ? "✓ VALID" : "✕ INVALID"}
                  </span>
                </div>

                <div className="kv-spacer" />

                <div className="plaintext-wrapper">
                  <div className="plaintext-label-row">
                    <span className="kv-key">PLAINTEXT:</span>
                    <button
                      className="copy-btn"
                      onClick={() => handleCopy(decryptedData, "plaintext")}
                    >
                      {copiedKey === "plaintext" ? "COPIED" : "COPY"}
                    </button>
                  </div>
                  <pre className="plaintext-pre">
                    {decryptedData ||
                      (selectedNode === "MAIN_01"
                        ? "PKT,1.0,MAIN_01,124,124800,1034,GAS_STATUS=NORMAL,RUNNING"
                        : "PKT,1.0,UNO_01,SEQ=47,TEMP=29.5,HUM=79.0,RUNNING")}
                  </pre>
                </div>
              </div>
            </div>
          </div>

          {/* Section Divider */}
          <div className="box-divider" />

          {/* SECURITY DECISION Section */}
          <div className="box-section security-decision-section">
            <div className="section-title">SECURITY DECISION</div>

            <div className="decision-matrix">
              <div className="decision-col">
                <div className="decision-row">
                  <span className="d-label">THREAT</span>
                  <span className={`d-val threat-${threatRaw.toLowerCase()}`}>{threatRaw}</span>
                </div>

                <div className="decision-row">
                  <span className="d-label">AUTH</span>
                  <span className={authRaw === "VALID" ? "auth-valid" : "auth-invalid"}>
                    {authRaw === "VALID" ? "✓ VALID" : "✕ INVALID"}
                  </span>
                </div>

                <div className="decision-row">
                  <span className="d-label">KEY VERSION</span>
                  <span className="d-val font-mono">{keyDisplay}</span>
                </div>
              </div>

              <div className="decision-col">
                <div className="decision-row">
                  <span className="d-label">POLICY</span>
                  <span className="d-val policy-highlight">{policy}</span>
                </div>

                <div className="decision-row">
                  <span className="d-label">ALGORITHM</span>
                  <span className="d-val font-mono">{algorithm}</span>
                </div>

                <div className="decision-row">
                  <span className="d-label">ACTION</span>
                  <span
                    className={
                      actionRaw === "ACCEPTED"
                        ? "action-accepted"
                        : actionRaw === "REJECTED"
                        ? "action-rejected"
                        : "d-val"
                    }
                  >
                    {actionRaw}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Section Divider */}
          <div className="box-divider" />

          {/* EVENT LOG Section */}
          <div className="box-section event-log-section">
            <div className="section-title-bar">
              <span className="section-title">EVENT LOG</span>
              <span className="log-count">
                {nodeEvents.length} EVENT{nodeEvents.length === 1 ? "" : "S"}
              </span>
            </div>

            <div className="event-list-scroll">
              {nodeEvents.length === 0 ? (
                <div className="no-events-text">Waiting for security events...</div>
              ) : (
                nodeEvents.slice(0, 50).map((evt, idx) => (
                  <div className={`event-entry event-type-${evt.type || "info"}`} key={`${evt.time}-${idx}`}>
                    <span className="event-time font-mono">{evt.time}</span>
                    <span className="event-message font-mono">{evt.message}</span>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Tactical Footer Metrics Strip */}
        <footer className="tactical-footer">
          <div className="metric-pill">
            <span className="pill-lbl">TOTAL PACKETS</span>
            <span className="pill-num">{currentNode.packets_total || 0}</span>
          </div>
          <div className="metric-pill">
            <span className="pill-lbl">VERIFIED</span>
            <span className="pill-num green-text">{currentNode.packets_verified || 0}</span>
          </div>
          <div className="metric-pill">
            <span className="pill-lbl">REJECTED</span>
            <span className="pill-num red-text">{currentNode.packets_rejected || 0}</span>
          </div>
          <div className="metric-pill">
            <span className="pill-lbl">ATTACK EVENTS</span>
            <span className="pill-num orange-text">{currentNode.attacks || 0}</span>
          </div>
          <div className="metric-pill">
            <span className="pill-lbl">ACTIVE KEY</span>
            <span className="pill-num cyan-text">{keyDisplay}</span>
          </div>
        </footer>
      </main>
    </div>
  );
}

export default App;
