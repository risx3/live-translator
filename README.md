# Live Translator — Indian Languages → English

Real-time translation of 10 major Indian languages to English, running fully offline on Apple Silicon.

| Stage | Detail |
|---|---|
| STT | Faster-Whisper tiny, int8, CPU (ARM64 NEON) |
| Translation | Helsinki-NLP MarianMT models (MPS) |
| Latency | ~650–800ms end-to-end |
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

Languages sharing `opus-mt-mul-en` load that model only once, so the RAM footprint is fixed regardless of how many languages are used in a session.

---

## Quick Start

### Backend — with `uv` (recommended)

```bash
cd backend
uv sync                  # creates .venv and installs all deps
uv run python run.py     # → http://localhost:8000
```

### Backend — with pip

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

> **First run** downloads Whisper tiny (~75 MB), the MarianMT model(s) you use from HuggingFace, and `sacremoses` data files. `opus-mt-mul-en` (~300 MB) is shared across 7 languages and only downloaded once.

Verify the server is healthy:
```
GET http://localhost:8000/health
→ {"status":"ok","models_loaded":true,"supported_languages":["hi","mr","gu","bn","ta","te","kn","ml","pa","ur"]}
```

### Frontend

```bash
cd frontend
npm install
npm run dev     # → http://localhost:5173
```

Open [http://localhost:5173](http://localhost:5173), pick a language, click **Start Translating**, and speak.

---

## Architecture

```
Browser mic (16 kHz mono)
  ↓ AudioWorklet → 200 ms Float32 PCM chunks (zero-copy ArrayBuffer transfer)
  ↓ WebSocket binary frames
FastAPI /ws/translate
  ↓ Energy VAD (30 ms frames, 300 ms silence flush, 3 s max-buffer flush)
  ↓ faster-whisper.transcribe(language=<selected>)   [CPU ThreadPool]
  ↓ MarianMT.generate(num_beams=2)                   [MPS ThreadPool]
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
| `WHISPER_DEVICE` | `cpu` | `cpu` or `cuda` |
| `WHISPER_COMPUTE_TYPE` | `int8` | `int8`, `float16`, or `float32` |
| `HOST` | `0.0.0.0` | Bind address |
| `PORT` | `8000` | Server port |
| `PYTORCH_ENABLE_MPS_FALLBACK` | `1` | Fall back to CPU for MPS-unsupported ops |
| `HF_TOKEN` | _(unset)_ | Optional HuggingFace token for higher download rate limits |

Put local overrides in `backend/.env.local` (gitignored).

---

## Apple Silicon Notes

- **Whisper** runs on CPU with `int8` — CTranslate2 uses ARM64 NEON SIMD, achieving ~5–8× real-time on the `tiny` model.
- **MarianMT** runs on MPS (`torch.device("mps")`). A warmup forward pass at startup pre-compiles Metal shaders so the first real translation is not slow.
- `PYTORCH_ENABLE_MPS_FALLBACK=1` silently routes any op not yet in MPS to CPU.

## Latency Budget (Apple M-series)

| Stage | Time |
|---|---|
| AudioWorklet buffering | 200 ms |
| VAD silence detection | 300 ms |
| Whisper tiny (int8, ~1 s audio) | 100–200 ms |
| MarianMT (MPS, short sentence) | 50–100 ms |
| **Total end-to-end** | **~650–800 ms** |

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

3. **Browser mic permission** — open DevTools → Console and look for a `getUserMedia` error. Make sure the browser has microphone permission for `localhost`.

4. **WebSocket not connecting** — the Status Bar shows "Disconnected". Confirm the backend is running on `:8000` and there is no firewall blocking it.

### `sacremoses` warning on startup

```
UserWarning: Recommended: pip install sacremoses.
```

This means `sacremoses` is not installed. It is required for correct MarianMT tokenisation. Install it:
```bash
pip install sacremoses==0.1.1   # or: uv sync
```

### Slow first translation

The first translation after startup is slower because Metal shaders are JIT-compiled by MPS. A warmup pass runs automatically at startup to minimise this. Subsequent translations are fast.
