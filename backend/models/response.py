from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel

class InputUrl(BaseModel):
    url:str

class OutputResponse(BaseModel):
    ai_message:str
    job_id: str
    status: str
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

class Question(BaseModel):
    message:str

