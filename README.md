# TelegramDocBot

Ask questions about your documents inside Telegram. Send a PDF/TXT/MD file to the bot, then ask questions — answers come only from your documents, with source citations.

## Features
- Telegram bot (Bot API, long polling, no web server needed)
- Upload .txt / .md / .pdf documents per user
- Document chunking + SQLite storage, per-user isolation
- Keyword retrieval + Google Gemini AI answers with citations
- Honest "not found in your documents" behaviour
- Offline smart-search fallback when no AI key
- Commands: /start, /docs, /clear
- Runs on Android with Termux, no heavy dependencies

## Run (Termux)
1. Create bot with @BotFather in Telegram, copy token
2. `bash start.sh` and paste token + Gemini key (hidden entry)
3. Open your bot in Telegram, send /start, upload a document, ask a question

## Tech
Python, SQLite, Telegram Bot API, Google Gemini API, pypdf. Tests with pytest (network mocked).
