# F1 Fan — Telegram Bot

A personal Formula 1 Telegram bot written in Python. It delivers race data, live
session tracking, and automated F1 news digests straight to a single Telegram chat.

## Features

- **Race data** via the free [OpenF1 API](https://api.openf1.org/v1/) — schedule,
  results, standings, drivers, and teams.
- **Live tracking** — polls OpenF1 every 30–60s during race weekends.
- **News digest** — scrapes F1 news (PlanetF1, Autosport, etc.) and sends a
  deduplicated digest once every 24 hours.
- **Race reminders** — dynamically scheduled from the race calendar at startup.
- **Single-user** — all messages are sent to one configured `CHAT_ID`.

## Tech Stack

- Python 3.12+, fully async (asyncio)
- [python-telegram-bot](https://python-telegram-bot.org/) v21+ with the built-in
  APScheduler job queue
- `httpx` for async HTTP (OpenF1 client)
- `scrapling[fetchers]` for news scraping
- `aiosqlite` for SQLite persistence
- `python-dotenv` for configuration

## Commands

| Command       | Description                              |
| ------------- | ---------------------------------------- |
| `/next`       | Next race and session times              |
| `/schedule`   | Full season calendar                     |
| `/results`    | Latest race results                      |
| `/standings`  | Drivers' championship standings          |
| `/scores`     | Constructors' standings                  |
| `/news`       | Latest F1 news                           |
| `/live`       | Live session tracking                    |
| `/driver`     | Driver information                       |
| `/team`       | Team information                         |
| `/start`, `/help` | Show available commands              |

## Setup

```bash
# Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
scrapling install               # installs browser dependencies for scraping

# Configure environment
cp .env.example .env            # then edit .env with your values

# Run
python -m bot.main
```

## Docker

```bash
docker build -t f1-bot .
docker run --env-file .env f1-bot
```

## Configuration

Create a `.env` file (see `.env.example`):

| Variable              | Description                                         | Default |
| --------------------- | --------------------------------------------------- | ------- |
| `BOT_TOKEN`           | Telegram bot token from BotFather                   | —       |
| `CHAT_ID`             | Target Telegram chat ID                             | —       |
| `TIMEZONE`            | Your timezone (e.g. `Asia/Baghdad`)                 | `Asia/Baghdad` |
| `NEWS_CHECK_INTERVAL` | Seconds between news digests (`86400` = 24 hours)   | `86400` |
| `LIVE_POLL_INTERVAL`  | Seconds between live session polls                  | `30`    |
| `GROQ_API_KEY`        | Optional Groq API key                               | —       |

## Project Structure

```
bot/
├── main.py              # Entry point, bot setup, job scheduling
├── config.py            # Settings loaded from .env
├── handlers/            # Telegram command handlers
├── services/            # OpenF1 client, news scraper, message formatter
├── jobs/                # Scheduled tasks (news digest, race reminders, results)
├── database/            # SQLite via aiosqlite
└── utils/               # Timezone conversion and helpers
```

## License

Personal project — provided as-is.
