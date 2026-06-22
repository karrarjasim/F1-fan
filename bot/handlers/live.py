import logging
from datetime import datetime, timezone

from telegram import Update
from telegram.ext import ContextTypes
from dateutil.parser import parse as parse_date

from bot.services.openf1 import OpenF1Client
from bot.services.formatter import format_live_positions, format_race_control_event
from bot.utils.helpers import escape_md

logger = logging.getLogger(__name__)


def _get_client(context: ContextTypes.DEFAULT_TYPE) -> OpenF1Client:
    return context.bot_data["openf1"]


async def _find_active_session(client: OpenF1Client) -> dict | None:
    meetings = await client.get_schedule()
    now = datetime.now(timezone.utc)

    # Find current or most recent meeting within a race weekend window
    for m in sorted(meetings, key=lambda x: x.get("date_start", ""), reverse=True):
        try:
            start = parse_date(m["date_start"])
        except (KeyError, ValueError):
            continue

        # Check if we're within the race weekend window (start - 1 day to start + 3 days)
        from datetime import timedelta
        window_start = start - timedelta(days=1)
        window_end = start + timedelta(days=3)
        if window_start <= now <= window_end:
            sessions = await client.get_sessions(m["meeting_key"])
            # Find active or most recent session
            for s in sorted(sessions, key=lambda x: x.get("date_start", ""), reverse=True):
                try:
                    s_start = parse_date(s["date_start"])
                    s_end_str = s.get("date_end")
                    if s_end_str:
                        s_end = parse_date(s_end_str)
                    else:
                        s_end = s_start + timedelta(hours=3)

                    if s_start <= now <= s_end:
                        return s
                except (KeyError, ValueError):
                    continue
            # Return the most recent session if none is active
            if sessions:
                return sessions[-1]
    return None


async def cmd_live(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    session = await _find_active_session(client)

    if not session:
        await update.message.reply_text(
            "No active session right now\\. Check /next for the upcoming race\\.",
            parse_mode="MarkdownV2",
        )
        return

    session_key = session["session_key"]
    session_name = session.get("session_name", "Session")

    positions = await client.get_positions(session_key)
    text = format_live_positions(positions, session_name)

    # Append recent race control events
    rc_events = await client.get_race_control(session_key)
    if rc_events:
        recent = rc_events[-3:]
        text += "\n\n📢 *Recent Events*\n"
        for ev in recent:
            text += "\n" + format_race_control_event(ev)

    await update.message.reply_text(text, parse_mode="MarkdownV2")
