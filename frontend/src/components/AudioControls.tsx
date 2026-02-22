import React from "react";

interface Props {
  isRecording: boolean;
  disabled: boolean;
  onStart: () => void;
  onStop: () => void;
}

export const AudioControls: React.FC<Props> = ({ isRecording, disabled, onStart, onStop }) => {
  return (
    <div style={{ display: "flex", justifyContent: "center", gap: "16px" }}>
      {!isRecording ? (
        <button
          onClick={onStart}
          disabled={disabled}
          style={{
            padding: "14px 40px",
            fontSize: "16px",
            fontWeight: 600,
            background: disabled ? "#374151" : "#2563eb",
            color: disabled ? "#9ca3af" : "#fff",
            border: "none",
            borderRadius: "50px",
            cursor: disabled ? "not-allowed" : "pointer",
            transition: "background 0.2s",
            display: "flex",
            alignItems: "center",
            gap: "8px",
          }}
        >
          <span style={{ fontSize: "20px" }}>🎙</span>
          Start Translating
        </button>
      ) : (
        <button
          onClick={onStop}
          style={{
            padding: "14px 40px",
            fontSize: "16px",
            fontWeight: 600,
            background: "#dc2626",
            color: "#fff",
            border: "none",
            borderRadius: "50px",
            cursor: "pointer",
            transition: "background 0.2s",
            display: "flex",
            alignItems: "center",
            gap: "8px",
            animation: "pulse 1.5s ease-in-out infinite",
          }}
        >
          <span style={{ fontSize: "20px" }}>⏹</span>
          Stop
        </button>
      )}
    </div>
  );
};
