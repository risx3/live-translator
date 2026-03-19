"""
TranslationPipeline: three async workers connected by asyncio Queues.

1. receive_loop  → VAD → segment_queue
2. stt_worker    (ThreadPoolExecutor) → translation_queue
3. translate_worker (ThreadPoolExecutor) → WebSocket send

Workers use run_in_executor so model inference never blocks the event loop.

Queues and thread-pool executors are created fresh in start() so that
stop() → start() within the same WebSocket connection works correctly.
"""

import asyncio
import logging
import uuid
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from fastapi import WebSocket

from .models import DEFAULT_LANGUAGE, ModelManager
from .schemas import ErrorMessage, PartialMessage, TranscriptMessage
from .vad import VADState, process_chunk, reset

logger = logging.getLogger(__name__)


class TranslationPipeline:
    def __init__(self, websocket: WebSocket, model_manager: ModelManager) -> None:
        self.ws = websocket
        self.mm = model_manager
        self.vad_state = VADState()
        self._active = False
        self._language = DEFAULT_LANGUAGE
        self._tasks: list[asyncio.Task] = []
        # Queues and executors are initialised in start()
        self.segment_queue: asyncio.Queue[np.ndarray | None] = asyncio.Queue(maxsize=10)
        self.translation_queue: asyncio.Queue[tuple[str, str, float, float] | None] = asyncio.Queue(maxsize=10)
        self._stt_executor: ThreadPoolExecutor | None = None
        self._translate_executor: ThreadPoolExecutor | None = None

    async def start(self, language: str = DEFAULT_LANGUAGE) -> None:
        self._language = language
        # Fresh queues so any sentinel None from a previous stop() is gone
        self.segment_queue = asyncio.Queue(maxsize=10)
        self.translation_queue = asyncio.Queue(maxsize=10)
        # Fresh executors so a stop() → start() cycle doesn't hit a shut-down pool
        self._stt_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="stt")
        self._translate_executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="translate")
        self._active = True
        self._tasks = [
            asyncio.create_task(self._stt_worker(), name="stt"),
            asyncio.create_task(self._translate_worker(), name="translate"),
        ]
        logger.info("Pipeline started for language=%s", language)

    async def stop(self) -> None:
        if not self._active:
            return
        self._active = False
        reset(self.vad_state)
        # Sentinel None to segment_queue causes the STT worker to exit and
        # propagate a sentinel to translation_queue.  A second sentinel is
        # also sent directly so the translate worker exits immediately even
        # if the STT worker is blocked inside a long inference call.
        await self.segment_queue.put(None)
        await self.translation_queue.put(None)
        for t in self._tasks:
            try:
                await asyncio.wait_for(t, timeout=5.0)
            except (asyncio.TimeoutError, asyncio.CancelledError):
                t.cancel()
        # cancel_futures=True (Python 3.9+) discards any pending work in the pool.
        if self._stt_executor:
            self._stt_executor.shutdown(wait=False, cancel_futures=True)
        if self._translate_executor:
            self._translate_executor.shutdown(wait=False, cancel_futures=True)
        logger.info("Pipeline stopped.")

    async def feed_audio(self, raw_bytes: bytes) -> None:
        """Called by the WebSocket receive loop with each binary frame."""
        if not self._active:
            return

        audio_chunk = np.frombuffer(raw_bytes, dtype=np.float32).copy()
        segments, partial_ready = process_chunk(audio_chunk, self.vad_state)

        if partial_ready:
            chunk_id = str(uuid.uuid4())[:8]
            await self._send_json(PartialMessage(chunk_id=chunk_id).model_dump())

        for segment in segments:
            try:
                self.segment_queue.put_nowait(segment)
            except asyncio.QueueFull:
                logger.warning("segment_queue full — dropping segment")

    # ------------------------------------------------------------------
    # Workers
    # ------------------------------------------------------------------

    async def _stt_worker(self) -> None:
        loop = asyncio.get_running_loop()
        language = self._language
        while True:
            segment = await self.segment_queue.get()
            if segment is None:
                await self.translation_queue.put(None)
                break
            try:
                results = await loop.run_in_executor(
                    self._stt_executor,
                    self.mm.transcribe,
                    segment,
                    language,
                )
                if not results:
                    continue
                full_text = " ".join(r["text"].strip() for r in results if r["text"].strip())
                if not full_text:
                    continue
                start_time = results[0]["start"]
                end_time = results[-1]["end"]
                chunk_id = str(uuid.uuid4())[:8]
                logger.debug("STT [%s]: %r", language, full_text)
                await self.translation_queue.put((chunk_id, full_text, start_time, end_time))
            except Exception as exc:
                logger.exception("STT error: %s", exc)
                await self._send_json(ErrorMessage(message=f"STT error: {exc}").model_dump())

    async def _translate_worker(self) -> None:
        loop = asyncio.get_running_loop()
        language = self._language
        while True:
            item = await self.translation_queue.get()
            if item is None:
                break
            chunk_id, source_text, start_time, end_time = item
            try:
                english_text = await loop.run_in_executor(
                    self._translate_executor,
                    self.mm.translate,
                    source_text,
                    language,
                )
                msg = TranscriptMessage(
                    chunk_id=chunk_id,
                    original=source_text,
                    translated=english_text,
                    is_final=True,
                    start_time=start_time,
                    end_time=end_time,
                )
                logger.debug("Translated: %r → %r", source_text, english_text)
                await self._send_json(msg.model_dump())
            except Exception as exc:
                logger.exception("Translation error: %s", exc)
                await self._send_json(ErrorMessage(message=f"Translation error: {exc}").model_dump())

    async def _send_json(self, data: dict) -> None:
        try:
            await self.ws.send_json(data)
        except Exception as exc:
            logger.warning("WebSocket send failed: %s", exc)
