import asyncio
import logging

from telegram import Update
from telegram.ext import ContextTypes

from bot.services.openf1 import OpenF1Client
from bot.services.scraper import fetch_all_news, fetch_all_news_with_content, fetch_article_content
from bot.services.formatter import (
    format_next_race,
    format_driver_standings,
    format_constructor_standings,
    format_schedule,
    format_race_results,
    format_news,
    format_full_article,
    format_scores,
)
from bot.services.ai import summarize_article, explain_next_race, explain_results
from bot.database.db import is_news_sent, mark_news_sent

logger = logging.getLogger(__name__)


def _get_client(context: ContextTypes.DEFAULT_TYPE) -> OpenF1Client:
    return context.bot_data["openf1"]


async def cmd_next(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    race = await client.get_next_race()
    if not race:
        await update.message.reply_text("No upcoming races found\\.", parse_mode="MarkdownV2")
        return

    text = format_next_race(race)
    await update.message.reply_text(text, parse_mode="MarkdownV2")

    # AI explanation for beginners
    from bot.utils.helpers import escape_md
    explanation = await explain_next_race(
        race.get("meeting_name", ""),
        race.get("circuit_short_name", ""),
        race.get("country_name", ""),
        race.get("date_start", ""),
    )
    if explanation:
        await update.message.reply_text(
            f"🤖 *شرح للمبتدئين:*\n\n{escape_md(explanation)}",
            parse_mode="MarkdownV2",
        )


async def cmd_standings(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    drivers, constructors = await asyncio.gather(
        client.get_driver_standings(),
        client.get_constructor_standings(),
    )
    text = format_driver_standings(drivers) + "\n\n" + format_constructor_standings(constructors)
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_schedule(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    meetings = await client.get_schedule()
    text = format_schedule(meetings)
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_results(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    session = await client.get_latest_race_session()
    if not session:
        await update.message.reply_text("No recent race results found\\.", parse_mode="MarkdownV2")
        return

    results = await client.get_race_results(session["session_key"])
    race_name = session.get("session_name", "Latest Race")
    text = format_race_results(results, race_name)
    await update.message.reply_text(text, parse_mode="MarkdownV2")

    # AI explanation of results
    if results:
        from bot.utils.helpers import escape_md
        top_names = [r.get("full_name", "?") for r in results[:5]]
        explanation = await explain_results(race_name, top_names)
        if explanation:
            await update.message.reply_text(
                f"🤖 *تحليل السباق:*\n\n{escape_md(explanation)}",
                parse_mode="MarkdownV2",
            )


async def cmd_news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("⏳ جاري جلب وترجمة الأخبار\\.\\.\\.", parse_mode="MarkdownV2")

    loop = asyncio.get_event_loop()
    # First get all headlines
    headlines = await loop.run_in_executor(None, fetch_all_news)

    # Filter out already-sent articles
    new_headlines = []
    for a in headlines:
        if not await is_news_sent(a["hash"]):
            new_headlines.append(a)

    if not new_headlines:
        await update.message.reply_text("لا توجد أخبار جديدة حالياً\\.", parse_mode="MarkdownV2")
        return

    # Fetch full content + translate + AI summary for top 5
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
                    await update.message.reply_photo(
                        photo=image_url,
                        caption=caption,
                        parse_mode="MarkdownV2",
                    )
                except Exception:
                    text = format_full_article(full)
                    await update.message.reply_text(
                        text, parse_mode="MarkdownV2", disable_web_page_preview=True
                    )
            else:
                text = format_full_article(full)
                await update.message.reply_text(
                    text, parse_mode="MarkdownV2", disable_web_page_preview=True
                )
            await mark_news_sent(full["hash"], full.get("title_ar", full["title"]), full["url"], full["source"])
        except Exception as e:
            logger.error("Error sending article: %s", e)


async def cmd_driver(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /driver <name>", parse_mode="MarkdownV2")
        return

    query = " ".join(context.args).lower()
    client = _get_client(context)
    standings = await client.get_driver_standings()

    match = None
    for d in standings:
        name = d.get("full_name", "").lower()
        short = d.get("name_acronym", "").lower()
        if query in name or query == short:
            match = d
            break

    if not match:
        await update.message.reply_text(f"Driver '{query}' not found\\.", parse_mode="MarkdownV2")
        return

    from bot.utils.helpers import escape_md
    name = escape_md(match.get("full_name", "?"))
    team = escape_md(match.get("team_name", "?"))
    pos = escape_md(str(match.get("position", "?")))
    pts = escape_md(str(match.get("points", 0)))
    text = (
        f"👤 *{name}*\n\n"
        f"🏎 Team: {team}\n"
        f"📊 Position: {pos}\n"
        f"🏆 Points: {pts}"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_team(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /team <name>", parse_mode="MarkdownV2")
        return

    query = " ".join(context.args).lower()
    client = _get_client(context)
    teams = await client.get_constructor_standings()

    match = None
    for t in teams:
        name = t.get("team_name", "").lower()
        if query in name:
            match = t
            break

    if not match:
        await update.message.reply_text(f"Team '{query}' not found\\.", parse_mode="MarkdownV2")
        return

    from bot.utils.helpers import escape_md
    name = escape_md(match.get("team_name", "?"))
    pos = escape_md(str(match.get("position", "?")))
    pts = escape_md(str(match.get("points", 0)))
    text = (
        f"🏎 *{name}*\n\n"
        f"📊 Position: {pos}\n"
        f"🏆 Points: {pts}"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_scores(update: Update, context: ContextTypes.DEFAULT_TYPE):
    client = _get_client(context)
    drivers, constructors = await asyncio.gather(
        client.get_driver_standings(),
        client.get_constructor_standings(),
    )
    text = format_scores(drivers, constructors)
    await update.message.reply_text(text, parse_mode="MarkdownV2")


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = (
        "🏎 *F1 Assistant Bot*\n\n"
        "الأوامر المتاحة:\n"
        "/next \\- السباق القادم \\+ شرح الحلبة\n"
        "/standings \\- ترتيب السائقين والفرق\n"
        "/scores \\- النقاط الكاملة\n"
        "/results \\- نتائج آخر سباق \\+ تحليل\n"
        "/schedule \\- تقويم الموسم\n"
        "/news \\- آخر الأخبار \\+ شرح مبسط\n"
        "/live \\- الجلسة الحية\n"
        "/driver \\- معلومات سائق\n"
        "/team \\- معلومات فريق"
    )
    await update.message.reply_text(text, parse_mode="MarkdownV2")
