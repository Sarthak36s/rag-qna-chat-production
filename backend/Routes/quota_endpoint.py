from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from db.db import get_db
from utils.utils import authenticate_and_get_user_details
from db.quota import get_useage_quota, create_useage_quota, decrement_useage_quota
import logging

# Set up logging
# logger = logging.getLogger("quota")
# logger.setLevel(logging.INFO)

router = APIRouter()


@router.get("/quota2")
async def get_user_quota(
    request: Request,
    db: Session = Depends(get_db)
):
    """Get user's current quota information"""
    try:
        # Authenticate user
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")

        if not user_id:
            # logger.error("Authentication failed: No user ID found")
            raise HTTPException(
                status_code=401, detail="Authentication failed")

        # logger.info(f"Fetching quota for user: {user_id}")

        # Get or create quota
        quota = get_useage_quota(db, user_id)
        if not quota:
            # logger.info(f"No quota found for user {user_id}, creating new")
            quota = create_useage_quota(db, user_id)

        # logger.info(f"Quota found: {quota.quota_remaining} remaining")

        return {
            "user_id": user_id,
            "quota_limit": quota.quota_remaining
        }

    except Exception as e:
        # logger.exception(f"Quota endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")
'''
@router.get("/quota/debug")
async def debug_quota_endpoint():
    """Debug endpoint to verify routing"""
    return {
        "status": "success",
        "endpoint": "/api/quota",
        "timestamp": datetime.now().isoformat(),
        "message": "Quota endpoint is working"
    }
'''


@router.post("/quota/consume")
async def consume_quota(
    request: Request,
    db: Session = Depends(get_db)
):
    """Consume 1 unit of user's quota. Returns 429 if exhausted."""
    try:
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")

        if not user_id:
            raise HTTPException(
                status_code=401, detail="Authentication failed")

        try:
            updated = decrement_useage_quota(db, user_id)
        except ValueError as ve:
            # Daily quota exceeded
            raise HTTPException(status_code=429, detail=str(ve))

        return {
            "user_id": user_id,
            "quota_remaining": updated.quota_remaining
        }
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=500, detail="Internal server error")
