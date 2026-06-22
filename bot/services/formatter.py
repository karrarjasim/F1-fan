from datetime import datetime, timezone
from dateutil.parser import parse as parse_date

from bot.utils.helpers import escape_md, format_countdown, to_local


def _pts(value) -> str:
    """Format points value with MarkdownV2 escaping."""
    n = float(value) if value else 0
    # Show as integer if no decimals
    s = str(int(n)) if n == int(n) else str(n)
    return escape_md(s)


def format_next_race(race: dict) -> str:
    start = parse_date(race["date_start"])
    local_start = to_local(start)
    delta = start - datetime.now(timezone.utc)
    name = escape_md(race.get("meeting_name", "TBA"))
    country = escape_md(race.get("country_name", ""))
    circuit = escape_md(race.get("circuit_short_name", ""))
    countdown = escape_md(format_countdown(delta))
    date_str = escape_md(local_start.strftime("%B %d, %Y"))

    return (
        f"🏎 *Next Race*\n\n"
        f"📍 *{name}*\n"
        f"🏁 {circuit}, {country}\n"
        f"📅 {date_str}\n"
        f"⏳ {countdown}"
    )


def format_driver_standings(drivers: list[dict]) -> str:
    if not drivers:
        return "No standings data available\\."

    lines = ["🏆 *Driver Standings*\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, d in enumerate(drivers[:10], 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        name = escape_md(d.get("full_name", d.get("driver_number", "?")))
        pts = _pts(d.get("points", 0))
        lines.append(f"{prefix} {name} — {pts} pts")
    return "\n".join(lines)


def format_constructor_standings(teams: list[dict]) -> str:
    if not teams:
        return "No standings data available\\."

    lines = ["🏗 *Constructor Standings*\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, t in enumerate(teams[:10], 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        name = escape_md(t.get("team_name", "?"))
        pts = _pts(t.get("points", 0))
        lines.append(f"{prefix} {name} — {pts} pts")
    return "\n".join(lines)


def format_schedule(meetings: list[dict]) -> str:
    if not meetings:
        return "No schedule data available\\."

    lines = ["📅 *2026 Season Calendar*\n"]
    for i, m in enumerate(meetings, 1):
        name = escape_md(m.get("meeting_name", "TBA"))
        country = escape_md(m.get("country_name", ""))
        try:
            start = parse_date(m["date_start"])
            local_start = to_local(start)
            date_str = escape_md(local_start.strftime("%b %d"))
        except (KeyError, ValueError):
            date_str = "TBA"
        lines.append(f"{i}\\. {name} \\({country}\\) — {date_str}")
    return "\n".join(lines)


def format_race_results(results: list[dict], race_name: str = "Latest Race") -> str:
    if not results:
        return "No results available\\."

    title = escape_md(race_name)
    lines = [f"🏁 *{title} Results*\n"]
    medals = ["🥇", "🥈", "🥉"]
    for i, r in enumerate(results[:10], 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        name = escape_md(r.get("full_name", f"#{r.get('driver_number', '?')}"))
        team = escape_md(r.get("team_name", ""))
        team_str = f" _\\({team}\\)_" if team else ""
        lines.append(f"{prefix} {name}{team_str}")
    return "\n".join(lines)


def format_news(articles: list[dict]) -> str:
    if not articles:
        return "لا توجد أخبار متاحة حالياً\\."

    lines = ["📰 *آخر أخبار الفورمولا 1*\n"]
    for a in articles[:5]:
        title = escape_md(a.get("title_ar", a["title"]))
        url = a["url"]
        source = escape_md(a.get("source", ""))
        lines.append(f"• [{title}]({url}) _\\({source}\\)_")
    return "\n".join(lines)


def format_full_article(article: dict, as_caption: bool = False) -> str:
    title = escape_md(article.get("title_ar", article.get("title", "")))
    source = escape_md(article.get("source", ""))
    url = article.get("url", "")
    ai_summary = article.get("ai_summary", "")

    if as_caption:
        # Telegram photo captions limited to 1024 chars — use AI summary if available
        if ai_summary:
            summary = escape_md(ai_summary[:700])
            return (
                f"📰 *{title}*\n"
                f"_{source}_\n\n"
                f"🤖 {summary}\n\n"
                f"[🔗 المقال الأصلي]({url})"
            )
        body = article.get("body_ar", article.get("body_en", ""))
        if len(body) > 600:
            body = body[:600] + "..."
        body = escape_md(body)
        return (
            f"📰 *{title}*\n"
            f"_{source}_\n\n"
            f"{body}\n\n"
            f"[🔗 المقال الأصلي]({url})"
        )

    # Full message mode
    body = article.get("body_ar", article.get("body_en", ""))
    if len(body) > 3000:
        body = body[:3000] + "..."
    body = escape_md(body)

    parts = [f"📰 *{title}*\n_{source}_"]
    if ai_summary:
        parts.append(f"\n🤖 *شرح مبسط:*\n{escape_md(ai_summary)}")
    parts.append(f"\n{body}\n\n[🔗 المقال الأصلي]({url})")
    return "\n".join(parts)


def format_news_digest(articles: list[dict]) -> str:
    if not articles:
        return "لا توجد أخبار جديدة\\."

    lines = ["📰 *ملخص أخبار الفورمولا 1*\n"]
    for a in articles:
        title = escape_md(a.get("title_ar", a["title"]))
        source = escape_md(a.get("source", ""))
        url = a["url"]
        # Include a short preview of the body
        body = a.get("body_ar", "")
        if body:
            preview = body[:200] + "..." if len(body) > 200 else body
            preview = escape_md(preview)
        else:
            preview = ""

        lines.append(f"▪️ *[{title}]({url})*  _\\({source}\\)_")
        if preview:
            lines.append(f"  {preview}\n")
    return "\n".join(lines)


def format_live_positions(positions: list[dict], session_name: str = "Live") -> str:
    if not positions:
        return "No live data available\\."

    title = escape_md(session_name)
    lines = [f"🔴 *{title} \\- Live Positions*\n"]
    # Deduplicate: keep latest entry per driver
    latest = {}
    for p in positions:
        dn = p.get("driver_number")
        if dn is not None:
            latest[dn] = p
    sorted_pos = sorted(latest.values(), key=lambda p: p.get("position", 999))

    medals = ["🥇", "🥈", "🥉"]
    for i, p in enumerate(sorted_pos[:10], 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        driver = escape_md(str(p.get("driver_number", "?")))
        lines.append(f"{prefix} #{driver}")
    return "\n".join(lines)


def format_race_control_event(event: dict) -> str:
    category = event.get("category", "")
    flag = event.get("flag", "")
    message = escape_md(event.get("message", ""))

    icons = {
        "RED FLAG": "🔴",
        "YELLOW": "🟡",
        "DOUBLE YELLOW": "🟡🟡",
        "GREEN": "🟢",
        "CHEQUERED": "🏁",
        "SafetyCar": "🟡🚗",
        "VirtualSafetyCar": "🟡💻",
    }
    icon = icons.get(flag, "⚠️")
    return f"{icon} *{escape_md(category)}*: {message}"


def format_scores(drivers: list[dict], constructors: list[dict]) -> str:
    lines = ["🏆 *ترتيب السائقين والنقاط*\n"]

    medals = ["🥇", "🥈", "🥉"]

    # Full driver standings (all drivers)
    lines.append("👤 *السائقون:*\n")
    for i, d in enumerate(drivers, 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        name = escape_md(d.get("full_name", d.get("driver_number", "?")))
        team = escape_md(d.get("team_name", ""))
        pts = _pts(d.get("points", 0))
        wins = d.get("wins", "")
        win_str = f" \\| 🏁 {wins}W" if wins else ""
        lines.append(f"{prefix} *{name}* — {pts} pts{win_str}")
        if team:
            lines.append(f"     _{team}_")

    # Constructor standings
    lines.append("\n\n🏎 *الفرق:*\n")
    for i, t in enumerate(constructors, 1):
        prefix = medals[i - 1] if i <= 3 else f"{i}\\."
        name = escape_md(t.get("team_name", "?"))
        pts = _pts(t.get("points", 0))
        lines.append(f"{prefix} *{name}* — {pts} pts")

    return "\n".join(lines)
