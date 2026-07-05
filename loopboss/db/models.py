"""Table definitions for LoopBoss. Executed by db/migrate.py on startup."""

CREATE_TABLES_SQL = """
CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    chat_id TEXT UNIQUE NOT NULL,
    first_name TEXT,
    timezone TEXT DEFAULT 'Asia/Kolkata',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS tasks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    status TEXT DEFAULT 'pending',  -- pending/active/done/skipped
    priority_score FLOAT,
    urgency_score FLOAT,
    importance_score FLOAT,
    current_step_index INT DEFAULT 0,
    micro_steps TEXT[],             -- exactly 3 steps
    nudge_count INT DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS loop_runs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    loop_type TEXT NOT NULL,        -- morning/checker/evening
    status TEXT NOT NULL,           -- running/converged/max_iter/failed
    final_score FLOAT,
    iterations INT,
    tokens_used INT,
    idempotency_key TEXT UNIQUE,    -- {user_id}:{loop_type}:{scheduled_time}
    triggered_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS conversation_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id),
    role TEXT NOT NULL,             -- user/assistant
    content TEXT NOT NULL,
    intent TEXT,                    -- done/stuck/skip/snooze/freetext
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES users(id),
    active_task_id UUID REFERENCES tasks(id),
    current_step_index INT DEFAULT 0,
    last_nudge_at TIMESTAMPTZ,
    is_paused BOOLEAN DEFAULT false,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_tasks_user_id ON tasks(user_id);
CREATE INDEX IF NOT EXISTS idx_loop_runs_user_id ON loop_runs(user_id);
CREATE INDEX IF NOT EXISTS idx_conversation_history_user_id ON conversation_history(user_id);
CREATE INDEX IF NOT EXISTS idx_user_sessions_user_id ON user_sessions(user_id);
"""
