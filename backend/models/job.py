from typing import List, Optional, Dict
from datetime import datetime
from pydantic import BaseModel

class InputJobResponse(BaseModel):
    job_id: str
    status: str
    progress: Optional[float] = None 
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None

