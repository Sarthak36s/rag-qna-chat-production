from sqlalchemy import Column, String, DateTime
from sqlalchemy.orm import declarative_base, sessionmaker
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional
from db.db import Base
class ChatJob(Base):
    __tablename__="Chat-jobs"
    job_id= Column(String, primary_key=True, index=True)
    status= Column(String, default="pending")
    question= Column(String)
    ai_message=Column(String, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)
    error = Column(String, nullable=True)

class ChatJobPy(BaseModel):
    
    job_id :str
    status: str
    question : str
    ai_message :  Optional[str] = None
    created_at : datetime
    completed_at : Optional[datetime] = None
    error : Optional[str] = None
    class Config:
        from_attributes = True