"""
ModelManager: loads Faster-Whisper and Helsinki-NLP MarianMT models.
Whisper runs on CPU with int8 quantisation (ARM64 NEON SIMD).
MarianMT runs on MPS (Apple Silicon Metal Performance Shaders).

Translation models are loaded lazily on first use and cached by model_id,
so languages that share the same underlying model (e.g. all mul-en languages)
only load it once.
"""

import logging
import os
from dataclasses import dataclass
from typing import Optional

import numpy as np
import torch
from faster_whisper import WhisperModel
from transformers import MarianMTModel, MarianTokenizer

logger = logging.getLogger(__name__)

WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL", "tiny")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")

# Prefer MPS, fall back to CPU
_MPS_AVAILABLE = torch.backends.mps.is_available()
TORCH_DEVICE = torch.device("mps") if _MPS_AVAILABLE else torch.device("cpu")


@dataclass
class LanguageConfig:
    name: str                       # English display name
    whisper_code: str               # BCP-47 code passed to Whisper
    model_id: str                   # HuggingFace model repo
    prefix: Optional[str] = None   # Target-language prefix for multilingual models


# Languages sharing Helsinki-NLP/opus-mt-mul-en only load that model once.
# Dedicated per-language models (hi, bn, ur) are also cached by model_id.
SUPPORTED_LANGUAGES: dict[str, LanguageConfig] = {
    "hi": LanguageConfig("Hindi",     "hi", "Helsinki-NLP/opus-mt-hi-en"),
    "mr": LanguageConfig("Marathi",   "mr", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "gu": LanguageConfig("Gujarati",  "gu", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "bn": LanguageConfig("Bengali",   "bn", "Helsinki-NLP/opus-mt-bn-en"),
    "ta": LanguageConfig("Tamil",     "ta", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "te": LanguageConfig("Telugu",    "te", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "kn": LanguageConfig("Kannada",   "kn", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "ml": LanguageConfig("Malayalam", "ml", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "pa": LanguageConfig("Punjabi",   "pa", "Helsinki-NLP/opus-mt-mul-en", ">>en<<"),
    "ur": LanguageConfig("Urdu",      "ur", "Helsinki-NLP/opus-mt-ur-en"),
}

DEFAULT_LANGUAGE = "hi"


class ModelManager:
    def __init__(self) -> None:
        self.whisper: WhisperModel | None = None
        # Keyed by model_id so shared models (mul-en) are only loaded once
        self._translation_cache: dict[str, tuple[MarianTokenizer, MarianMTModel]] = {}
        self._loaded = False

    # ------------------------------------------------------------------
    # Startup
    # ------------------------------------------------------------------

    def load(self) -> None:
        """Load Whisper + default translation model. Call once at lifespan startup."""
        logger.info("Loading Whisper %s (%s / %s)…", WHISPER_MODEL_SIZE, WHISPER_DEVICE, WHISPER_COMPUTE_TYPE)
        self.whisper = WhisperModel(
            WHISPER_MODEL_SIZE,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
        logger.info("Whisper loaded.")

        # Pre-load the default language so the first request isn't slow
        default_cfg = SUPPORTED_LANGUAGES[DEFAULT_LANGUAGE]
        self._ensure_translation_model(default_cfg.model_id)

        if _MPS_AVAILABLE:
            logger.info("Warming up MPS Metal shaders…")
            self._warmup_mps(default_cfg)

        self._loaded = True
        logger.info("All models ready. Supported languages: %s", list(SUPPORTED_LANGUAGES.keys()))

    def _ensure_translation_model(
        self, model_id: str
    ) -> tuple[MarianTokenizer, MarianMTModel]:
        """Load and cache a translation model by HuggingFace model_id."""
        if model_id not in self._translation_cache:
            logger.info("Loading translation model %s on %s…", model_id, TORCH_DEVICE)
            tokenizer = MarianTokenizer.from_pretrained(model_id)
            model = MarianMTModel.from_pretrained(model_id)
            model = model.to(TORCH_DEVICE)
            model.eval()
            self._translation_cache[model_id] = (tokenizer, model)
            logger.info("Loaded %s.", model_id)
        return self._translation_cache[model_id]

    def _warmup_mps(self, cfg: LanguageConfig) -> None:
        tokenizer, model = self._translation_cache[cfg.model_id]
        dummy = cfg.prefix + " नमस्ते" if cfg.prefix else "नमस्ते"
        inputs = tokenizer([dummy], return_tensors="pt", padding=True).to(TORCH_DEVICE)
        with torch.no_grad():
            model.generate(**inputs, num_beams=1, max_new_tokens=10)

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    @property
    def loaded(self) -> bool:
        return self._loaded

    def transcribe(self, audio: np.ndarray, language: str = DEFAULT_LANGUAGE) -> list[dict]:
        """Run Whisper STT. Returns list of {text, start, end}."""
        if self.whisper is None:
            raise RuntimeError("Models not loaded")
        cfg = SUPPORTED_LANGUAGES.get(language)
        whisper_code = cfg.whisper_code if cfg else language
        segments, _ = self.whisper.transcribe(
            audio,
            language=whisper_code,
            beam_size=1,
            vad_filter=False,  # we do our own VAD
        )
        return [{"text": s.text, "start": s.start, "end": s.end} for s in segments]

    def translate(self, source_text: str, lang_code: str = DEFAULT_LANGUAGE) -> str:
        """Translate source text → English using the appropriate MarianMT model."""
        cfg = SUPPORTED_LANGUAGES.get(lang_code)
        if cfg is None:
            raise ValueError(f"Unsupported language code: {lang_code!r}")

        tokenizer, model = self._ensure_translation_model(cfg.model_id)

        # Multilingual models need a target-language prefix
        input_text = f"{cfg.prefix} {source_text}" if cfg.prefix else source_text

        inputs = tokenizer(
            [input_text],
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )
        inputs = {k: v.to(TORCH_DEVICE) for k, v in inputs.items()}

        with torch.no_grad():
            translated_ids = model.generate(
                **inputs,
                num_beams=2,
                max_new_tokens=256,
            )
        return tokenizer.decode(translated_ids[0], skip_special_tokens=True)


# Singleton
model_manager = ModelManager()
