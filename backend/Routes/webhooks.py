from fastapi import APIRouter, Request, HTTPException, Depends
from db.quota import create_useage_quota
from db.db import get_db
from svix.webhooks import Webhook
import os
import json
import traceback

router = APIRouter(prefix="/api",
      # Add proper prefix
    tags=["clerk"]
)

@router.post("/clerk")
async def handle_user_created(request: Request, db = Depends(get_db)):
    """Handle Clerk user creation webhook"""
    
    # Check if webhook secret is set with specific error
    webhook_secret = os.getenv("CLERK_WEBHOOK_SECRET")
    if not webhook_secret:
        print("ERROR: CLERK_WEBHOOK_SECRET environment variable is not set!")
        raise HTTPException(
            status_code=500, 
            detail="CLERK_WEBHOOK_SECRET environment variable is not configured. Please set it in your .env file or environment."
        )
    
    print(f"Webhook secret found: {webhook_secret[:10]}...") # Log first 10 chars for debugging
    
    try:
        # Get request body and headers
        body = await request.body()
        payload = body.decode("utf-8")
        headers = dict(request.headers)
        
        print(f"Received webhook payload: {payload[:100]}...") # Log first 100 chars
        print(f"Headers: {headers}")
        
        # Verify webhook signature
        try:
            wh = Webhook(webhook_secret)
            wh.verify(payload, headers)
            print("Webhook signature verified successfully")
        except Exception as verify_error:
            print(f"Webhook verification failed: {str(verify_error)}")
            raise HTTPException(
                status_code=401, 
                detail=f"Webhook verification failed: {str(verify_error)}"
            )

        # Parse JSON payload
        try:
            data = json.loads(payload)
        except json.JSONDecodeError as json_error:
            print(f"JSON parsing failed: {str(json_error)}")
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid JSON payload: {str(json_error)}"
            )

        # Check event type
        event_type = data.get("type")
        print(f"Event type: {event_type}")
        
        if event_type != "user.created":
            print(f"Ignoring event type: {event_type}")
            return {"status": "ignored", "event_type": event_type}

        # Extract user data
        user_data = data.get("data", {})
        user_id = user_data.get("id")
        user_email = user_data.get("email_addresses", [{}])[0].get("email_address", "unknown")

        if not user_id:
            print("ERROR: User ID not found in payload")
            print(f"Available data keys: {list(user_data.keys())}")
            return {"status": "error", "detail": "User ID not found in payload"}

        print(f"Creating quota for user: {user_id} ({user_email})")

        # Create usage quota for new user
        try:
            quota_result = create_useage_quota(db, user_id)
            print(f"Quota created successfully: {quota_result}")
            
            return {
                "status": "success", 
                "user_id": user_id,
                "quota_created": True
            }
            
        except Exception as db_error:
            print(f"Database error while creating quota: {str(db_error)}")
            print(f"Traceback: {traceback.format_exc()}")
            raise HTTPException(
                status_code=500, 
                detail=f"Failed to create user quota: {str(db_error)}"
            )

    except HTTPException:
        raise  # Re-raise HTTP exceptions
    except Exception as e:
        print(f"Unexpected error in webhook handler: {str(e)}")
        print(f"Traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500, 
            detail=f"Internal webhook processing error: {str(e)}"
        )

# Add a test endpoint to verify webhook is working
@router.get("/clerk/test")
async def test_webhook_setup():
    """Test endpoint to verify webhook configuration"""
    webhook_secret = os.getenv("CLERK_WEBHOOK_SECRET")
    
    return {
        "webhook_secret_configured": bool(webhook_secret),
        "webhook_secret_length": len(webhook_secret) if webhook_secret else 0,
        "environment_vars": {
            "CLERK_WEBHOOK_SECRET": "✓ Set" if webhook_secret else "✗ Missing"
        }
    }