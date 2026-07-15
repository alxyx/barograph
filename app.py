import datetime as dt
import os
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, render_template, request, redirect, url_for, flash

import db
from claude_summary import generate_weekly_summary

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")

MOOD_LABELS = {1: "Stormy", 2: "Cloudy", 3: "Overcast", 4: "Clear", 5: "Bright"}
# Needle angle in degrees for each mood score, used to draw the barometer mark.
MOOD_ANGLES = {1: -60, 2: -30, 3: 0, 4: 30, 5: 60}


@app.before_request
def ensure_schema():
    # Cheap idempotent check; fine for a low-traffic personal app.
    if not getattr(app, "_schema_ready", False):
        db.init_db()
        app._schema_ready = True


def week_bounds(any_date: dt.date):
    """Return (monday, sunday) of the week containing any_date."""
    monday = any_date - dt.timedelta(days=any_date.weekday())
    sunday = monday + dt.timedelta(days=6)
    return monday, sunday


def sparkline_points(entries, width=280, height=60, pad=8):
    """Build an SVG polyline 'points' string from a list of entries (any length)."""
    if not entries:
        return ""
    n = len(entries)
    usable_w = width - 2 * pad
    usable_h = height - 2 * pad
    step = usable_w / max(n - 1, 1)
    pts = []
    for i, e in enumerate(entries):
        x = pad + i * step
        # mood 1 -> bottom, mood 5 -> top
        y = pad + usable_h * (1 - (e["mood_score"] - 1) / 4)
        pts.append(f"{x:.1f},{y:.1f}")
    return " ".join(pts)


@app.context_processor
def inject_helpers():
    return dict(MOOD_LABELS=MOOD_LABELS, MOOD_ANGLES=MOOD_ANGLES)


@app.route("/")
def index():
    today = dt.date.today()
    monday, sunday = week_bounds(today)
    week_entries = db.get_entries_between(monday, sunday)
    today_entry = db.get_entry(today)
    recent_summaries = db.get_all_weekly_summaries()[:5]
    points = sparkline_points(week_entries)
    week_by_date = {e["entry_date"].isoformat(): e for e in week_entries}
    week_days = [monday + dt.timedelta(days=i) for i in range(7)]
    return render_template(
        "index.html",
        today=today,
        monday=monday,
        sunday=sunday,
        week_days=week_days,
        week_by_date=week_by_date,
        today_entry=today_entry,
        recent_summaries=recent_summaries,
        points=points,
    )


@app.route("/entry", methods=["GET", "POST"])
def entry_form():
    date_str = request.values.get("date")
    entry_date = dt.date.fromisoformat(date_str) if date_str else dt.date.today()

    if request.method == "POST":
        mood_score = int(request.form["mood_score"])
        note = request.form.get("note", "").strip()
        db.upsert_entry(entry_date, mood_score, note)
        flash(f"Saved your reading for {entry_date.strftime('%b')} {entry_date.day}.")
        return redirect(url_for("index"))

    existing = db.get_entry(entry_date)
    return render_template("new_entry.html", entry_date=entry_date, existing=existing)


@app.route("/entry/<date_str>/delete", methods=["POST"])
def delete_entry(date_str):
    entry_date = dt.date.fromisoformat(date_str)
    db.delete_entry(entry_date)
    flash(f"Deleted the entry for {entry_date.strftime('%b')} {entry_date.day}.")
    return redirect(request.referrer or url_for("index"))


@app.route("/week/<week_start_str>")
def week_detail(week_start_str):
    monday = dt.date.fromisoformat(week_start_str)
    monday, sunday = week_bounds(monday)
    entries = db.get_entries_between(monday, sunday)
    summary = db.get_weekly_summary(monday)
    points = sparkline_points(entries, width=640, height=140, pad=20)
    prev_week = monday - dt.timedelta(days=7)
    next_week = monday + dt.timedelta(days=7)
    is_current_week = week_bounds(dt.date.today())[0] == monday
    return render_template(
        "week.html",
        monday=monday,
        sunday=sunday,
        entries=entries,
        summary=summary,
        points=points,
        prev_week=prev_week,
        next_week=next_week,
        is_current_week=is_current_week,
        today=dt.date.today(),
    )


@app.route("/week/<week_start_str>/summarize", methods=["POST"])
def summarize_week(week_start_str):
    monday = dt.date.fromisoformat(week_start_str)
    monday, sunday = week_bounds(monday)
    entries = db.get_entries_between(monday, sunday)

    if not entries:
        flash("No entries logged that week yet -- nothing to reflect on.")
        return redirect(url_for("week_detail", week_start_str=monday.isoformat()))

    try:
        summary_text = generate_weekly_summary(entries)
    except Exception as exc:  # surface a clean message rather than a stack trace
        flash(f"Couldn't generate a summary: {exc}")
        return redirect(url_for("week_detail", week_start_str=monday.isoformat()))

    avg_mood = sum(e["mood_score"] for e in entries) / len(entries)
    db.upsert_weekly_summary(monday, sunday, summary_text, avg_mood, len(entries))
    flash("This week's reflection is ready.")
    return redirect(url_for("week_detail", week_start_str=monday.isoformat()))


@app.route("/weeks")
def all_weeks():
    summaries = db.get_all_weekly_summaries()
    return render_template("weeks.html", summaries=summaries)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
