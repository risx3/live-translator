# Live Translator — Indian Languages → English

Real-time translation of 10 major Indian languages to English, running fully offline.

| Stage | Detail |
|---|---|
| STT | Faster-Whisper tiny, int8, CPU (or CUDA) |
| Translation | Helsinki-NLP MarianMT models (CUDA → MPS → CPU) |
| Latency | ~650–800 ms end-to-end (CPU), ~400–600 ms (GPU) |
| Backend | Python · FastAPI · WebSockets |
| Frontend | React · Vite · TypeScript · Web Audio API |

---

## Supported Languages

| Language | Code | Script | Translation Model |
|---|---|---|---|
| Hindi | `hi` | Devanagari | `opus-mt-hi-en` |
| Marathi | `mr` | Devanagari | `opus-mt-mul-en` |
| Gujarati | `gu` | Gujarati | `opus-mt-mul-en` |
| Bengali | `bn` | Bengali | `opus-mt-bn-en` |
| Tamil | `ta` | Tamil | `opus-mt-mul-en` |
| Telugu | `te` | Telugu | `opus-mt-mul-en` |
| Kannada | `kn` | Kannada | `opus-mt-mul-en` |
| Malayalam | `ml` | Malayalam | `opus-mt-mul-en` |
| Punjabi | `pa` | Gurmukhi | `opus-mt-mul-en` |
| Urdu | `ur` | Nastaliq | `opus-mt-ur-en` |

Languages sharing `opus-mt-mul-en` load that model only once, so RAM footprint is fixed regardless of how many languages are used in a session.

---

## Quick Start

### Docker (recommended — works on any system)

```bash
docker compose up --build
```

- Frontend: http://localhost:8080
- Backend: http://localhost:8000

> Models (~375 MB total) are downloaded on first startup and cached in Docker volumes. Subsequent starts are instant.

### Local — Backend with `uv`

```bash
cd backend
cp .env.example .env       # edit if needed
uv sync                    # creates .venv and installs all deps
uv run python run.py       # → http://localhost:8000
```

### Local — Backend with `pip`

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

### Local — Frontend

```bash
cd frontend
npm install
npm run dev     # → http://localhost:5173
```

Open [http://localhost:5173](http://localhost:5173), pick a language, click **Start Translating**, and speak.

> **First run** downloads Whisper tiny (~75 MB) and the MarianMT model(s) you use from HuggingFace. `opus-mt-mul-en` (~300 MB) is shared across 7 languages and downloaded once.

---

## Architecture

```
Browser mic (16 kHz mono)
  ↓ AudioWorklet → 200 ms Float32 PCM chunks (zero-copy ArrayBuffer transfer)
  ↓ WebSocket binary frames
FastAPI /ws/translate
  ↓ Energy VAD (30 ms frames, 300 ms silence flush, 3 s max-buffer flush)
  ↓ faster-whisper.transcribe(language=<selected>)   [CPU/CUDA ThreadPool]
  ↓ MarianMT.generate(num_beams=2)                   [CUDA/MPS/CPU ThreadPool]
  ↓ WebSocket JSON → browser
```

### WebSocket Protocol

**Client → Server:**
```json
{ "type": "start", "language": "ta" }
{ "type": "stop" }
// binary frames: raw PCM float32, 3200 samples (200 ms at 16 kHz)
```

**Server → Client:**
```json
{ "type": "languages", "languages": [{"code":"hi","name":"Hindi"}, ...] }
{ "type": "status",     "state": "listening", "models_loaded": true }
{ "type": "partial",    "chunk_id": "a1b2c3d4", "message": "processing" }
{ "type": "transcript", "chunk_id": "a1b2c3d4", "original": "நமஸ்காரம்",
                         "translated": "Hello", "is_final": true }
```

---

## Environment Variables (`backend/.env`)

| Variable | Default | Description |
|---|---|---|
| `WHISPER_MODEL` | `tiny` | Model size: `tiny`, `base`, `small`, `medium`, `large-v3` |
| `WHISPER_DEVICE` | auto | `cpu` or `cuda` — auto-detected at startup |
| `WHISPER_COMPUTE_TYPE` | auto | `int8` (CPU) or `float16` (CUDA) — auto-detected at startup |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Server port |
| `PYTORCH_ENABLE_MPS_FALLBACK` | `1` | Fall back to CPU for MPS-unsupported ops (macOS) |
| `HF_TOKEN` | _(unset)_ | Optional HuggingFace token for higher download rate limits |

Copy `backend/.env.example` to `backend/.env` and adjust as needed.

---

## Platform Notes

### CPU (any platform)
All models work on CPU out of the box. Whisper uses CTranslate2 with SIMD (AVX2 on x86-64, NEON on ARM64). MarianMT runs on PyTorch CPU.

### CUDA (Linux / Windows with NVIDIA GPU)
Set `WHISPER_DEVICE=cuda` and `WHISPER_COMPUTE_TYPE=float16`. MarianMT device is auto-detected (CUDA takes priority over MPS and CPU).

For Docker with GPU support, add an override file:
```yaml
# docker-compose.override.yml
services:
  backend:
    environment:
      WHISPER_DEVICE: cuda
      WHISPER_COMPUTE_TYPE: float16
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```
Then run: `docker compose up --build`

Requires [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/install-guide.html).

### Apple Silicon (macOS)
- **Whisper** runs on CPU (`int8`) — CTranslate2 does not support MPS. ARM64 NEON SIMD achieves ~5–8× real-time on the `tiny` model.
- **MarianMT** auto-detects MPS and runs on Metal. A warmup pass at startup pre-compiles shaders so the first real translation is not slow.
- Set `PYTORCH_ENABLE_MPS_FALLBACK=1` to silently route unsupported ops to CPU.

## Latency Budget

| Stage | CPU | GPU (CUDA/MPS) |
|---|---|---|
| AudioWorklet buffering | 200 ms | 200 ms |
| VAD silence detection | 300 ms | 300 ms |
| Whisper tiny (~1 s audio) | 100–200 ms | 50–100 ms |
| MarianMT (short sentence) | 100–200 ms | 50–100 ms |
| **Total end-to-end** | **~700–900 ms** | **~600–700 ms** |

---

## Troubleshooting

### No transcriptions appear

1. **Check server logs** — after clicking Start and speaking you should see:
   ```
   [INFO]  Pipeline started for language=hi
   [DEBUG] STT [hi]: 'नमस्ते'
   [DEBUG] Translated: 'नमस्ते' → 'Hello'
   ```
   If nothing appears after 2–3 s of speech, the VAD is not detecting your mic.

2. **Check mic level** — the VAD energy threshold is `0.002` RMS. Verify your mic is above it:
   ```bash
   pip install sounddevice
   python3 -c "
   import numpy as np, sounddevice as sd
   audio = sd.rec(16000*3, samplerate=16000, channels=1, dtype='float32'); sd.wait()
   print(f'RMS = {np.sqrt(np.mean(audio**2)):.4f}  (need > 0.002)')
   "
   ```
   If the RMS is below `0.002`, lower the threshold in `backend/app/vad.py`:
   ```python
   ENERGY_THRESHOLD = 0.0005
   ```

3. **Browser mic permission** — open DevTools → Console and look for a `getUserMedia` error.

4. **WebSocket not connecting** — the Status Bar shows "Disconnected". Confirm the backend is running on `:8000`.

### `sacremoses` warning on startup

```
UserWarning: Recommended: pip install sacremoses.
```

`sacremoses` is required for correct MarianMT tokenisation. Install it:
```bash
pip install sacremoses==0.1.1   # or: uv sync
```

### Slow first translation

A warmup forward pass runs at startup to pre-compile GPU kernels/Metal shaders. Subsequent translations are fast. If warmup still feels slow, the model is being downloaded for the first time.

### Docker — models re-downloaded on every restart

Ensure the named volumes exist and are mounted correctly:
```bash
docker volume ls | grep live-translator
```
If missing, remove and recreate:
```bash
docker compose down -v && docker compose up --build
```
