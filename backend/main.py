from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from Routes import asyncChat,Chat,index,webhooks,quota
from db.db import create_tables



app=FastAPI(
        title="RAG API",

        description="A simple RAG API",
        version="0.1",
    )

create_tables()
# Define the list of allowed origins
origins = [
    "http://localhost:5173", # Your React frontend
]

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_methods=["*"],  # or specify: ["GET", "POST", "OPTIONS"]
    allow_headers=["*"],
    allow_origins=["*"]
    )

app.include_router(asyncChat.router, prefix="/api")
app.include_router(Chat.router, prefix="/api")
app.include_router(index.router, prefix="/api")
app.include_router(webhooks.router, prefix="/api")
app.include_router(quota.router, prefix="/api")



if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

    