"""
FastAPI application with lifespan model loading and /ws/translate WebSocket endpoint.
"""

import asyncio
import json
import logging
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from .models import SUPPORTED_LANGUAGES, model_manager
from .pipeline import TranslationPipeline
from .schemas import LanguageInfo, LanguagesMessage, StatusMessage

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# Expected PCM frame size: 3200 float32 samples × 4 bytes = 12800 bytes
_BYTES_PER_SAMPLE = 4

_LANGUAGES_PAYLOAD = LanguagesMessage(
    languages=[
        LanguageInfo(code=code, name=cfg.name)
        for code, cfg in SUPPORTED_LANGUAGES.items()
    ]
).model_dump()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up — loading models…")
    # Run in a thread so model I/O doesn't block the event loop
    await asyncio.to_thread(model_manager.load)
    logger.info("Models loaded. Server ready.")
    yield
    logger.info("Shutting down.")


app = FastAPI(title="Live Translator", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,  # credentials=True is incompatible with wildcard origins
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "models_loaded": model_manager.loaded,
        "supported_languages": list(SUPPORTED_LANGUAGES.keys()),
    }


@app.get("/languages")
async def languages():
    return _LANGUAGES_PAYLOAD


@app.websocket("/ws/translate")
async def ws_translate(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket client connected: %s", websocket.client)

    pipeline = TranslationPipeline(websocket, model_manager)

    # Send supported languages list, then initial status
    await websocket.send_json(_LANGUAGES_PAYLOAD)
    await websocket.send_json(
        StatusMessage(state="ready", models_loaded=model_manager.loaded).model_dump()
    )

    try:
        while True:
            message = await websocket.receive()

            if "bytes" in message and message["bytes"]:
                raw = message["bytes"]
                if len(raw) % _BYTES_PER_SAMPLE != 0:
                    logger.warning("Dropping malformed audio frame: %d bytes", len(raw))
                else:
                    await pipeline.feed_audio(raw)

            elif "text" in message and message["text"]:
                try:
                    data = json.loads(message["text"])
                    msg_type = data.get("type")

                    if msg_type == "start":
                        language = data.get("language", "hi")
                        if language not in SUPPORTED_LANGUAGES:
                            logger.warning("Unknown language %r, falling back to 'hi'", language)
                            language = "hi"
                        logger.info("Starting pipeline for language: %s", language)
                        await pipeline.start(language=language)
                        await websocket.send_json(
                            StatusMessage(state="listening", models_loaded=True).model_dump()
                        )

                    elif msg_type == "stop":
                        await pipeline.stop()
                        await websocket.send_json(
                            StatusMessage(state="ready", models_loaded=True).model_dump()
                        )

                    elif msg_type == "ping":
                        await websocket.send_json({"type": "pong"})

                    else:
                        logger.warning("Unknown message type: %s", msg_type)

                except json.JSONDecodeError:
                    logger.warning("Invalid JSON received")

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as exc:
        logger.exception("WebSocket error: %s", exc)
    finally:
        await pipeline.stop()
