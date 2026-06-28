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
export type AiMode = "auto" | "gemini" | "codex" | "claude";

export type ChatMockResponse = {
  provider: string;
  reply: string;
  intent: IntentName;
  area_id?: string | null;
  area_name?: string | null;
  project_id?: string | null;
  project_name?: string | null;
  conversation_id: string;
};

export type ChatEntry = {
  role: "user" | "assistant";
  author: string;
  content: string;
};