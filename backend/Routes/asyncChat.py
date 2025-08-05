from fastapi import APIRouter
from fastapi import FastAPI, WebSocket
from pydantic import BaseModel
import json 
from services.rag import async_get_answer_and_docs





router = APIRouter(prefix="/api",
    tags=["async_chat"]
)


@router.websocket('/async_chat')
async def async_chat(websocket: WebSocket):
    await websocket.accept()
    while True:
        question = await websocket.receive_text()
        try:
            async for event in async_get_answer_and_docs(question):
                if event["event_type"] == "done":
                    await websocket.close()
                    return
                else:
                    await websocket.send_text(json.dumps(event))
        except Exception as e:
            # Send a specific error event to the client
            await websocket.send_text(json.dumps({
                "event_type": "on_error",
                "content": str(e)
                }))