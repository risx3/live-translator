import React, { useEffect, useRef } from "react";

export interface TranscriptEntry {
  id: string;
  text: string;
  isPending?: boolean;
}

interface Props {
  entries: TranscriptEntry[];
  isProcessing: boolean;
  langCode: string;
  langName: string;
}

// Per-script Noto font families
const LANG_FONTS: Record<string, string> = {
  hi: '"Noto Sans Devanagari", sans-serif',
  mr: '"Noto Sans Devanagari", sans-serif',
  bn: '"Noto Sans Bengali", sans-serif',
  ta: '"Noto Sans Tamil", sans-serif',
  te: '"Noto Sans Telugu", sans-serif',
  kn: '"Noto Sans Kannada", sans-serif',
  ml: '"Noto Sans Malayalam", sans-serif',
  gu: '"Noto Sans Gujarati", sans-serif',
  pa: '"Noto Sans Gurmukhi", sans-serif',
  ur: '"Noto Sans Arabic", sans-serif',
};

// Urdu is RTL; all others are LTR
const RTL_LANGS = new Set(["ur"]);

export const TranscriptDisplay: React.FC<Props> = ({
  entries,
  isProcessing,
  langCode,
  langName,
}) => {
  const bottomRef = useRef<HTMLDivElement>(null);
  const fontFamily = LANG_FONTS[langCode] ?? "sans-serif";
  const dir = RTL_LANGS.has(langCode) ? "rtl" : "ltr";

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
        {langName} (Original)
      </h3>

      <div style={{ flex: 1 }}>
        {entries.length === 0 && !isProcessing && (
          <p style={{ color: "#4b5563", fontStyle: "italic", fontSize: "14px" }}>
            Speak in {langName} to see transcription here…
          </p>
        )}

        {entries.map((entry) => (
          <p
            key={entry.id}
            lang={langCode}
            dir={dir}
            style={{
              margin: "0 0 8px",
              color: entry.isPending ? "#6b7280" : "#e5e7eb",
              fontSize: "16px",
              lineHeight: "1.7",
              fontFamily,
              opacity: entry.isPending ? 0.7 : 1,
              transition: "color 0.3s",
              textAlign: dir === "rtl" ? "right" : "left",
            }}
          >
            {entry.text}
            {entry.isPending && (
              <span style={{ color: "#4b5563", marginLeft: "4px" }}>…</span>
            )}
          </p>
        ))}

        {isProcessing && (
          <p
            style={{
              color: "#4b5563",
              fontSize: "14px",
              fontStyle: "italic",
              display: "flex",
              alignItems: "center",
              gap: "8px",
            }}
          >
            <span
              style={{
                display: "inline-block",
                width: "8px",
                height: "8px",
                background: "#2563eb",
                borderRadius: "50%",
                animation: "pulse 1s ease-in-out infinite",
              }}
            />
            Processing audio…
          </p>
        )}
      </div>

      <div ref={bottomRef} />
    </div>
  );
};
