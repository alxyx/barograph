"""Calls the Claude API to turn a week of journal entries into a short reflection."""
import os
import anthropic

MODEL = "claude-sonnet-5"  # swap to "claude-haiku-4-5-20251001" for a cheaper/faster call

MOOD_WORDS = {1: "stormy", 2: "cloudy", 3: "overcast", 4: "clear", 5: "bright"}

SYSTEM_PROMPT = """You write short, warm weekly reflections for a personal journal app \
called Barograph. You are given a week's worth of dated entries, each with a 1-5 mood \
reading (1 = stormy, 5 = bright) and a short note the person wrote that day.

Write a reflection of 120-180 words that:
- Notices real patterns across the week (what came up more than once, what shifted, \
  what stayed steady) rather than restating each day in order.
- Is specific: refer to actual things the person mentioned, in your own words.
- Keeps a grounded, plain-spoken tone. Not therapy-speak, not forced positivity.
- Ends with one open, gentle observation or question for them to sit with -- not advice, \
  not a to-do list.

Do not diagnose, label, or speculate about any mental health condition. Do not use \
clinical language. If entries mention anything serious like self-harm, crisis, or \
severe distress, do not try to counsel them yourself -- just note plainly that the week \
looked heavy and that talking to someone they trust or a professional could help.

Output plain text only, no headers, no markdown, no preamble."""


def build_user_prompt(entries):
    lines = []
    for e in entries:
        word = MOOD_WORDS.get(e["mood_score"], "")
        note = e["note"].strip() or "(no note)"
        lines.append(f"{e['entry_date'].isoformat()} - mood {e['mood_score']}/5 ({word}): {note}")
    return "This week's entries:\n\n" + "\n".join(lines)


def generate_weekly_summary(entries: list) -> str:
    """entries: list of dict-like rows with entry_date, mood_score, note. Must be non-empty."""
    if not entries:
        raise ValueError("Can't summarize a week with no entries.")

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not set. Add your API key from "
            "console.anthropic.com to your environment variables."
        )

    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model=MODEL,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_prompt(entries)}],
    )
    return "".join(block.text for block in message.content if block.type == "text").strip()
