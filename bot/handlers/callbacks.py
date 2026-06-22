import logging

from telegram import Update
from telegram.ext import ContextTypes

from bot.services.openf1 import OpenF1Client
from bot.services.formatter import format_driver_standings, format_constructor_standings

logger = logging.getLogger(__name__)


def _get_client(context: ContextTypes.DEFAULT_TYPE) -> OpenF1Client:
    return context.bot_data["openf1"]


async def button_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    client = _get_client(context)
    data = query.data

    if data == "standings_drivers":
        drivers = await client.get_driver_standings()
        text = format_driver_standings(drivers)
    elif data == "standings_constructors":
        constructors = await client.get_constructor_standings()
        text = format_constructor_standings(constructors)
    else:
        text = "Unknown action\\."

    await query.edit_message_text(text, parse_mode="MarkdownV2")
