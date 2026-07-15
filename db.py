"""Thin data-access layer. One connection per request (fine at this scale)."""
import os
import datetime as dt
import psycopg2
import psycopg2.extras

DATABASE_URL = os.environ.get("DATABASE_URL")


def get_conn():
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. Add your Neon or Supabase Postgres "
            "connection string to your environment variables."
        )
    return psycopg2.connect(DATABASE_URL, sslmode="require")


def init_db():
    """Create tables if they don't exist yet. Safe to call on every boot."""
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "schema.sql")) as f:
        schema = f.read()
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(schema)
        conn.commit()
    finally:
        conn.close()


def upsert_entry(entry_date: dt.date, mood_score: int, note: str):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO entries (entry_date, mood_score, note)
                VALUES (%s, %s, %s)
                ON CONFLICT (entry_date)
                DO UPDATE SET mood_score = EXCLUDED.mood_score,
                              note = EXCLUDED.note,
                              updated_at = now()
                """,
                (entry_date, mood_score, note),
            )
        conn.commit()
    finally:
        conn.close()


def delete_entry(entry_date: dt.date):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM entries WHERE entry_date = %s", (entry_date,))
        conn.commit()
    finally:
        conn.close()


def get_entry(entry_date: dt.date):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM entries WHERE entry_date = %s", (entry_date,))
            return cur.fetchone()
    finally:
        conn.close()


def get_entries_between(start: dt.date, end: dt.date):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT * FROM entries
                WHERE entry_date BETWEEN %s AND %s
                ORDER BY entry_date ASC
                """,
                (start, end),
            )
            return cur.fetchall()
    finally:
        conn.close()


def get_recent_entries(limit: int = 14):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM entries ORDER BY entry_date DESC LIMIT %s", (limit,)
            )
            return cur.fetchall()
    finally:
        conn.close()


def upsert_weekly_summary(week_start, week_end, summary_text, avg_mood, entry_count):
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO weekly_summaries (week_start, week_end, summary_text, avg_mood, entry_count)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (week_start)
                DO UPDATE SET summary_text = EXCLUDED.summary_text,
                              avg_mood = EXCLUDED.avg_mood,
                              entry_count = EXCLUDED.entry_count,
                              created_at = now()
                """,
                (week_start, week_end, summary_text, avg_mood, entry_count),
            )
        conn.commit()
    finally:
        conn.close()


def get_weekly_summary(week_start: dt.date):
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM weekly_summaries WHERE week_start = %s", (week_start,)
            )
            return cur.fetchone()
    finally:
        conn.close()


def get_all_weekly_summaries():
    conn = get_conn()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT * FROM weekly_summaries ORDER BY week_start DESC"
            )
            return cur.fetchall()
    finally:
        conn.close()
