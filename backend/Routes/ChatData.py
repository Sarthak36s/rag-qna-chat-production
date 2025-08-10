# endpoints.py
from fastapi import APIRouter, Depends, HTTPException, Request
from db.db import get_db
from sqlalchemy.orm import Session
from utils.utils import authenticate_and_get_user_details
from db.quotaModel import UserChatState
from models.ChatTab import ChatState

router = APIRouter()

@router.post("/tabs/save")
async def save_tabs(
    request: Request,
    state: ChatState,
    db: Session = Depends(get_db)
):
    # Authenticate user
    user_details = authenticate_and_get_user_details(request)
    user_id = user_details.get("user_id")
    # Check if state already exists
    chat_state = db.query(UserChatState).filter(UserChatState.user_id == user_id).first()
    
    if chat_state:
        # Update existing state
        chat_state.chat_state = state.dict()
    else:
        # Create new state
        chat_state = UserChatState(user_id=user_id, chat_state=state.dict())
        db.add(chat_state)
    
    db.commit()
    return {"success": True}

@router.get("/tabs/load")
async def load_tabs(
    request: Request,
    db: Session = Depends(get_db),
    
):
    # Authenticate user
    user_details = authenticate_and_get_user_details(request)
    user_id = user_details.get("user_id")
    chat_state = db.query(UserChatState).filter(UserChatState.user_id == user_id).first()
    
    if chat_state:
        return chat_state.chat_state
    else:
        return {"tabs": [], "activeTabId": None}