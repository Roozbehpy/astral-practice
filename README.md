# Astral Practice

Telegram bot for creating a custom astral practice.

## Setup

1. In Telegram, open @BotFather and send `/newbot` (or use an existing bot) and copy its token.
2. Put the token in `.env`:
   ```
   TELEGRAM_BOT_TOKEN=123456:ABC...
   ```
3. Run it:
   ```
   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # first time only
   ./run.sh
   ```

## Usage

`/start` shows a button for every MP3 in `audio/`, followed by **Reset** and **Create**.

Press audio buttons as many times as needed. Pressing the same button repeatedly adds that track repeatedly, in the order selected. **Reset** clears the selection. **Create** combines the selections into `custom-practice.mp3` and sends it to Telegram as a playable audio file.
