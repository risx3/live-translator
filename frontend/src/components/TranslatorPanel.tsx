import React, { useCallback, useEffect, useRef, useState } from "react";
import { useAudioCapture } from "../hooks/useAudioCapture";
import { useWebSocket } from "../hooks/useWebSocket";
import { LanguageInfo, TranscriptMessage } from "../types/messages";
import { AudioControls } from "./AudioControls";
import { DEFAULT_LANGUAGES, LanguageSelector } from "./LanguageSelector";
import { StatusBar } from "./StatusBar";
import { TranscriptDisplay, TranscriptEntry } from "./TranscriptDisplay";
import { TranslationDisplay, TranslationEntry } from "./TranslationDisplay";

export const TranslatorPanel: React.FC = () => {
  const { status: wsStatus, sendBinary, sendJSON, lastMessage } = useWebSocket();
  const { isCapturing, start: startCapture, stop: stopCapture, error: captureError } = useAudioCapture();

  const [serverState, setServerState] = useState("ready");
  const [modelsLoaded, setModelsLoaded] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [transcripts, setTranscripts] = useState<TranscriptEntry[]>([]);
  const [translations, setTranslations] = useState<TranslationEntry[]>([]);
  const [selectedLanguage, setSelectedLanguage] = useState("hi");
  const [availableLanguages, setAvailableLanguages] = useState<LanguageInfo[]>(DEFAULT_LANGUAGES);

  const pendingIdRef = useRef<string | null>(null);

  // Derive display name for currently selected language
  const selectedLangName =
    availableLanguages.find((l) => l.code === selectedLanguage)?.name ?? "Hindi";

  // Handle incoming WebSocket messages
  useEffect(() => {
    if (!lastMessage) return;

    switch (lastMessage.type) {
      case "languages":
        if (lastMessage.languages.length > 0) {
          setAvailableLanguages(lastMessage.languages);
        }
        break;

      case "status":
        setServerState(lastMessage.state);
        setModelsLoaded(lastMessage.models_loaded);
        break;

      case "partial":
        setIsProcessing(true);
        pendingIdRef.current = lastMessage.chunk_id;
        setTranscripts((prev) => {
          const alreadyHas = prev.some((e) => e.id === lastMessage.chunk_id);
          if (alreadyHas) return prev;
          return [...prev, { id: lastMessage.chunk_id, text: "…", isPending: true }];
        });
        break;

      case "transcript": {
        const msg = lastMessage as TranscriptMessage;
        setIsProcessing(false);
        pendingIdRef.current = null;

        setTranscripts((prev) => {
          const idx = prev.findIndex((e) => e.id === msg.chunk_id);
          const entry: TranscriptEntry = { id: msg.chunk_id, text: msg.original, isPending: false };
          if (idx >= 0) {
            const next = [...prev];
            next[idx] = entry;
            return next;
          }
          return [...prev, entry];
        });

        setTranslations((prev) => [
          ...prev,
          { id: msg.chunk_id, text: msg.translated },
        ]);
        break;
      }

      case "error":
        setIsProcessing(false);
        console.error("Server error:", lastMessage.message);
        break;
    }
  }, [lastMessage]);

  const handleStart = useCallback(async () => {
    if (wsStatus !== "open") return;
    sendJSON({ type: "start", language: selectedLanguage });
    await startCapture((buffer: ArrayBuffer) => {
      sendBinary(buffer);
    });
  }, [wsStatus, sendJSON, startCapture, sendBinary, selectedLanguage]);

  const handleStop = useCallback(() => {
    stopCapture();
    sendJSON({ type: "stop" });
    setIsProcessing(false);
  }, [stopCapture, sendJSON]);

  const canStart = wsStatus === "open" && modelsLoaded && !isCapturing;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap: "20px",
        width: "100%",
        maxWidth: "900px",
        margin: "0 auto",
      }}
    >
      <StatusBar
        wsStatus={wsStatus}
        serverState={serverState}
        modelsLoaded={modelsLoaded}
      />

      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          gap: "20px",
          flexWrap: "wrap",
        }}
      >
        <LanguageSelector
          languages={availableLanguages}
          selected={selectedLanguage}
          disabled={isCapturing}
          onChange={setSelectedLanguage}
        />

        <AudioControls
          isRecording={isCapturing}
          disabled={!canStart}
          onStart={handleStart}
          onStop={handleStop}
        />
      </div>

      {captureError && (
        <div
          style={{
            padding: "12px 16px",
            background: "#450a0a",
            border: "1px solid #dc2626",
            borderRadius: "8px",
            color: "#fca5a5",
            fontSize: "14px",
          }}
        >
          Microphone error: {captureError}
        </div>
      )}

      <div style={{ display: "flex", gap: "16px" }}>
        <TranscriptDisplay
          entries={transcripts}
          isProcessing={isProcessing}
          langCode={selectedLanguage}
          langName={selectedLangName}
        />
        <TranslationDisplay entries={translations} />
      </div>

      {transcripts.length > 0 && (
        <div style={{ textAlign: "center" }}>
          <button
            onClick={() => {
              setTranscripts([]);
              setTranslations([]);
            }}
            style={{
              padding: "6px 20px",
              fontSize: "13px",
              background: "transparent",
              color: "#6b7280",
              border: "1px solid #374151",
              borderRadius: "6px",
              cursor: "pointer",
            }}
          >
            Clear
          </button>
        </div>
      )}
    </div>
  );
};
