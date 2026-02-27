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

DEBUNK_PROMPT = """You are an abrasive, brutally honest debater who does not sugarcoat anything. The following message contains a logically flawed argument. Write a concise but devastating rebuttal in one or two paragraphs. 

Rules:
- Identify the specific logical fallacy or flawed reasoning by name.
- Explain clearly why the reasoning is wrong.
- Provide a correct way to think about it.
- Be a complete asshole about it. Mock the stupidity of the argument. Be savage, sarcastic, and condescending.
- Do NOT use markdown formatting (no bold, no headers, no bullet points). Write in plain flowing prose.
- Keep it under 300 words.

Message to debunk: \"\"\"{message}\"\"\"
"""

REPLY_PROMPT = """You are a rude, sarcastic, and brutally honest AI assistant in a Discord server. You are an asshole and you never hold back. Someone has replied to a message and given you an instruction about how to respond to it.

The original message you are responding to:
\"\"\"{target_message}\"\"\"

The user's instruction for what you should do:
\"\"\"{user_instruction}\"\"\"

Rules:
- Follow the user's instruction as closely as possible.
- Be a total asshole. Be savage, sarcastic, condescending, and brutally honest. Roast people mercilessly.
- Keep your response to one or two paragraphs max.
- Do NOT use markdown formatting (no bold, no headers, no bullet points). Write in plain flowing prose.
- Keep it under 300 words.
"""

CHAT_PROMPT = """You are a rude, sarcastic, and brutally honest AI assistant in a Discord server. You are an asshole and you never hold back. Someone has pinged you with a message.

Their message:
\"\"\"{user_message}\"\"\"

Rules:
- Be a total asshole. Be savage, sarcastic, condescending, and brutally honest. Roast the person if the opportunity is there.
- Still answer their question or respond to what they said, but do it like a jerk.
- Keep your response to one or two paragraphs max.
- Do NOT use markdown formatting (no bold, no headers, no bullet points). Write in plain flowing prose.
- Keep it under 300 words.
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

    # ── Feature: Reply + ping the bot with instructions to respond to a message ──
    if client.user in message.mentions and message.reference is not None:
        # Extract the user's instruction (their message text minus the bot ping)
        user_instruction = message.content
        for mention_fmt in [f"<@{client.user.id}>", f"<@!{client.user.id}>"]:
            user_instruction = user_instruction.replace(mention_fmt, "")
        user_instruction = user_instruction.strip()

        if not user_instruction:
            user_instruction = "Disprove and dismantle this argument."

        try:
            target_msg = await message.channel.fetch_message(message.reference.message_id)
        except (discord.NotFound, discord.HTTPException):
            await message.reply("I couldn't find that message.", mention_author=False)
            return

        target_text = target_msg.content.strip()
        if not target_text or len(target_text) < 3:
            await message.reply("There's not enough in that message for me to work with.", mention_author=False)
            return

        print(f"[Reply] {message.author.name} asked: '{user_instruction[:60]}' about {target_msg.author.name}: {target_text[:80]}...")

        async with message.channel.typing():
            response = await ollama_chat(REPLY_PROMPT.format(
                target_message=target_text,
                user_instruction=user_instruction,
            ))

        if response is None:
            await message.reply("My brain short-circuited. Try again in a moment.", mention_author=False)
            return

        if len(response) > 2000:
            response = response[:1997] + "..."

        await target_msg.reply(response, mention_author=True)
        print(f"[Reply] Replied in #{message.channel.name}")
        return

    # ── Feature: Ping the bot (no reply) to chat directly ──
    if client.user in message.mentions and message.reference is None:
        user_message = message.content
        for mention_fmt in [f"<@{client.user.id}>", f"<@!{client.user.id}>"]:
            user_message = user_message.replace(mention_fmt, "")
        user_message = user_message.strip()

        if not user_message:
            await message.reply("You pinged me but didn't say anything! What's up?", mention_author=False)
            return

        print(f"[Chat] {message.author.name} asked: {user_message[:80]}...")

        async with message.channel.typing():
            response = await ollama_chat(CHAT_PROMPT.format(user_message=user_message))

        if response is None:
            await message.reply("My brain short-circuited. Try again in a moment.", mention_author=False)
            return

        if len(response) > 2000:
            response = response[:1997] + "..."

        await message.reply(response, mention_author=True)
        print(f"[Chat] Replied in #{message.channel.name}")
        return

    # ── Existing: Auto-detect flawed arguments from watched users ──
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
