import React from "react";
import { WSStatus } from "../hooks/useWebSocket";

interface Props {
  wsStatus: WSStatus;
  serverState: string;
  modelsLoaded: boolean;
}

const STATUS_COLORS: Record<WSStatus, string> = {
  connecting: "#f59e0b",
  open: "#10b981",
  closed: "#6b7280",
  error: "#ef4444",
};

const STATUS_LABELS: Record<WSStatus, string> = {
  connecting: "Connecting…",
  open: "Connected",
  closed: "Disconnected",
  error: "Connection Error",
};

export const StatusBar: React.FC<Props> = ({ wsStatus, serverState, modelsLoaded }) => {
  const color = STATUS_COLORS[wsStatus];
  const label = STATUS_LABELS[wsStatus];

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "12px",
        padding: "8px 16px",
        background: "#1f2937",
        borderRadius: "8px",
        fontSize: "13px",
        color: "#d1d5db",
      }}
    >
      {/* WS indicator */}
      <span
        style={{
          display: "inline-block",
          width: "10px",
          height: "10px",
          borderRadius: "50%",
          background: color,
          flexShrink: 0,
        }}
      />
      <span>{label}</span>

      {wsStatus === "open" && (
        <>
          <span style={{ color: "#4b5563" }}>|</span>
          <span>
            Server:{" "}
            <strong style={{ color: serverState === "listening" ? "#10b981" : "#93c5fd" }}>
              {serverState}
            </strong>
          </span>
          <span style={{ color: "#4b5563" }}>|</span>
          <span>
            Models:{" "}
            <strong style={{ color: modelsLoaded ? "#10b981" : "#f59e0b" }}>
              {modelsLoaded ? "Ready" : "Loading…"}
            </strong>
          </span>
        </>
      )}
    </div>
  );
};
