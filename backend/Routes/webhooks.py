from fastapi import APIRouter, Request, HTTPException, Depends
from db.quota import create_useage_quota
from db.db import get_db
from svix.webhooks import Webhook
import os
import json


router = APIRouter(
   tags=["clerk"]
)

@router.post("/clerk")
async def handle_user_created(request: Request, db = Depends(get_db)):
    webhook_secret = os.getenv("CLERK_WEBHOOK_SECRET")
    print("web hook is set")
    if not webhook_secret:
        raise HTTPException(status_code=500, detail="CLERK_WEBHOOK_SECRET not set")

    body = await request.body()
    payload = body.decode("utf-8")
    headers = dict(request.headers)

    try:
        
        wh = Webhook(webhook_secret)
        wh.verify(payload, headers)

        data = json.loads(payload)

        if data.get("type") != "user.created":
            return {"status": "ignored"}

        user_data = data.get("data", {})
        user_id = user_data.get("id")


        if not user_id:
            # Log an error or return, as there's nothing to do without a user ID
            return {"status": "error", "detail": "User ID not found in payload"}

        x= create_useage_quota(db, user_id)
        print(x)

        return {"status": "success"}
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))