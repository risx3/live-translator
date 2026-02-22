import { useCallback, useRef, useState } from "react";

const SAMPLE_RATE = 16_000;
const WORKLET_URL = "/audio-processor.worklet.js";

interface UseAudioCaptureReturn {
  isCapturing: boolean;
  start: (onChunk: (buffer: ArrayBuffer) => void) => Promise<void>;
  stop: () => void;
  error: string | null;
}

export function useAudioCapture(): UseAudioCaptureReturn {
  const [isCapturing, setIsCapturing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const contextRef = useRef<AudioContext | null>(null);
  const workletNodeRef = useRef<AudioWorkletNode | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const start = useCallback(async (onChunk: (buffer: ArrayBuffer) => void) => {
    setError(null);
    try {
      // Request microphone with target sample rate
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: {
          sampleRate: SAMPLE_RATE,
          channelCount: 1,
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      });
      streamRef.current = stream;

      const context = new AudioContext({ sampleRate: SAMPLE_RATE });
      contextRef.current = context;

      // Load AudioWorklet module (must be served as a static file, not bundled)
      await context.audioWorklet.addModule(WORKLET_URL);

      const source = context.createMediaStreamSource(stream);
      const workletNode = new AudioWorkletNode(context, "audio-processor");
      workletNodeRef.current = workletNode;

      workletNode.port.onmessage = (event: MessageEvent<ArrayBuffer>) => {
        onChunk(event.data);
      };

      // Signal worklet to start buffering
      workletNode.port.postMessage("start");

      source.connect(workletNode);
      // Do NOT connect workletNode to destination (avoid feedback)

      setIsCapturing(true);
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setError(msg);
    }
  }, []);

  const stop = useCallback(() => {
    workletNodeRef.current?.port.postMessage("stop");
    workletNodeRef.current?.disconnect();
    workletNodeRef.current = null;

    contextRef.current?.close();
    contextRef.current = null;

    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;

    setIsCapturing(false);
  }, []);

  return { isCapturing, start, stop, error };
}
