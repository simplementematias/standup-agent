"""
Posts a message to the Discord webhook defined in .env.

Usage:
    python tools/post_discord.py "Your message here"
"""

import os
import sys
import requests
from dotenv import load_dotenv

load_dotenv()

def post_discord(message: str) -> None:
    url = os.environ["DISCORD_WEBHOOK_URL"]
    payload = {"content": message}
    response = requests.post(url, json=payload, timeout=15)
    response.raise_for_status()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python tools/post_discord.py \"message\"")
        sys.exit(1)
    post_discord(sys.argv[1])
    print("Message posted to Discord.")
