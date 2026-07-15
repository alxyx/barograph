# Barograph

A daily journal and mood tracker. Log a short reading each day (1–5, "stormy" to
"bright", plus a note), and generate an AI-written weekly reflection that pulls
out patterns across the week instead of just re-listing each day.

## How it's built

- **Flask** app, multi-route, same shape as the RFQ tool (`app.py` + `db.py` +
  templates + static CSS).
- **Postgres** for storage — works with either a **Neon** or **Supabase** free
  tier connection string, just drop it into `DATABASE_URL`.
- **Claude API** (`claude_summary.py`) turns a week of entries into a short
  written reflection. This calls the real Anthropic API with your own key —
  it's a separate thing from the Claude API access built into Artifacts, so
  you'll need to grab a key from console.anthropic.com and it will incur
  normal API usage cost (a weekly summary is a small call, well under a cent
  per week on Claude Sonnet 5 pricing).

## 1. Set up the database

Create a free Postgres database on either:
- [Neon](https://neon.tech) — copy the connection string from the dashboard.
- [Supabase](https://supabase.com) — Project Settings → Database → Connection string (URI mode).

Run `schema.sql` against it once. Easiest way, using `psql`:

```bash
psql "$DATABASE_URL" -f schema.sql
```

(If you don't have `psql` locally, the app also calls `init_db()` on first
request and will create the tables itself — running the file by hand is just
faster to confirm it worked.)

## 2. Get an Anthropic API key

console.anthropic.com → API Keys → Create Key. This is separate from your
claude.ai login.

## 3. Local setup

```bash
cd barograph
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then fill in DATABASE_URL, ANTHROPIC_API_KEY, SECRET_KEY
```

Load the env vars and run:

```bash
export $(cat .env | xargs)   # or use python-dotenv / direnv if you prefer
python app.py
```

Visit http://localhost:5000.

## 4. Deploy to Vercel

```bash
npm i -g vercel   # if you don't have it already
vercel
```

Then in the Vercel dashboard for the project: **Settings → Environment
Variables** and add `DATABASE_URL`, `ANTHROPIC_API_KEY`, and `SECRET_KEY`.
Redeploy (`vercel --prod`) after adding them.

## Using it

- **Today** (`/`) — log or update today's reading, see the current week at a
  glance.
- **Week view** (`/week/<monday-date>`) — the full week's trace and entries,
  plus the button to generate (or regenerate) that week's reflection.
- **Weekly reflections** (`/weeks`) — every reflection you've generated, most
  recent first.

## Ideas for later, if you want to extend it

- A Vercel Cron job hitting `/week/<this-monday>/summarize` every Sunday
  night, so the reflection generates itself instead of you clicking the
  button.
- Tags per entry (work / health / social) so the weekly reflection can speak
  to specific areas.
- Export a month or year of entries to a PDF or CSV.
