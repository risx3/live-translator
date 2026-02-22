import React from "react";
import { TranslatorPanel } from "./components/TranslatorPanel";

const App: React.FC = () => {
  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#0f172a",
        color: "#f1f5f9",
        fontFamily:
          '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
        padding: "32px 16px",
        boxSizing: "border-box",
      }}
    >
      <header style={{ textAlign: "center", marginBottom: "32px" }}>
        <h1
          style={{
            margin: "0 0 8px",
            fontSize: "28px",
            fontWeight: 700,
            background: "linear-gradient(135deg, #2563eb, #7c3aed)",
            WebkitBackgroundClip: "text",
            WebkitTextFillColor: "transparent",
          }}
        >
          Live Translator
        </h1>
        <p style={{ margin: 0, color: "#64748b", fontSize: "15px" }}>
          Hindi → English · Real-time · Offline
        </p>
      </header>

      <TranslatorPanel />
    </div>
  );
};

export default App;
