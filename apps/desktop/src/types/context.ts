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

export type IntentName = "task" | "coding" | "idea" | "organize" | "chat";
export type AiMode = "auto" | "gemini" | "mock" | "codex" | "claude";

export type ChatRuntimeResponse = {
  reply: string;
  conversation_id: string;
  provider_used: string;
  intent: IntentName;
  avatar_state: "success" | "error";
  area_id?: string | null;
  area_name?: string | null;
  project_id?: string | null;
  project_name?: string | null;
};

export type ChatEntry = {
  role: "user" | "assistant";
  author: string;
  content: string;
};