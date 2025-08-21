from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from db.db import get_db
from utils.utils import authenticate_and_get_user_details
from db.quota import get_useage_quota, create_useage_quota, save_quota_reset_time, get_quota_reset_time, reset_quota_if_needed
from models.QuotaResponse import ResetTimeRequest, ResetTimeResponse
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
        quota = reset_quota_if_needed(db, quota)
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


@router.post("/saveresettime")
async def save_reset_time(
    request: Request,
    reset_time_request: ResetTimeRequest,
    db: Session = Depends(get_db)
):
    """Save quota reset time for a user"""
    try:
        # Authenticate user
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")

        if not user_id:
            raise HTTPException(
                status_code=401, detail="Authentication failed")

        # Validate the reset time format
        try:
            # Parse the ISO timestamp to ensure it's valid
            datetime.fromisoformat(
                reset_time_request.reset_time.replace('Z', '+00:00'))
        except ValueError:
            raise HTTPException(
                status_code=400, detail="Invalid timestamp format. Use ISO format.")

        # Save the reset time
        quota = save_quota_reset_time(
            db, user_id, reset_time_request.reset_time)

        return ResetTimeResponse(
            success=True,
            reset_time=reset_time_request.reset_time,
            message="Reset time saved successfully"
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Internal server error: {str(e)}")


@router.get("/getresettime")
async def get_reset_time(
    request: Request,
    db: Session = Depends(get_db)
):
    """Get quota reset time for a user"""
    try:
        # Authenticate user
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")

        if not user_id:
            raise HTTPException(
                status_code=401, detail="Authentication failed")

        # Get the reset time
        reset_time = get_quota_reset_time(db, user_id)

        return {
            "user_id": user_id,
            "reset_time": reset_time,
            "has_reset_time": reset_time is not None
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Internal server error: {str(e)}")


'''
@router.get("/quota/debug")
async def debug_quota_endpoint():
    """Debug endpoint to verify routing"""
    return {
        "status": "success",
        "endpoint": "/api/quota",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "message": "Quota endpoint is working"
    }
'''
