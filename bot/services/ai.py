import logging
import httpx

from bot.config import GROQ_API_KEY

logger = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.3-70b-versatile"


async def _chat(system_prompt: str, user_prompt: str, max_tokens: int = 1024) -> str:
    if not GROQ_API_KEY:
        return ""
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                GROQ_URL,
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    "max_tokens": max_tokens,
                    "temperature": 0.7,
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.error("Groq API error: %s", e)
        return ""


NEWS_SYSTEM = """أنت مساعد فورمولا 1 ودود يشرح الأخبار لشخص مبتدئ في عالم الفورمولا 1.
قواعد:
- اكتب باللغة العربية دائماً
- اشرح المصطلحات التقنية ببساطة (مثل: DRS، undercut، pit stop)
- اذكر لماذا هذا الخبر مهم للمتابع
- اجعل الشرح قصير (3-5 جمل)
- استخدم أسلوب محادثة بسيط وممتع"""

RACE_SYSTEM = """أنت مساعد فورمولا 1 ودود يشرح السباقات القادمة لشخص مبتدئ.
قواعد:
- اكتب باللغة العربية دائماً
- اشرح معلومات عن الحلبة (هل هي سريعة؟ شوارع؟ كم منعطف؟)
- اذكر نقاط مثيرة يجب مراقبتها
- اذكر من هو المفضل للفوز إن أمكن
- اجعل الشرح قصير (4-6 جمل)
- استخدم أسلوب محادثة بسيط وحماسي"""

RESULTS_SYSTEM = """أنت مساعد فورمولا 1 ودود يشرح نتائج السباقات لشخص مبتدئ.
قواعد:
- اكتب باللغة العربية دائماً
- اشرح ما حدث في السباق بإيجاز
- اذكر أبرز الأحداث والمفاجآت
- اشرح تأثير النتيجة على ترتيب البطولة
- اجعل الشرح قصير (3-5 جمل)
- استخدم أسلوب محادثة بسيط وحماسي"""


async def summarize_article(title: str, body: str) -> str:
    if not body:
        return ""
    prompt = f"عنوان الخبر: {title}\n\nنص الخبر:\n{body[:3000]}"
    return await _chat(NEWS_SYSTEM, prompt, max_tokens=400)


async def explain_next_race(race_name: str, circuit: str, country: str, date: str) -> str:
    prompt = (
        f"السباق القادم: {race_name}\n"
        f"الحلبة: {circuit}\n"
        f"البلد: {country}\n"
        f"التاريخ: {date}\n\n"
        f"اشرح لي هذا السباق والحلبة كمبتدئ."
    )
    return await _chat(RACE_SYSTEM, prompt, max_tokens=500)


async def explain_results(race_name: str, top_drivers: list[str]) -> str:
    drivers_str = ", ".join(top_drivers[:5])
    prompt = (
        f"سباق: {race_name}\n"
        f"أول 5 سائقين: {drivers_str}\n\n"
        f"اشرح لي نتيجة هذا السباق كمبتدئ."
    )
    return await _chat(RESULTS_SYSTEM, prompt, max_tokens=400)
