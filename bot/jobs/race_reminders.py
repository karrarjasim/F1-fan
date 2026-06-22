import asyncio
import logging
from datetime import timedelta

from dateutil.parser import parse as parse_date
from telegram.ext import ContextTypes

from bot.config import CHAT_ID
from bot.services.openf1 import OpenF1Client
from bot.utils.helpers import escape_md, to_local

logger = logging.getLogger(__name__)


async def send_race_reminder(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data
    name = escape_md(data.get("meeting_name", "Race"))
    session_type = escape_md(data.get("session_type", "Session"))
    time_str = escape_md(data.get("time_str", ""))

    text = f"🏁 *{session_type} Reminder*\n\n📍 {name}\n⏰ Starting at {time_str}"
    await context.bot.send_message(
        chat_id=CHAT_ID,
        text=text,
        parse_mode="MarkdownV2",
    )


async def schedule_race_reminders(app):
    client: OpenF1Client = app.bot_data["openf1"]
    meetings = await client.get_schedule()

    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    scheduled = 0

    for meeting in meetings:
        try:
            meeting_start = parse_date(meeting["date_start"])
        except (KeyError, ValueError):
            continue

        if meeting_start < now:
            continue

        sessions = await client.get_sessions(meeting["meeting_key"])
        await asyncio.sleep(0.5)  # pace requests to avoid 429s
        for session in sessions:
            try:
                s_start = parse_date(session["date_start"])
            except (KeyError, ValueError):
                continue

            reminder_time = s_start - timedelta(hours=1)
            if reminder_time < now:
                continue

            local_time = to_local(s_start)
            time_str = local_time.strftime("%H:%M %Z")

            app.job_queue.run_once(
                send_race_reminder,
                when=reminder_time,
                data={
                    "meeting_name": meeting.get("meeting_name", ""),
                    "session_type": session.get("session_type", "Session"),
                    "time_str": time_str,
                },
                name=f"reminder_{session.get('session_key', '')}",
            )
            scheduled += 1

    logger.info("Scheduled %d race reminders", scheduled)
