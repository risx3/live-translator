from typing import Literal, Optional
from pydantic import BaseModel


class PartialMessage(BaseModel):
    type: Literal["partial"] = "partial"
    chunk_id: str
    message: str = "processing"


class TranscriptMessage(BaseModel):
    type: Literal["transcript"] = "transcript"
    chunk_id: str
    original: str
    translated: str
    is_final: bool = True
    start_time: float = 0.0
    end_time: float = 0.0


class StatusMessage(BaseModel):
    type: Literal["status"] = "status"
    state: str
    models_loaded: bool


class LanguageInfo(BaseModel):
    code: str
    name: str


class LanguagesMessage(BaseModel):
    type: Literal["languages"] = "languages"
    languages: list[LanguageInfo]


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    message: str


class ClientStartMessage(BaseModel):
    type: Literal["start"] = "start"
    language: str = "hi"


class ClientStopMessage(BaseModel):
    type: Literal["stop"] = "stop"


class ClientPingMessage(BaseModel):
    type: Literal["ping"] = "ping"
