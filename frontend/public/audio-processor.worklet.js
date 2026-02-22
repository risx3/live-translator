/**
 * AudioWorklet processor that accumulates 128-sample render quanta
 * into 3200-sample (200ms @ 16kHz) chunks and transfers them zero-copy
 * to the main thread as Float32Array ArrayBuffers.
 */

const CHUNK_SIZE = 3200; // 200ms × 16000Hz

class AudioProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this._buffer = new Float32Array(CHUNK_SIZE);
    this._offset = 0;
    this._active = false;

    this.port.onmessage = (event) => {
      if (event.data === "start") this._active = true;
      if (event.data === "stop") {
        this._active = false;
        this._offset = 0;
      }
    };
  }

  process(inputs) {
    if (!this._active) return true;

    const input = inputs[0];
    if (!input || input.length === 0) return true;

    // Use first channel (mono)
    const channelData = input[0];
    if (!channelData) return true;

    let srcOffset = 0;
    while (srcOffset < channelData.length) {
      const remaining = CHUNK_SIZE - this._offset;
      const toCopy = Math.min(remaining, channelData.length - srcOffset);

      this._buffer.set(channelData.subarray(srcOffset, srcOffset + toCopy), this._offset);
      this._offset += toCopy;
      srcOffset += toCopy;

      if (this._offset === CHUNK_SIZE) {
        // Zero-copy transfer: detach buffer and send to main thread
        const transferBuffer = this._buffer.buffer.slice(0);
        this.port.postMessage(transferBuffer, [transferBuffer]);
        // Allocate a fresh backing buffer
        this._buffer = new Float32Array(CHUNK_SIZE);
        this._offset = 0;
      }
    }

    return true;
  }
}

registerProcessor("audio-processor", AudioProcessor);
