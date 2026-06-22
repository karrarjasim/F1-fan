import logging

from telegram.ext import ContextTypes

from bot.config import CHAT_ID
from bot.services.openf1 import OpenF1Client
from bot.services.formatter import format_race_results

logger = logging.getLogger(__name__)


async def check_race_results(context: ContextTypes.DEFAULT_TYPE):
    logger.info("Checking for race results")
    client: OpenF1Client = context.bot_data["openf1"]

    session = await client.get_latest_race_session()
    if not session:
        return

    session_key = session["session_key"]
    # Check if we already sent results for this session
    sent_key = f"results_sent_{session_key}"
    if context.bot_data.get(sent_key):
        return

    results = await client.get_race_results(session_key)
    if not results:
        return

    race_name = session.get("session_name", "Race")
    text = format_race_results(results, race_name)

    await context.bot.send_message(
        chat_id=CHAT_ID,
        text=text,
        parse_mode="MarkdownV2",
    )
    context.bot_data[sent_key] = True
    logger.info("Sent race results for session %s", session_key)
