# 🧠 Fallacy Destroyer Bot

A Discord bot that silently watches a target user's messages, detects logical fallacies using a locally-hosted AI, and replies with a devastating rebuttal.

> **Powered by [Ollama](https://ollama.com)** — runs 100% locally, no API keys, no cloud.

---

### ⚡ Quick Start

```bash
pip install -r requirements.txt
```

1. Paste your **Discord bot token** into `.env`
2. Set the **username(s)** to watch in `WATCHED_USERS`
3. Make sure Ollama is running with your model
4. Launch:

```bash
python bot.py
```

---

### 🔧 Configuration (`.env`)

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Your bot token from the [Developer Portal](https://discord.com/developers/applications) |
| `WATCHED_USERS` | Comma-separated usernames to monitor |
| `OLLAMA_URL` | Ollama endpoint (default: `http://localhost:11434`) |
| `OLLAMA_MODEL` | Model to use (default: `deepseek-v3.1:671b-cloud`) |

---

### 🧩 How It Works

```
User sends message  →  AI checks for logical fallacies
                            ├─ No fallacy found  →  silence
                            └─ Fallacy detected  →  AI crafts rebuttal  →  replies in chat
```

---

### 📋 Bot Permissions

Enable **Message Content Intent** in the Developer Portal, and invite with `Send Messages` + `Read Message History` permissions.
