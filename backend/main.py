from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from Routes import asyncChat,webhooks,tabs,quota_endpoint,ChatData
from db.db import create_tables

app=FastAPI(
        title="RAG API",
        description="A simple RAG API",
        version="0.1",
    )

create_tables()
origins = [
    "https://rag-qna-chat-production-1bkf.vercel.app", # Your React frontend
]
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_methods=["*"],  # or specify: ["GET", "POST", "OPTIONS"]
    allow_headers=["*", "ngrok-skip-browser-warning"],
    allow_origins=["*"]
    )


app.include_router(asyncChat.router, prefix="/api")
app.include_router(quota_endpoint.router, prefix="/api")
app.include_router(tabs.router, prefix="/api")
app.include_router(ChatData.router, prefix="/api")
app.include_router(webhooks.router, prefix="/api")






'''
@app.get("/debug/routes")
async def debug_routes():
    routes = []
    for route in app.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            routes.append({
                "path": route.path,
                "methods": list(route.methods),
                "name": getattr(route, 'name', 'unknown')
            })
    return {"routes": routes}
import os
from db.quotaModel import ChallengeQuota
@app.on_event("startup")
async def startup_event():
    print("=== Application Startup Debug ===")
    print(f"Database tables created: {ChallengeQuota.__tablename__}")  
    # Test database connection
    try:
        from db.db import SessionLocal
        db = SessionLocal()
        # Test query
        count = db.query(ChallengeQuota).count()
        print(f"Total quota records: {count}")
        db.close()
        print("Database connection test: SUCCESS")
    except Exception as e:
        print(f"Database connection test: FAILED - {str(e)}")
    print("================================")

'''

    