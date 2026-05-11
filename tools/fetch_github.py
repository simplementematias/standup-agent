"""
Fetches recent push activity from the public GitHub API for a given user.
Returns formatted lines matching the sheet log format:
    "username: [repo] commit message"

Usage:
    python tools/fetch_github.py <username>
"""

import sys
import requests
from datetime import datetime, timezone, timedelta


def fetch_from_github(username: str, since_hours: int = 168) -> list[str]:
    url = f"https://api.github.com/users/{username}/events"
    headers = {"Accept": "application/vnd.github.v3+json"}

    response = requests.get(url, headers=headers, timeout=15)
    response.raise_for_status()

    events = response.json()
    cutoff = datetime.now(timezone.utc) - timedelta(hours=since_hours)

    lines = []
    for event in events:
        if event.get("type") != "PushEvent":
            continue

        created_at = datetime.fromisoformat(event["created_at"].replace("Z", "+00:00"))
        if created_at < cutoff:
            continue

        repo = event["repo"]["name"]
        commits = event.get("payload", {}).get("commits", [])
        for commit in commits:
            message = commit.get("message", "").splitlines()[0]
            if message:
                lines.append(f"{username}: [{repo}] {message}")

    return lines


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/fetch_github.py <username>")
        sys.exit(1)
    username = sys.argv[1]
    since = int(sys.argv[2]) if len(sys.argv) > 2 else 168
    results = fetch_from_github(username, since_hours=since)
    if results:
        for line in results:
            print(line)
    else:
        print(f"No push events found for {username} in the last {since_hours} hours.")
