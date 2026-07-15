-- Barograph: daily journal + mood tracker schema
-- Run this once against your Neon / Supabase Postgres database.

CREATE TABLE IF NOT EXISTS entries (
    id          SERIAL PRIMARY KEY,
    entry_date  DATE NOT NULL UNIQUE,
    mood_score  SMALLINT NOT NULL CHECK (mood_score BETWEEN 1 AND 5),
    note        TEXT NOT NULL DEFAULT '',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS weekly_summaries (
    id            SERIAL PRIMARY KEY,
    week_start    DATE NOT NULL UNIQUE, -- Monday of that week
    week_end      DATE NOT NULL,        -- Sunday of that week
    summary_text  TEXT NOT NULL,
    avg_mood      NUMERIC(3,2),
    entry_count   SMALLINT NOT NULL DEFAULT 0,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_entries_date ON entries (entry_date);
