from sqlalchemy import Column, Integer, String, DateTime
from db.db import Base
from datetime import datetime


class ChallengeQuota(Base):
    __tablename__ = 'challenge_quotas'

    
    user_id = Column(String, nullable=False, unique=True,primary_key=True)
    quota_remaining = Column(Integer, nullable=False, default=50)
    last_reset_date = Column(DateTime, default=datetime.now)

