import React, { useEffect, useRef } from "react";

export interface TranslationEntry {
  id: string;
  text: string;
}

interface Props {
  entries: TranslationEntry[];
}

export const TranslationDisplay: React.FC<Props> = ({ entries }) => {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries]);

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        background: "#111827",
        borderRadius: "12px",
        padding: "16px",
        minHeight: "300px",
        maxHeight: "400px",
        overflowY: "auto",
      }}
    >
      <h3
        style={{
          margin: "0 0 12px",
          fontSize: "14px",
          fontWeight: 600,
          color: "#6b7280",
          textTransform: "uppercase",
          letterSpacing: "0.1em",
        }}
      >
        English (Translation)
      </h3>

      <div style={{ flex: 1 }}>
        {entries.length === 0 && (
          <p style={{ color: "#4b5563", fontStyle: "italic", fontSize: "14px" }}>
            English translation will appear here…
          </p>
        )}

        {entries.map((entry) => (
          <p
            key={entry.id}
            style={{
              margin: "0 0 8px",
              color: "#bfdbfe",
              fontSize: "16px",
              lineHeight: "1.6",
              animation: "fadeIn 0.3s ease-in",
            }}
          >
            {entry.text}
          </p>
        ))}
      </div>

      <div ref={bottomRef} />
    </div>
  );
};
