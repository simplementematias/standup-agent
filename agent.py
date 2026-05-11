"""
Standup Agent — orchestrates the daily standup summary.

Workflow: workflows/standup.md
1. Fetch today's rows from Google Sheet
2. Group tasks by person
3. Summarize with Claude
4. Post to Discord

Usage:
    python agent.py hello      # sanity-check API call
    python agent.py summarize  # test the summarizer with fake data
    python agent.py            # run the full pipeline (sheet → Claude → Discord)
"""

import os
import sys
from datetime import date
from collections import defaultdict

import anthropic
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding="utf-8")

from tools.fetch_sheet import fetch_sheet
from tools.fetch_github import fetch_from_github
from tools.post_discord import post_discord

load_dotenv()

_d = date.today()
TODAY = f"{_d.day}/{_d.month}/{_d.year}"  # matches sheet format e.g. "24/4/2026"

SYSTEM_PROMPT = """\
You are an engineering manager writing a quick morning standup digest for your team.

Rules:
- Write EXACTLY 6 sentences total — no more, no less.
- Cover each person. Start their sentence with their name.
- Tone: direct and slightly informal — sharp EM at 8am, no coffee yet. \
No corporate filler, no cheerleading. Contractions are fine.
- Keep each sentence short and punchy. One idea per sentence. \
Break up compound thoughts instead of stringing clauses together.
- Never repeat information already stated in a previous sentence.
- End with exactly this structure: "The key thing to watch today is [specific item]."\
"""

FAKE_LOG = """\
Ana: merged PR #88 — refactored the auth token refresh logic
Ana: opened issue #91 — intermittent 401s on mobile after token refresh, root cause unknown
Ana: blocked on QA sign-off for the refresh fix, waiting on Carlos
Carlos: deployed hotfix v2.3.1 to staging for the payment timeout regression
Carlos: hotfix tests passing on staging, awaiting prod deploy window at 18:00
Carlos: updated Jira tickets EPD-204 and EPD-205 to reflect new deploy timeline
Sofia: completed data migration script for legacy user records (42k rows tested)
Sofia: found schema mismatch in the `preferences` table — nullable field treated as required
Sofia: raised blocker in #dev-ops, needs DBA review before migration can run on prod
Sofia: commit 9f3a12 — added null-safety checks as a temporary workaround\
"""


def summarize_activity(activity_log: str) -> str:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=500,
        temperature=0.3,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": activity_log}],
    )
    return message.content[0].text.strip()


def test_claude():
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=32,
        messages=[{"role": "user", "content": "Reply with: API connection OK"}],
    )
    print(message.content[0].text.strip())


# --- Full pipeline ---

def group_by_person(rows: list[dict]) -> dict[str, list[str]]:
    grouped = defaultdict(list)
    for row in rows:
        if row.get("Date", "").strip() == TODAY:
            person = row.get("Person", "").strip()
            task = row.get("Task", "").strip()
            if person and task:
                grouped[person].append(task)
    return dict(grouped)


def grouped_to_log(grouped: dict[str, list[str]]) -> str:
    lines = []
    for person, tasks in grouped.items():
        for task in tasks:
            lines.append(f"{person}: {task}")
    return "\n".join(lines)


ALLOWED_EMOJI = {"📋", "📝"}


def sanitize(text: str) -> str:
    text = text.replace(" — ", " - ").replace("—", " - ")  # em dash
    text = text.replace(" – ", " - ").replace("–", " - ")  # en dash
    return "".join(
        ch for ch in text if ord(ch) < 128 or ch in ALLOWED_EMOJI
    )


def build_detail(grouped: dict[str, list[str]]) -> str:
    sections = []
    for person, tasks in grouped.items():
        bullets = "\n".join(f"- {sanitize(task)}" for task in tasks)
        sections.append(f"**{person}**\n{bullets}")
    return "\n\n".join(sections)


def build_discord_message(grouped: dict[str, list[str]]) -> str:
    detail = build_detail(grouped)
    summary = sanitize(summarize_activity(grouped_to_log(grouped)))
    return f"📋 Detail\n{detail}\n---------------\n📝 Summary\n{summary}"


def fetch_github_all(usernames: list[str]) -> dict[str, list[str]]:
    grouped = {}
    for username in usernames:
        try:
            print(f"Fetching GitHub data for {username}...")
            lines = fetch_from_github(username)
            if lines:
                grouped[username] = [line.partition(": ")[2] for line in lines]
        except Exception as e:
            print(f"GitHub fetch failed for {username}: {e}")
    return grouped


def main():
    print("Fetching sheet data...")
    rows = fetch_sheet()
    grouped = group_by_person(rows)

    github_usernames_raw = os.environ.get("GITHUB_USERNAMES", "")
    github_usernames = [u.strip() for u in github_usernames_raw.split(",") if u.strip()]

    if github_usernames:
        github_grouped = fetch_github_all(github_usernames)
        for person, tasks in github_grouped.items():
            if person in grouped:
                grouped[person].extend(tasks)
            else:
                grouped[person] = tasks

    if not grouped:
        msg = f"No standup entries found for today ({TODAY})."
        print(msg)
        post_discord(msg)
        return

    print(f"Found entries for: {', '.join(grouped.keys())}")

    print("Summarizing with Claude...")
    message = build_discord_message(grouped)
    print(f"\n{message}\n")

    print("Posting to Discord...")
    post_discord(message)
    print("Done.")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else None

    if cmd == "hello":
        test_claude()
    elif cmd == "summarize":
        fake_grouped = defaultdict(list)
        for line in FAKE_LOG.strip().splitlines():
            person, _, task = line.partition(": ")
            fake_grouped[person.strip()].append(task.strip())
        print(build_discord_message(dict(fake_grouped)))
    else:
        main()
