# Chow Tai Fook HK Stock & Price Tracker Bot

A lightweight Telegram bot that tracks stock status and latest `HK$` prices for Chow Tai Fook HK (`chowtaifook.com/zh-hk`) items using Jina Reader (`r.jina.ai`)—zero external API keys required.

## Files

- `main.py` — Bot handlers, dynamic menu sync, and stock/price parser
- `products.json` — Tracked product commands, names, and eShop URLs
- `requirements.txt` — Dependencies (`python-telegram-bot`, `requests`)
- `.gitignore` — Excludes `config.ini` from Git
- `config.ini` — *(Local/host only)* Telegram bot token

## Setup (Bot-Hosting.net)

1. Create `config.ini` directly on your host (never commit to GitHub):
   ```ini
   [telegram]
   token = YOUR_TELEGRAM_BOT_TOKEN
   ```
2. Connect this GitHub repository under **More → GitHub**, select `main`, and click **Pull now**.

## Commands

| Command | Action |
| :--- | :--- |
| `/<command>` | Check stock and `HK$` price for a specific item (e.g., `/eof1255`, `/eof213`) |
| `/checkall` | Check all items in `products.json` |
| `/reload` | Reload `products.json` and update the Telegram menu without restarting |
