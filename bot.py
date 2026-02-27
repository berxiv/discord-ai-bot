import os
import discord
import aiohttp
import json
from dotenv import load_dotenv

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "deepseek-v3.1:671b-cloud")

# Usernames to monitor (without the #discriminator, just the username)
WATCHED_USERS = [u.strip().lower() for u in os.getenv("WATCHED_USERS", "isaiah_36070").split(",")]

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


async def ollama_chat(prompt: str) -> str | None:
    """Send a prompt to the local Ollama instance and return the response text."""
    payload = {
        "model": OLLAMA_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{OLLAMA_URL}/api/chat",
                json=payload,
                timeout=aiohttp.ClientTimeout(total=120),
            ) as resp:
                if resp.status != 200:
                    print(f"[Ollama] HTTP {resp.status}: {await resp.text()}")
                    return None
                data = await resp.json()
                return data["message"]["content"]
    except Exception as e:
        print(f"[Ollama] Error: {e}")
        return None


DETECT_PROMPT = """You are a logical fallacy detector. Analyze the following message and determine whether it contains a logically flawed argument, logical fallacy, or clearly faulty reasoning.

IMPORTANT RULES:
- Only flag CLEAR logical fallacies or obviously flawed reasoning (e.g. ad hominem, straw man, false dichotomy, slippery slope, appeal to authority, circular reasoning, etc.)
- Do NOT flag casual conversation, opinions, jokes, questions, or simple statements of preference.
- A message must be making an ARGUMENT or CLAIM with faulty reasoning to count as logically flawed.

Respond with EXACTLY one word: "YES" if it contains a logically flawed argument, or "NO" if it does not.

Message: \"\"\"{message}\"\"\"
"""

DEBUNK_PROMPT = """You are a sharp, witty debater. The following message contains a logically flawed argument. Write a concise but devastating rebuttal in one or two paragraphs. 

Rules:
- Identify the specific logical fallacy or flawed reasoning by name.
- Explain clearly why the reasoning is wrong.
- Provide a correct way to think about it.
- Keep the tone confident and slightly witty, but not mean-spirited.
- Do NOT use markdown formatting (no bold, no headers, no bullet points). Write in plain flowing prose.
- Keep it under 300 words.

Message to debunk: \"\"\"{message}\"\"\"
"""


@client.event
async def on_ready():
    print(f"Bot online as {client.user}  |  Watching: {', '.join(WATCHED_USERS)}")
    print(f"Ollama: {OLLAMA_URL}  |  Model: {OLLAMA_MODEL}")


@client.event
async def on_message(message: discord.Message):
    # Ignore own messages and bots
    if message.author == client.user or message.author.bot:
        return

    # Check if the message author is one of the watched users
    author_name = message.author.name.lower()
    if author_name not in WATCHED_USERS:
        return

    text = message.content.strip()
    if not text or len(text) < 10:
        return  # skip very short / empty messages

    print(f"[Detect] Checking message from {message.author.name}: {text[:80]}...")

    # Step 1 — Ask the AI if the message is logically flawed
    detection = await ollama_chat(DETECT_PROMPT.format(message=text))
    if detection is None:
        print("[Detect] Ollama returned no response.")
        return

    verdict = detection.strip().upper()
    print(f"[Detect] Verdict: {verdict}")

    if "YES" not in verdict:
        return  # message is fine, stay silent

    # Step 2 — Construct the debunking argument
    print("[Debunk] Generating rebuttal...")
    rebuttal = await ollama_chat(DEBUNK_PROMPT.format(message=text))
    if rebuttal is None:
        print("[Debunk] Ollama returned no response.")
        return

    # Discord has a 2000-char limit per message
    if len(rebuttal) > 2000:
        rebuttal = rebuttal[:1997] + "..."

    await message.reply(rebuttal, mention_author=True)
    print(f"[Debunk] Replied in #{message.channel.name}")


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        print("ERROR: Set DISCORD_TOKEN in your .env file.")
        raise SystemExit(1)
    client.run(DISCORD_TOKEN)
