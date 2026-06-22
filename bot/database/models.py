from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class Meeting:
    meeting_key: int
    meeting_name: str
    date_start: str
    date_end: Optional[str]
    country_name: str
    circuit_short_name: str


@dataclass
class Session:
    session_key: int
    meeting_key: int
    session_name: str
    session_type: str
    date_start: str
    date_end: Optional[str]


@dataclass
class NewsArticle:
    title: str
    url: str
    url_hash: str
    source: str
