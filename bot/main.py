import logging
import os

from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler

from bot.config import BOT_TOKEN, NEWS_CHECK_INTERVAL
from bot.database.db import init_db
from bot.services.openf1 import OpenF1Client
from bot.handlers.commands import (
    cmd_start,
    cmd_next,
    cmd_standings,
    cmd_scores,
    cmd_schedule,
    cmd_results,
    cmd_news,
    cmd_driver,
    cmd_team,
)
from bot.handlers.live import cmd_live
from bot.handlers.callbacks import button_callback
from bot.jobs.news_digest import news_digest_job
from bot.jobs.race_reminders import schedule_race_reminders
from bot.jobs.results_notify import check_race_results

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


async def post_init(app):
    # Ensure data directory exists
    os.makedirs(os.path.join(os.path.dirname(os.path.dirname(__file__)), "data"), exist_ok=True)

    # Initialize database
    await init_db()

    # Initialize OpenF1 client
    client = OpenF1Client()
    app.bot_data["openf1"] = client

    # Schedule recurring jobs — first run 30s after startup, then every NEWS_CHECK_INTERVAL
    app.job_queue.run_repeating(
        news_digest_job,
        interval=NEWS_CHECK_INTERVAL,
        first=30,
        name="news_digest",
    )

    app.job_queue.run_repeating(
        check_race_results,
        interval=1800,  # Check every 30 min
        first=60,
        name="results_check",
    )

    # Schedule race reminders from calendar
    await schedule_race_reminders(app)

    logger.info("Bot initialized successfully")


async def post_shutdown(app):
    client: OpenF1Client = app.bot_data.get("openf1")
    if client:
        await client.close()
    logger.info("Bot shut down")


def main():
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN not set. Copy .env.example to .env and configure it.")
        return

    app = (
        ApplicationBuilder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    # Register command handlers
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_start))
    app.add_handler(CommandHandler("next", cmd_next))
    app.add_handler(CommandHandler("standings", cmd_standings))
    app.add_handler(CommandHandler("scores", cmd_scores))
    app.add_handler(CommandHandler("schedule", cmd_schedule))
    app.add_handler(CommandHandler("results", cmd_results))
    app.add_handler(CommandHandler("news", cmd_news))
    app.add_handler(CommandHandler("live", cmd_live))
    app.add_handler(CommandHandler("driver", cmd_driver))
    app.add_handler(CommandHandler("team", cmd_team))

    # Register callback handler for inline buttons
    app.add_handler(CallbackQueryHandler(button_callback))

    logger.info("Starting bot...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
