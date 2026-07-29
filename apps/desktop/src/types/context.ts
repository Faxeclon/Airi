export type AreaResponse = {
  id: string;
  name: string;
  color?: string | null;
  created_at: string;
};

export type ProjectResponse = {
  id: string;
  area_id: string;
  name: string;
  status: "active" | "paused" | "archived";
  created_at: string;
};

export type MemoryResponse = {
  id: string;
  area_id?: string | null;
  project_id?: string | null;
  type: "preference" | "project_fact" | "decision" | "idea" | "task_context" | "note";
  content: string;
  importance: "low" | "medium" | "high";
  tags: string[];
  source: "chat" | "manual" | "system";
  created_at: string;
  updated_at?: string | null;
};

export type IntentName = "task" | "coding" | "idea" | "organize" | "chat";
export type AiMode = "auto" | "gemini" | "ollama" | "mock" | "codex" | "claude";

export type ChatRuntimeResponse = {
  reply: string;
  conversation_id: string;
  provider_used: string;
  intent: IntentName;
  avatar_state: "success" | "warning" | "error";
  area_id?: string | null;
  area_name?: string | null;
  project_id?: string | null;
  project_name?: string | null;
  memory_saved: boolean;
  memory_blocked: boolean;
  action_event?: ActionEvent | null;
  action_execution?: ActionExecutionResult | null;
};

export type HotkeyConfig = "Scroll Lock" | "Pause" | "F13" | "Unavailable";

export type PendingVoiceCommand = {
  text: string;
  createdAt: string;
  source: "background_hotkey";
};

export type ActionEvent = {
  id: string;
  timestamp: string;
  type: "open_app" | "close_app" | "focus_app" | "search" | "media_control" | "voice" | "blocked" | "confirmation" | "cancelled" | "error";
  label: string;
  description: string;
  status: "success" | "warning" | "error" | "pending" | "blocked";
  source: "local_action" | "web_search_action" | "media_control_action";
  action_execution?: ActionExecutionResult | null;
  interpretation?: string | null;
  confidence?: number | null;
  route?: string | null;
};

export type ActionExecutionResult = {
  action_id: string;
  status: "confirmed" | "sent_unconfirmed" | "failed" | "unsupported" | "rejected";
  attempted: boolean;
  sent: boolean;
  confirmed: boolean;
  target?: string | null;
  executor: "gsmtc" | "wm_appcommand" | "local_process" | "none";
  before_state?: string | null;
  after_state?: string | null;
  error_code?: string | null;
  user_message: string;
  technical_message?: string | null;
  metadata?: Record<string, unknown>;
};

export type ChatEntry = {
  role: "user" | "assistant";
  author: string;
  content: string;
};
