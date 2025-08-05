from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request
from db.db import get_db
from utils.utils import authenticate_and_get_user_details
from sqlalchemy.orm import Session
from db.quota import get_useage_quota
#reset_quota_if_needed
from models.QuotaResponse import QuotaResponse
from db.quota import create_useage_quota

router = APIRouter(prefix="/api",
    tags=["quota"]
)



@router.post("/quota")
async def get_quota(
    request: Request,
    db: Session = Depends(get_db)
    
):
    """Get user quota information"""

    try:

                # Authenticate user
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")
        
        if not user_id:
           
            raise HTTPException(status_code=401, detail="Authentication failed")
        
        print(f"Getting quota for user: {user_details}")  # Debug log

        
        
        
        # Try to get existing quota
        quota = get_useage_quota(db,user_id)
        print(f"Existing quota: {quota}")
        
        if not quota:
            print(f"No quota found for user {user_id}, creating new one")
            # Create new quota if missing
            quota = create_useage_quota(db, user_id)
            print(f"Created new quota: {quota}")
        
        return {
            "user_id": user_id,
            "quota_remaining": quota.quota_remaining
        }
    
    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        print(f"Quota endpoint error: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=f"Server error: {str(e)}")

# Add test endpoint for debugging
@router.get("/quota/test")
async def test_quota_endpoint():
    """Test endpoint to verify quota route is working"""
    return {"status": "quota endpoint is working", "timestamp": datetime.now().isoformat()}

