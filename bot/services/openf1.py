import asyncio
import logging
from datetime import datetime, timezone

import httpx
from dateutil.parser import parse as parse_date

from bot.config import OPENF1_BASE

logger = logging.getLogger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF = 2  # seconds, doubles each retry


class OpenF1Client:
    def __init__(self):
        self.client = httpx.AsyncClient(base_url=OPENF1_BASE, timeout=15)
        self._drivers_cache = {}  # driver_number -> driver info

    async def close(self):
        await self.client.aclose()

    async def _get(self, endpoint: str, params: dict | None = None) -> list[dict]:
        for attempt in range(MAX_RETRIES):
            try:
                resp = await self.client.get(endpoint, params=params or {})
                if resp.status_code == 429:
                    wait = RETRY_BACKOFF * (2 ** attempt)
                    logger.warning("Rate limited on %s, retrying in %ds", endpoint, wait)
                    await asyncio.sleep(wait)
                    continue
                if resp.status_code == 404:
                    return []
                resp.raise_for_status()
                data = resp.json()
                # API returns dict with "detail" on no results
                if isinstance(data, dict):
                    return []
                return data
            except httpx.HTTPError as e:
                logger.error("OpenF1 request failed: %s %s — %s", endpoint, params, e)
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(RETRY_BACKOFF * (2 ** attempt))
                    continue
                return []
        return []

    async def get_schedule(self, year: int = 2026) -> list[dict]:
        return await self._get("/meetings", {"year": year})

    async def get_next_race(self) -> dict | None:
        meetings = await self.get_schedule()
        now = datetime.now(timezone.utc)
        upcoming = []
        for m in meetings:
            try:
                start = parse_date(m["date_start"])
                if start > now:
                    upcoming.append(m)
            except (KeyError, ValueError):
                continue
        upcoming.sort(key=lambda m: m["date_start"])
        return upcoming[0] if upcoming else None

    async def get_sessions(self, meeting_key: int) -> list[dict]:
        return await self._get("/sessions", {"meeting_key": meeting_key})

    async def _get_latest_race_session_key(self) -> int | None:
        """Find the session_key of the most recent completed race."""
        sessions = await self._get("/sessions", {"year": 2026, "session_type": "Race"})
        if not sessions:
            # Fallback to 2025
            sessions = await self._get("/sessions", {"year": 2025, "session_type": "Race"})
        if not sessions:
            return None
        now = datetime.now(timezone.utc)
        past = []
        for s in sessions:
            try:
                start = parse_date(s["date_start"])
                if start < now:
                    past.append(s)
            except (KeyError, ValueError):
                continue
        if not past:
            return None
        past.sort(key=lambda s: s["date_start"], reverse=True)
        return past[0].get("session_key")

    async def _ensure_drivers_cache(self):
        """Load driver info (names, teams) if not cached."""
        if self._drivers_cache:
            return
        drivers = await self._get("/drivers", {"session_key": "latest"})
        for d in drivers:
            num = d.get("driver_number")
            if num is not None:
                self._drivers_cache[num] = d

    async def get_driver_standings(self) -> list[dict]:
        session_key = await self._get_latest_race_session_key()
        if not session_key:
            return []

        standings = await self._get("/championship_drivers", {"session_key": session_key})
        if not standings:
            return []

        await self._ensure_drivers_cache()

        # Enrich with driver names and team info
        enriched = []
        for s in standings:
            num = s.get("driver_number")
            driver_info = self._drivers_cache.get(num, {})
            enriched.append({
                "driver_number": num,
                "full_name": driver_info.get("full_name", f"#{num}"),
                "name_acronym": driver_info.get("name_acronym", ""),
                "team_name": driver_info.get("team_name", ""),
                "position": s.get("position_current", 0),
                "points": s.get("points_current", 0),
            })

        enriched.sort(key=lambda d: d["position"])
        return enriched

    async def get_constructor_standings(self) -> list[dict]:
        session_key = await self._get_latest_race_session_key()
        if not session_key:
            return []

        standings = await self._get("/championship_teams", {"session_key": session_key})
        if not standings:
            return []

        # Enrich: fill in team names from drivers cache if null
        await self._ensure_drivers_cache()
        enriched = []
        for s in standings:
            team_name = s.get("team_name")
            enriched.append({
                "team_name": team_name or "Unknown",
                "position": s.get("position_current", 0),
                "points": s.get("points_current", 0),
            })

        enriched.sort(key=lambda t: t["position"])
        return enriched

    async def get_race_results(self, session_key: int) -> list[dict]:
        positions = await self._get("/position", {"session_key": session_key})
        if not positions:
            return []

        await self._ensure_drivers_cache()

        # Get the final position for each driver (last entry per driver_number)
        final = {}
        for p in positions:
            driver_num = p.get("driver_number")
            if driver_num is not None:
                final[driver_num] = p

        results = sorted(final.values(), key=lambda p: p.get("position", 999))

        # Enrich with driver names
        for r in results:
            num = r.get("driver_number")
            info = self._drivers_cache.get(num, {})
            r["full_name"] = info.get("full_name", f"#{num}")
            r["team_name"] = info.get("team_name", "")

        return results

    async def get_latest_race_session(self) -> dict | None:
        meetings = await self.get_schedule()
        now = datetime.now(timezone.utc)
        past = []
        for m in meetings:
            try:
                start = parse_date(m["date_start"])
                if start < now:
                    past.append(m)
            except (KeyError, ValueError):
                continue
        if not past:
            return None
        past.sort(key=lambda m: m["date_start"], reverse=True)
        latest_meeting = past[0]
        sessions = await self.get_sessions(latest_meeting["meeting_key"])
        race_sessions = [s for s in sessions if s.get("session_type") == "Race"]
        return race_sessions[-1] if race_sessions else None

    async def get_race_control(self, session_key: int) -> list[dict]:
        return await self._get("/race_control", {"session_key": session_key})

    async def get_laps(self, session_key: int, driver_number: int | None = None) -> list[dict]:
        params = {"session_key": session_key}
        if driver_number:
            params["driver_number"] = driver_number
        return await self._get("/laps", params)

    async def get_positions(self, session_key: int) -> list[dict]:
        return await self._get("/position", {"session_key": session_key})

    async def get_pit_stops(self, session_key: int) -> list[dict]:
        return await self._get("/pit", {"session_key": session_key})

    async def get_weather(self, session_key: int) -> list[dict]:
        return await self._get("/weather", {"session_key": session_key})

    async def get_drivers(self, session_key: int | None = None) -> list[dict]:
        params = {}
        if session_key:
            params["session_key"] = session_key
        return await self._get("/drivers", params)
