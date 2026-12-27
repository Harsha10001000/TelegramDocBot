#!/bin/bash
mkdir -p ~/.telegramdocbot
if [ ! -f ~/.telegramdocbot/.env ]; then
  echo "Enter Telegram bot token (from @BotFather):"
  read -s T; echo
  echo "Enter Gemini API key (or press Enter to skip):"
  read -s G; echo
  printf "TELEGRAM_BOT_TOKEN=%s\nGEMINI_API_KEY=%s\nGEMINI_MODEL=gemini-3.5-flash-lite\n" "$T" "$G" > ~/.telegramdocbot/.env
  chmod 600 ~/.telegramdocbot/.env
fi
pip install -q pypdf
python bot.py
