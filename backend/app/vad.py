"""
Energy-based Voice Activity Detection with chunking state machine.

Audio arrives as 200ms PCM float32 chunks from the frontend.
VAD uses 30ms energy frames; flushes on 10 consecutive silent frames (300ms silence)
or when the buffer exceeds 3 seconds.
Minimum speech length: 200ms (skip noise bursts).
Overlap: last 200ms of previous segment prepended as context for next segment.

Design note — two separate buffers:
  speech_buffer  accumulates ALL incoming audio since the last flush.
                 This is what gets sent to STT. It is never consumed by the
                 VAD energy loop, so no audio is ever thrown away.
  frame_buf      accumulates audio for 30ms energy windowing only.
                 Frames are sliced off as they are processed.
"""

import numpy as np
from dataclasses import dataclass, field
from typing import Optional

SAMPLE_RATE = 16_000
FRAME_MS = 30
FRAME_SAMPLES = int(SAMPLE_RATE * FRAME_MS / 1000)  # 480 samples per VAD frame
SILENCE_FRAMES_THRESHOLD = 10  # 10 × 30ms = 300ms silence
MAX_BUFFER_SAMPLES = SAMPLE_RATE * 3  # 3 seconds forced flush
MIN_SPEECH_SAMPLES = int(SAMPLE_RATE * 0.2)  # 200ms min speech (drop noise bursts)
OVERLAP_SAMPLES = int(SAMPLE_RATE * 0.2)  # 200ms context prefix for next segment
ENERGY_THRESHOLD = 0.002  # RMS threshold for speech vs silence
PARTIAL_INTERVAL_SAMPLES = SAMPLE_RATE * 1  # emit partial notification every 1s


@dataclass
class VADState:
    # Accumulates all incoming audio since last flush — sent to STT
    speech_buffer: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.float32))
    # Sub-frame residual for 30ms energy windowing (never sent to STT)
    frame_buf: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.float32))
    silent_frames: int = 0
    is_speaking: bool = False
    overlap_ctx: np.ndarray = field(default_factory=lambda: np.array([], dtype=np.float32))
    samples_since_partial: int = 0


def _rms(frame: np.ndarray) -> float:
    return float(np.sqrt(np.mean(frame ** 2)))


def process_chunk(
    audio_chunk: np.ndarray,
    state: VADState,
) -> tuple[list[np.ndarray], bool]:
    """
    Feed a new audio chunk into the VAD state machine.

    Returns:
        segments: list of complete audio segments ready for STT
        partial_ready: True if a partial notification should be sent
    """
    # Always accumulate into speech_buffer — this is the audio that goes to STT
    state.speech_buffer = np.concatenate([state.speech_buffer, audio_chunk])
    state.samples_since_partial += len(audio_chunk)

    # Use frame_buf separately for energy decisions; slicing here doesn't lose speech audio
    state.frame_buf = np.concatenate([state.frame_buf, audio_chunk])
    while len(state.frame_buf) >= FRAME_SAMPLES:
        frame = state.frame_buf[:FRAME_SAMPLES]
        state.frame_buf = state.frame_buf[FRAME_SAMPLES:]
        energy = _rms(frame)

        if energy > ENERGY_THRESHOLD:
            state.silent_frames = 0
            state.is_speaking = True
        else:
            if state.is_speaking:
                state.silent_frames += 1

    segments: list[np.ndarray] = []
    partial_ready = False

    # Forced flush on max buffer (3 s)
    if len(state.speech_buffer) >= MAX_BUFFER_SAMPLES:
        seg = _flush(state)
        if seg is not None:
            segments.append(seg)
        return segments, False

    # Flush on sustained silence after speech
    if state.is_speaking and state.silent_frames >= SILENCE_FRAMES_THRESHOLD:
        seg = _flush(state)
        if seg is not None:
            segments.append(seg)
        return segments, False

    # Emit partial notification while accumulating speech
    if state.is_speaking and state.samples_since_partial >= PARTIAL_INTERVAL_SAMPLES:
        partial_ready = True
        state.samples_since_partial = 0

    return segments, partial_ready


def _flush(state: VADState) -> Optional[np.ndarray]:
    """Extract speech_buffer as a segment and reset accumulation state."""
    # Prepend overlap context from previous segment (helps Whisper at boundaries)
    if len(state.overlap_ctx) > 0:
        segment = np.concatenate([state.overlap_ctx, state.speech_buffer])
    else:
        segment = state.speech_buffer.copy()

    # Save the tail of this segment as overlap context for the next one
    if len(state.speech_buffer) >= OVERLAP_SAMPLES:
        state.overlap_ctx = state.speech_buffer[-OVERLAP_SAMPLES:].copy()
    else:
        state.overlap_ctx = state.speech_buffer.copy()

    # Reset accumulation
    state.speech_buffer = np.array([], dtype=np.float32)
    state.frame_buf = np.array([], dtype=np.float32)
    state.silent_frames = 0
    state.is_speaking = False
    state.samples_since_partial = 0

    # Drop noise bursts shorter than the minimum speech threshold
    if len(segment) < MIN_SPEECH_SAMPLES:
        return None

    return segment


def reset(state: VADState) -> None:
    """Hard reset, e.g. on client stop."""
    state.speech_buffer = np.array([], dtype=np.float32)
    state.frame_buf = np.array([], dtype=np.float32)
    state.silent_frames = 0
    state.is_speaking = False
    state.overlap_ctx = np.array([], dtype=np.float32)
    state.samples_since_partial = 0
