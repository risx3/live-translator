export interface PartialMessage {
  type: "partial";
  chunk_id: string;
  message: string;
}

export interface TranscriptMessage {
  type: "transcript";
  chunk_id: string;
  original: string;
  translated: string;
  is_final: boolean;
  start_time: number;
  end_time: number;
}

export interface StatusMessage {
  type: "status";
  state: "ready" | "listening" | string;
  models_loaded: boolean;
}

export interface LanguageInfo {
  code: string;
  name: string;
}

export interface LanguagesMessage {
  type: "languages";
  languages: LanguageInfo[];
}

export interface ErrorMessage {
  type: "error";
  message: string;
}

export interface PongMessage {
  type: "pong";
}

export type ServerMessage =
  | PartialMessage
  | TranscriptMessage
  | StatusMessage
  | LanguagesMessage
  | ErrorMessage
  | PongMessage;

export interface ClientStartMessage {
  type: "start";
  language: string;
}

export interface ClientStopMessage {
  type: "stop";
}

export interface ClientPingMessage {
  type: "ping";
}
