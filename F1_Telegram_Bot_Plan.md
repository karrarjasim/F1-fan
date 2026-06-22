# F1 Assistant Telegram Bot — Project Plan

> Personal F1 monitoring assistant using **Scrapling** + **Python Telegram Bot** + **OpenF1 API**

---

## Architecture Overview

```
┌─────────────────────────────────────────────────┐
│               Telegram Bot (You)                │
│         Commands & Scheduled Messages           │
└────────────────┬────────────────────────────────┘
                 │
        ┌────────▼────────┐
        │   Bot Engine    │
        │  python-telegram│
        │     -bot        │
        └──┬─────────┬────┘
           │         │
    ┌──────▼──┐  ┌───▼──────────┐
    │ OpenF1  │  │  Scrapling   │
    │  API    │  │  Scraper     │
    │(results,│  │(news, rumors,│
    │standings│  │ articles)    │
    │telemetry│  │              │
    └────┬────┘  └──────┬───────┘
         │              │
    ┌────▼──────────────▼────┐
    │    SQLite / JSON       │
    │  (cache, sent items,   │
    │   race calendar)       │
    └────────────────────────┘
```

---

## Data Sources Strategy

### 1. OpenF1 API (FREE, no key needed) — Race Data
- **URL**: `https://api.openf1.org/v1/`
- **Use for**: Live timing, lap data, standings, race results, pit stops, driver info, race calendar
- **Endpoints**:
  - `/meetings` — race calendar & schedule
  - `/sessions` — practice, qualifying, race sessions
  - `/laps` — lap times per driver
  - `/position` — live positions
  - `/pit` — pit stop data
  - `/championship_drivers` — driver standings
  - `/championship_teams` — constructor standings
  - `/race_control` — flags, safety car, incidents
  - `/weather` — track conditions

### 2. Scrapling Scraper — News & Articles
- **Target sites** (pick 2-3 to keep it manageable):
  - `planetf1.com` — high volume F1 news
  - `autosport.com/f1` — quality analysis
  - `motorsport.com/f1` — broad coverage
  - `formula1.com` — official news
- **Use for**: Breaking news headlines, transfer rumors, regulation updates, team updates

### 3. Scrapling Scraper — Race Weekend Extras
- **Target**: `formula1.com/en/results/2026/races`
- **Use for**: Official results if API has delays, session schedules

---

## Bot Features (Commands)

### Core Commands

| Command | Description |
|---------|-------------|
| `/next` | Next race: name, circuit, date, countdown |
| `/standings` | Current driver & constructor standings |
| `/results` | Latest race results (top 10) |
| `/schedule` | Full 2026 season calendar |
| `/news` | Latest 5 F1 news headlines with links |
| `/live` | Live session status (if race weekend) |
| `/driver <name>` | Driver stats & current position |
| `/team <name>` | Team stats & both drivers |

### Automated Notifications (Scheduled)

| Notification | Trigger |
|-------------|---------|
| Race Weekend Reminder | Friday 08:00 — "Race weekend! FP1 starts at..." |
| Qualifying Reminder | Saturday 1hr before quali |
| Race Day Reminder | Sunday 1hr before race |
| Race Result Summary | ~30 min after race ends |
| News Digest | Daily at 20:00 — top 3-5 new headlines |
| Standings Update | Monday after race weekend |

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.12+ |
| Bot Framework | `python-telegram-bot` v21+ (async) |
| Web Scraping | `scrapling[fetchers]` |
| F1 Data API | OpenF1 (REST, no auth) |
| Database | SQLite (via `aiosqlite`) |
| Scheduler | `APScheduler` (built into python-telegram-bot) |
| Deployment | VPS (your own) or Railway/Render free tier |
| Config | `.env` file with `python-dotenv` |

---

## Project Structure

```
f1-telegram-bot/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Entry point, bot setup
│   ├── config.py             # Settings, env vars
│   ├── handlers/
│   │   ├── __init__.py
│   │   ├── commands.py        # /next, /standings, /results, etc.
│   │   ├── live.py            # /live session tracking
│   │   └── callbacks.py       # Inline button callbacks
│   ├── services/
│   │   ├── __init__.py
│   │   ├── openf1.py          # OpenF1 API client
│   │   ├── scraper.py         # Scrapling news scraper
│   │   └── formatter.py       # Message formatting (Markdown)
│   ├── jobs/
│   │   ├── __init__.py
│   │   ├── news_digest.py     # Scheduled news check
│   │   ├── race_reminders.py  # Race weekend notifications
│   │   └── results_notify.py  # Post-race results
│   ├── database/
│   │   ├── __init__.py
│   │   ├── db.py              # SQLite setup & queries
│   │   └── models.py          # Data models
│   └── utils/
│       ├── __init__.py
│       └── helpers.py         # Time zones, emoji, etc.
├── data/
│   └── f1_bot.db              # SQLite database
├── .env                       # BOT_TOKEN, CHAT_ID
├── requirements.txt
├── Dockerfile                 # Optional containerization
└── README.md
```

---

## Implementation Plan (Phases)

### Phase 1 — Foundation (Days 1-3)
**Goal**: Bot responds to basic commands with API data

1. Create Telegram bot via BotFather, get token
2. Set up project structure & virtual env
3. Implement `config.py` with env vars (`BOT_TOKEN`, `CHAT_ID`)
4. Build `openf1.py` — async client wrapping OpenF1 endpoints:
   - `get_next_race()` → next meeting from `/meetings?year=2026`
   - `get_standings()` → `/championship_drivers` + `/championship_teams`
   - `get_latest_results()` → latest session results
   - `get_schedule()` → full calendar
5. Build `formatter.py` — convert API data to Telegram Markdown messages
6. Implement command handlers: `/next`, `/standings`, `/schedule`, `/results`
7. Test locally

### Phase 2 — News Scraping (Days 4-6)
**Goal**: Scrape F1 news using Scrapling

1. Build `scraper.py` using Scrapling's `Fetcher`:
   ```python
   from scrapling.fetchers import Fetcher

   page = Fetcher.get('https://www.planetf1.com/', stealthy_headers=True)
   articles = page.css('article')
   for article in articles:
       title = article.css('h3::text').get()
       link = article.css('a::attr(href)').get()
       # Store in DB if new
   ```
2. Set up SQLite tables:
   - `sent_news` — track which articles were already sent (url hash, timestamp)
   - `race_cache` — cached race data to reduce API calls
3. Implement deduplication — hash URLs, only send new articles
4. Implement `/news` command — fetch & display latest headlines
5. Add error handling & retry logic for scraping failures

### Phase 3 — Scheduled Jobs (Days 7-9)
**Goal**: Automated notifications without manual commands

1. Set up APScheduler jobs in bot:
   - **News digest**: Run every 4 hours, check for new articles, send if found
   - **Race reminders**: Calculate from race calendar, schedule dynamically
   - **Post-race results**: Poll OpenF1 after expected race end time
2. Implement smart scheduling:
   ```python
   # On bot start, load calendar and schedule reminders
   races = await openf1.get_schedule()
   for race in races:
       # Schedule: Friday reminder, Quali reminder, Race reminder
       scheduler.add_job(send_reminder, 'date',
                         run_date=race['date_start'] - timedelta(hours=1))
   ```
3. Add Monday morning standings update after race weekends

### Phase 4 — Live Session Tracking (Days 10-12)
**Goal**: Real-time updates during race weekends

1. Implement race weekend detection (is today a race weekend?)
2. During live sessions, poll OpenF1 every 30-60 seconds:
   - Position changes
   - Safety car / red flag via `/race_control`
   - Pit stops
3. Send alerts for key events:
   - 🔴 Red Flag
   - 🟡 Safety Car deployed
   - 🏁 Checkered flag + top 3
   - 🔄 Lead change
4. Implement `/live` command — current session status snapshot

### Phase 5 — Polish & Deploy (Days 13-15)
**Goal**: Production-ready bot

1. Add inline keyboard buttons for interactive navigation:
   - Standings: [Drivers] [Constructors]
   - Results: [Full Grid] [Fastest Laps]
   - Schedule: pagination by month
2. Add `/driver` and `/team` commands with detailed info
3. Error handling: graceful failures, retry logic, logging
4. Rate limiting: respect OpenF1 & scraping targets
5. Deploy:
   - **Option A**: Docker on your VPS
   - **Option B**: Railway.app (free tier, easy deploy)
   - **Option C**: Oracle Cloud free tier VPS
6. Set up process manager (systemd or Docker restart policy)

---

## Key Code Snippets

### OpenF1 Client (async)
```python
import httpx

class OpenF1Client:
    BASE = "https://api.openf1.org/v1"

    def __init__(self):
        self.client = httpx.AsyncClient(timeout=15)

    async def get_next_race(self):
        resp = await self.client.get(f"{self.BASE}/meetings", params={"year": 2026})
        meetings = resp.json()
        now = datetime.utcnow()
        upcoming = [m for m in meetings if parse(m['date_start']) > now]
        return upcoming[0] if upcoming else None

    async def get_driver_standings(self, session_key: str = "latest"):
        resp = await self.client.get(f"{self.BASE}/championship_drivers",
                                     params={"session_key": session_key})
        return resp.json()

    async def get_race_control(self, session_key: str):
        resp = await self.client.get(f"{self.BASE}/race_control",
                                     params={"session_key": session_key})
        return resp.json()  # flags, safety car, etc.
```

### Scrapling News Scraper
```python
from scrapling.fetchers import Fetcher
import hashlib

class F1NewsScraper:
    SOURCES = {
        'planetf1': 'https://www.planetf1.com/',
        'autosport': 'https://www.autosport.com/f1/',
    }

    async def fetch_news(self, source: str) -> list[dict]:
        url = self.SOURCES[source]
        page = Fetcher.get(url, stealthy_headers=True)

        articles = []
        for item in page.css('article')[:10]:
            title = item.css('h3::text, h2::text').get()
            link = item.css('a::attr(href)').get()
            if title and link:
                if not link.startswith('http'):
                    link = url.rstrip('/') + link
                articles.append({
                    'title': title.strip(),
                    'url': link,
                    'hash': hashlib.md5(link.encode()).hexdigest(),
                    'source': source,
                })
        return articles
```

### Telegram Message Formatter
```python
def format_standings(drivers: list[dict]) -> str:
    lines = ["🏆 *Driver Standings*\n"]
    for i, d in enumerate(drivers[:10], 1):
        emoji = ["🥇","🥈","🥉"][i-1] if i <= 3 else f"{i}."
        lines.append(f"{emoji} {d['full_name']} — {d['points']} pts")
    return "\n".join(lines)

def format_next_race(race: dict) -> str:
    from datetime import datetime
    start = datetime.fromisoformat(race['date_start'].replace('+00:00',''))
    delta = start - datetime.utcnow()
    return (
        f"🏎 *Next Race*\n\n"
        f"📍 {race['meeting_name']}\n"
        f"📅 {start.strftime('%B %d, %Y')}\n"
        f"⏳ {delta.days} days to go!"
    )

def format_news(articles: list[dict]) -> str:
    lines = ["📰 *Latest F1 News*\n"]
    for a in articles[:5]:
        lines.append(f"• [{a['title']}]({a['url']})")
    return "\n".join(lines)
```

---

## SQLite Schema

```sql
CREATE TABLE sent_news (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url_hash TEXT UNIQUE NOT NULL,
    title TEXT,
    url TEXT,
    source TEXT,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE race_cache (
    meeting_key INTEGER PRIMARY KEY,
    meeting_name TEXT,
    date_start TEXT,
    date_end TEXT,
    country_name TEXT,
    circuit_short_name TEXT,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE session_cache (
    session_key INTEGER PRIMARY KEY,
    meeting_key INTEGER,
    session_name TEXT,
    session_type TEXT,  -- Practice, Qualifying, Race
    date_start TEXT,
    date_end TEXT,
    FOREIGN KEY (meeting_key) REFERENCES race_cache(meeting_key)
);
```

---

## Environment Variables

```env
# .env
BOT_TOKEN=your_telegram_bot_token
CHAT_ID=your_personal_chat_id
TIMEZONE=Asia/Baghdad
NEWS_CHECK_INTERVAL=14400    # 4 hours in seconds
LIVE_POLL_INTERVAL=30        # seconds during live sessions
```

---

## Dependencies (requirements.txt)

```
python-telegram-bot[job-queue]>=21.0
scrapling[fetchers]
httpx
aiosqlite
python-dotenv
python-dateutil
```

---

## Deployment Notes

### Docker (Recommended)
```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install "scrapling[fetchers]" && scrapling install
COPY . .
CMD ["python", "-m", "bot.main"]
```

### Quick Start
```bash
# 1. Clone & setup
git clone <your-repo>
cd f1-telegram-bot
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
scrapling install  # browser deps for Scrapling

# 2. Configure
cp .env.example .env
# Edit .env with your BOT_TOKEN and CHAT_ID

# 3. Run
python -m bot.main
```

---

## Estimated Timeline

| Phase | Duration | Deliverable |
|-------|----------|-------------|
| Phase 1 — Foundation | 3 days | Bot with /next, /standings, /schedule, /results |
| Phase 2 — News Scraping | 3 days | /news command + deduplication |
| Phase 3 — Scheduled Jobs | 3 days | Auto reminders + news digest |
| Phase 4 — Live Tracking | 3 days | Real-time race alerts |
| Phase 5 — Polish & Deploy | 3 days | Production deployment |
| **Total** | **~15 days** | Full F1 assistant bot |

---

## Future Enhancements (After MVP)

- **Weather integration**: Track weather during race weekends
- **Driver comparison**: `/compare VER HAM` — head-to-head stats
- **Prediction game**: Guess podium before each race, track your score
- **Multi-language**: Arabic support for messages
- **Voice notes**: Send race highlights summary as voice
- **Fantasy F1 tracker**: Track your fantasy team points
