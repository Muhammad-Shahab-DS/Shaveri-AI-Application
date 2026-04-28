from pydantic import BaseModel
from typing import Optional, List


class AnalyticsOverview(BaseModel):
    total_conversations: int = 0
    total_messages: int = 0
    avg_response_time_ms: float = 0
    credits_used: int = 0
    top_channel: Optional[str] = None
    conversations_by_channel: dict = {}


class DailyStats(BaseModel):
    date: str
    conversations: int = 0
    messages: int = 0
    credits_used: int = 0


class PeakHourData(BaseModel):
    hour: int
    day: int
    count: int
