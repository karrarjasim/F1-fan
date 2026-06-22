import hashlib
import itertools
import logging
import time
from scrapling.fetchers import Fetcher
from deep_translator import GoogleTranslator

logger = logging.getLogger(__name__)

# Each source has a custom extraction function since HTML structures differ
SOURCES = {
    "planetf1": "https://www.planetf1.com/",
    "motorsport": "https://www.motorsport.com/f1/news/",
    "crash_net": "https://www.crash.net/f1/news",
    "formula1": "https://www.formula1.com/en/latest",
}

_translator = GoogleTranslator(source="en", target="ar")


def _hash_url(url: str) -> str:
    return hashlib.md5(url.encode()).hexdigest()


def _translate(text: str) -> str:
    if not text or not text.strip():
        return text
    try:
        if len(text) <= 4500:
            return _translator.translate(text)
        chunks = []
        sentences = text.split(". ")
        current = ""
        for sentence in sentences:
            if len(current) + len(sentence) + 2 > 4500:
                chunks.append(_translator.translate(current))
                current = sentence
            else:
                current = current + ". " + sentence if current else sentence
        if current:
            chunks.append(_translator.translate(current))
        return " ".join(chunks)
    except Exception as e:
        logger.error("Translation failed: %s", e)
        return text


def _resolve_link(link: str, base_url: str) -> str:
    if not link:
        return ""
    if link.startswith("http"):
        return link
    return base_url.rstrip("/") + ("" if link.startswith("/") else "/") + link


def _fetch_planetf1() -> list[dict]:
    url = SOURCES["planetf1"]
    page = Fetcher.get(url, stealthy_headers=True)
    articles = []
    seen = set()
    for item in page.css("article"):
        # Title link is an <a> inside h3/h2; the <a>'s direct text is empty,
        # so use get_all_text() to pull text from nested spans.
        heading_link = item.css("h3 a, h2 a")
        if not heading_link:
            continue
        a = heading_link[0]
        href = a.attrib.get("href", "")
        if "/news/" not in href:
            continue
        title = a.get_all_text().strip() if hasattr(a, "get_all_text") else (a.text or "").strip()
        if not title or len(title) < 10:
            continue
        full_link = _resolve_link(href, url)
        if full_link in seen:
            continue
        seen.add(full_link)
        articles.append({
            "title": title,
            "url": full_link,
            "hash": _hash_url(full_link),
            "source": "planetf1",
        })
        if len(articles) >= 8:
            break
    return articles


def _fetch_motorsport() -> list[dict]:
    url = SOURCES["motorsport"]
    page = Fetcher.get(url, stealthy_headers=True)
    articles = []
    for item in page.css(".ms-item")[:12]:
        # Find a link with /news/ in href
        link = ""
        for a in item.css("a"):
            href = a.attrib.get("href", "")
            if "/news/" in href:
                link = href
                break
        # Find title in <p> with long text
        title = ""
        for p in item.css("p"):
            txt = p.text.strip() if p.text else ""
            if len(txt) > 20:
                title = txt
                break
        if title and link:
            full_link = _resolve_link(link, "https://www.motorsport.com")
            articles.append({
                "title": title,
                "url": full_link,
                "hash": _hash_url(full_link),
                "source": "motorsport",
            })
    return articles


def _fetch_crash_net() -> list[dict]:
    url = SOURCES["crash_net"]
    page = Fetcher.get(url, stealthy_headers=True)
    articles = []
    for a in page.css("a"):
        href = a.attrib.get("href", "")
        if "/f1/news/" not in href or len(href) < 30:
            continue
        title_el = a.css(".title, h3, h4")
        title = ""
        for t in title_el:
            if t.text and len(t.text.strip()) > 10:
                title = t.text.strip()
                break
        if title:
            full_link = _resolve_link(href, "https://www.crash.net")
            if not any(art["url"] == full_link for art in articles):
                articles.append({
                    "title": title,
                    "url": full_link,
                    "hash": _hash_url(full_link),
                    "source": "crash_net",
                })
        if len(articles) >= 8:
            break
    return articles


def _fetch_formula1() -> list[dict]:
    url = SOURCES["formula1"]
    page = Fetcher.get(url, stealthy_headers=True)
    articles = []
    for a in page.css("a"):
        href = a.attrib.get("href", "")
        if "/en/latest/article/" not in href:
            continue
        text = a.text.strip() if a.text else ""
        if text and len(text) > 10:
            full_link = _resolve_link(href, "https://www.formula1.com")
            if not any(art["url"] == full_link for art in articles):
                articles.append({
                    "title": text,
                    "url": full_link,
                    "hash": _hash_url(full_link),
                    "source": "formula1",
                })
        if len(articles) >= 8:
            break
    return articles


_FETCHERS = {
    "planetf1": _fetch_planetf1,
    "motorsport": _fetch_motorsport,
    "crash_net": _fetch_crash_net,
    "formula1": _fetch_formula1,
}


def _fetch_article_page(url: str) -> tuple[str, str]:
    """Fetch article body text and image URL. Returns (body, image_url)."""
    try:
        page = Fetcher.get(url, stealthy_headers=True)

        # Extract image — og:image is most reliable
        image_url = ""
        og = page.css('meta[property="og:image"]')
        if og:
            image_url = og[0].attrib.get("content", "")
        if not image_url:
            # Fallback to first large article image
            for sel in ["article img", ".hero img", "picture img", "main img"]:
                imgs = page.css(sel)
                for img in imgs:
                    src = img.attrib.get("src", "") or img.attrib.get("data-src", "")
                    if src and "logo" not in src.lower() and "icon" not in src.lower() and "placeholder" not in src.lower():
                        image_url = src
                        break
                if image_url:
                    break

        # Resolve relative image URLs
        if image_url and not image_url.startswith("http"):
            from urllib.parse import urljoin
            image_url = urljoin(url, image_url)

        # Extract body text
        body = ""
        for sel in [
            "div.article-content p",
            "div.entry-content p",
            "div.ms-article-body p",
            "div.field-body p",
            "div.f1-article-body p",
            "article p",
            "main p",
            ".content p",
            ".post-body p",
        ]:
            paragraphs = page.css(sel)
            if paragraphs and len(paragraphs) >= 2:
                texts = []
                for p in paragraphs:
                    t = p.text
                    if t and t.strip() and len(t.strip()) > 20:
                        texts.append(t.strip())
                if texts:
                    body = "\n\n".join(texts)
                    break

        return body, image_url
    except Exception as e:
        logger.error("Failed to fetch article page from %s: %s", url, e)
        return "", ""


def fetch_news(source: str) -> list[dict]:
    fetcher = _FETCHERS.get(source)
    if not fetcher:
        logger.warning("Unknown news source: %s", source)
        return []
    try:
        return fetcher()
    except Exception as e:
        logger.error("Failed to fetch from %s: %s", source, e)
        return []


def fetch_article_content(article: dict) -> dict:
    body, image_url = _fetch_article_page(article["url"])

    title_ar = _translate(article["title"])
    body_ar = _translate(body) if body else ""

    return {
        **article,
        "title_ar": title_ar,
        "title_en": article["title"],
        "body_en": body,
        "body_ar": body_ar,
        "image_url": image_url,
    }


def fetch_all_news() -> list[dict]:
    per_source = []
    for source in _FETCHERS:
        try:
            articles = fetch_news(source)
            per_source.append(articles)
            logger.info("Fetched %d articles from %s", len(articles), source)
        except Exception as e:
            logger.error("Error fetching from %s: %s", source, e)
            per_source.append([])
        time.sleep(0.5)
    # Round-robin across sources so the top-N digest slice is diverse
    # rather than dominated by whichever source comes first.
    interleaved = [
        a for group in itertools.zip_longest(*per_source) for a in group if a is not None
    ]
    return interleaved


def fetch_all_news_with_content(max_articles: int = 5) -> list[dict]:
    headlines = fetch_all_news()
    full_articles = []
    for article in headlines[:max_articles]:
        try:
            full = fetch_article_content(article)
            full_articles.append(full)
            logger.info("Fetched & translated: %s", article["title"][:50])
        except Exception as e:
            logger.error("Error processing article %s: %s", article["url"], e)
        time.sleep(1)
    return full_articles
