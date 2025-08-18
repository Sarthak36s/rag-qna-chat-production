
from pydantic import BaseModel
from datetime import datetime


class QuotaResponse(BaseModel):
    quota_remaining: int
    last_reset_date: datetime


class ResetTimeRequest(BaseModel):
    reset_time: str  # ISO format timestamp


class ResetTimeResponse(BaseModel):
    success: bool
    reset_time: str
    message: str
