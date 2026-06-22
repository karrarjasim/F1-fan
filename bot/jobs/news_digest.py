import asyncio
import logging

from telegram.ext import ContextTypes

from bot.config import CHAT_ID
from bot.services.scraper import fetch_all_news, fetch_article_content
from bot.services.formatter import format_full_article
from bot.services.ai import summarize_article
from bot.database.db import is_news_sent, mark_news_sent

logger = logging.getLogger(__name__)


async def news_digest_job(context: ContextTypes.DEFAULT_TYPE):
    logger.info("Running news digest job")
    loop = asyncio.get_event_loop()
    headlines = await loop.run_in_executor(None, fetch_all_news)

    new_headlines = []
    for a in headlines:
        if not await is_news_sent(a["hash"]):
            new_headlines.append(a)

    if not new_headlines:
        logger.info("No new articles found")
        return

    # Fetch full content + translate + AI summary for top 5
    sent = 0
    for article in new_headlines[:5]:
        try:
            full = await loop.run_in_executor(None, fetch_article_content, article)
            # Get AI summary for beginners
            summary = await summarize_article(
                full.get("title_en", full["title"]),
                full.get("body_en", ""),
            )
            if summary:
                full["ai_summary"] = summary

            image_url = full.get("image_url", "")
            if image_url:
                caption = format_full_article(full, as_caption=True)
                try:
                    await context.bot.send_photo(
                        chat_id=CHAT_ID,
                        photo=image_url,
                        caption=caption,
                        parse_mode="MarkdownV2",
                    )
                except Exception:
                    text = format_full_article(full)
                    await context.bot.send_message(
                        chat_id=CHAT_ID,
                        text=text,
                        parse_mode="MarkdownV2",
                        disable_web_page_preview=True,
                    )
            else:
                text = format_full_article(full)
                await context.bot.send_message(
                    chat_id=CHAT_ID,
                    text=text,
                    parse_mode="MarkdownV2",
                    disable_web_page_preview=True,
                )
            await mark_news_sent(full["hash"], full.get("title_ar", full["title"]), full["url"], full["source"])
            sent += 1
        except Exception as e:
            logger.error("Error sending digest article: %s", e)

    logger.info("Sent %d new articles in digest", sent)
