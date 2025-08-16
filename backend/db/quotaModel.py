from sqlalchemy import Column, Integer, String, DateTime, JSON
from db.db import Base

class ChallengeQuota(Base):
    __tablename__ = 'challenge_quotas'
    
    user_id = Column(String, primary_key=True, nullable=False, unique=True)
    quota_remaining = Column(Integer, nullable=False, default=10) 
    last_reset_date = Column(DateTime)
    def __repr__(self):
        return f"<ChallengeQuota(user_id='{self.user_id}', quota_remaining={self.quota_remaining}, last_reset_date={self.last_reset_date})>"
    

class UserChatState(Base):
    __tablename__ = "user_chat_states"
    user_id = Column(String, primary_key=True, index=True)
    chat_state = Column(JSON)
