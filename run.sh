#!/bin/zsh
# Start the Astral Practice Mini App and Telegram bot.
cd "$(dirname "$0")"
export MINI_APP_URL="https://roozbehpy.github.io/astral-practice/"
.venv/bin/python mini_app.py &
mini_app_pid=$!
trap 'kill "$mini_app_pid" 2>/dev/null' EXIT INT TERM
exec .venv/bin/python bot.py
