from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from db.db import get_db
from utils.utils import authenticate_and_get_user_details
from sqlalchemy.orm import Session
from db.quota import get_useage_quota,reset_quota_if_needed
from models.QuotaResponse import QuotaResponse

router = APIRouter(
    tags=["quota"]
)

async def get_current_user(request: Request):
    return authenticate_and_get_user_details(request)

@router.get("/quota", response_model=QuotaResponse)
async def get_quota(db: Session = Depends(get_db),user_details: dict = Depends(get_current_user)):
    user_id = user_details.get("user_id")
    quota = get_useage_quota(db, user_id)
    if not quota:
        return {
            "user_id": user_id,
            "quota_remaining": 0,
            "last_reset_date": datetime.now()
        }

    quota = reset_quota_if_needed(db, quota)
    return {
    "quota_remaining": quota.quota_remaining,
    "last_reset_date": quota.last_reset_date
}
