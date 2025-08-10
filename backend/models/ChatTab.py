# schemas.py
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

class Message(BaseModel):
    id: int
    text: str
    sender: str  # 'user' or 'ai'
    timestamp: str

class Tab(BaseModel):
    id: str
    title: str
    messages: List[Message] = []
    inputValue: str = ""
    collectionId: str
    indexedUrls: List[str] = []

class ChatState(BaseModel):
    tabs: List[Tab] = []
    activeTabId: Optional[str] = None

class UserChatStateCreate(BaseModel):
    chat_state: Dict[str, Any]