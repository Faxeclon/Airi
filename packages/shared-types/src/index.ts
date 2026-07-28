export type ID = string;

export interface Area {
  id: ID;
  name: string;
  color?: string;
  createdAt: string;
}

export interface Project {
  id: ID;
  areaId: ID;
  name: string;
  status: "active" | "paused" | "archived";
  createdAt: string;
}

export type AvatarState =
  | "idle"
  | "listening"
  | "speaking"
  | "thinking"
  | "planning"
  | "coding"
  | "reviewing"
  | "warning"
  | "success"
  | "error"
  | "overload";

export type AICapability =
  | "chat"
  | "classify_intent"
  | "summarize"
  | "code_edit"
  | "run_commands"
  | "read_repo";

export interface ChatMessage {
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  createdAt?: string;
}

export interface ChatRequest {
  messages: ChatMessage[];
  areaId?: ID;
  projectId?: ID;
}

export interface ChatResponse {
  provider: string;
  message: ChatMessage;
  usedMemoryIds: ID[];
}

export interface CodingRunRequest {
  projectId: ID;
  provider: "codex" | "claude";
  instruction: string;
  dryRun: boolean;
}

export interface CodingRunResponse {
  provider: string;
  status: "mocked" | "blocked" | "requires_approval";
  summary: string;
  commands: string[];
}
