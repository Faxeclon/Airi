create extension if not exists pgcrypto;

create table public.areas (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  color text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.projects (
  id uuid primary key default gen_random_uuid(),
  area_id uuid not null references public.areas(id) on delete cascade,
  name text not null,
  status text not null default 'active' check (status in ('active', 'paused', 'archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.conversations (
  id uuid primary key default gen_random_uuid(),
  area_id uuid references public.areas(id) on delete set null,
  project_id uuid references public.projects(id) on delete set null,
  title text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.messages (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid not null references public.conversations(id) on delete cascade,
  role text not null check (role in ('system', 'user', 'assistant', 'tool')),
  content text not null,
  metadata jsonb not null default '{}'::jsonb,
  created_at timestamptz not null default now()
);

create table public.memories (
  id uuid primary key default gen_random_uuid(),
  area_id uuid references public.areas(id) on delete set null,
  project_id uuid references public.projects(id) on delete set null,
  content text not null,
  kind text not null default 'fact',
  relevance_score numeric(4, 3) not null default 0.500,
  source_message_id uuid references public.messages(id) on delete set null,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.tasks (
  id uuid primary key default gen_random_uuid(),
  area_id uuid references public.areas(id) on delete set null,
  project_id uuid references public.projects(id) on delete set null,
  title text not null,
  description text,
  status text not null default 'open' check (status in ('open', 'in_progress', 'done', 'cancelled')),
  due_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.decisions (
  id uuid primary key default gen_random_uuid(),
  area_id uuid references public.areas(id) on delete set null,
  project_id uuid references public.projects(id) on delete set null,
  title text not null,
  rationale text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.code_workspaces (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  root_path text not null,
  isolation_mode text not null check (isolation_mode in ('temp_dir', 'temp_branch', 'worktree')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.code_runs (
  id uuid primary key default gen_random_uuid(),
  project_id uuid not null references public.projects(id) on delete cascade,
  code_workspace_id uuid references public.code_workspaces(id) on delete set null,
  provider text not null check (provider in ('codex', 'claude', 'mock')),
  instruction text not null,
  status text not null default 'proposed' check (status in ('proposed', 'approved', 'running', 'completed', 'failed', 'cancelled')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.tool_calls (
  id uuid primary key default gen_random_uuid(),
  code_run_id uuid references public.code_runs(id) on delete cascade,
  conversation_id uuid references public.conversations(id) on delete cascade,
  tool_name text not null,
  arguments jsonb not null default '{}'::jsonb,
  result jsonb,
  status text not null default 'pending' check (status in ('pending', 'approved', 'denied', 'running', 'completed', 'failed')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  constraint tool_calls_owner_check check (code_run_id is not null or conversation_id is not null)
);

create table public.approvals (
  id uuid primary key default gen_random_uuid(),
  tool_call_id uuid references public.tool_calls(id) on delete set null,
  code_run_id uuid references public.code_runs(id) on delete set null,
  action_type text not null,
  risk_level text not null default 'medium' check (risk_level in ('low', 'medium', 'high')),
  status text not null default 'pending' check (status in ('pending', 'approved', 'denied', 'expired')),
  requested_payload jsonb not null default '{}'::jsonb,
  decided_at timestamptz,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create table public.avatar_states (
  id uuid primary key default gen_random_uuid(),
  conversation_id uuid references public.conversations(id) on delete cascade,
  state text not null check (state in ('idle', 'listening', 'thinking', 'planning', 'coding', 'reviewing', 'warning', 'success', 'error', 'overload')),
  reason text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now()
);

create index idx_projects_area_id on public.projects(area_id);
create index idx_conversations_area_project on public.conversations(area_id, project_id);
create index idx_memories_area_project on public.memories(area_id, project_id);
create index idx_tasks_area_project on public.tasks(area_id, project_id);
create index idx_code_runs_project_id on public.code_runs(project_id);
create index idx_tool_calls_code_run_id on public.tool_calls(code_run_id);
create index idx_tool_calls_conversation_id on public.tool_calls(conversation_id);


