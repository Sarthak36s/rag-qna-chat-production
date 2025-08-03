
from pydantic import BaseModel
from datetime import datetime

class QuotaResponse(BaseModel):

    quota_remaining: int
    last_reset_date: datetime