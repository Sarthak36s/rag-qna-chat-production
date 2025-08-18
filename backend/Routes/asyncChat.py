from services.rag import async_get_answer_and_docs
from datetime import datetime, timezone
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, APIRouter
import json
from db.quota import get_useage_quota, reset_quota_if_needed
from db.db import get_db
from fastapi import Depends
from sqlalchemy.orm import Session


router = APIRouter()


@router.websocket("/async_chat/{collection_id}")
async def websocket_chat(websocket: WebSocket, collection_id: str, db: Session = Depends(get_db)):
    await websocket.accept()

    try:
        user_id = collection_id.split("_tab")[0]
        print(user_id)
        quota = get_useage_quota(db, user_id)
        quota = reset_quota_if_needed(db, quota)
        if quota.quota_remaining <= 0:
            raise HTTPException(status_code=429, detail="daily quota excedded")
        while True:
            # Receive a message from the client
            data = await websocket.receive_text()
            message = json.loads(data)

            # Build chat history from client-provided messages
            chat_history = []
            for item in message.get("history", []):
                chat_history.append(
                    {
                        "role": item.get("role", "user"),
                        "content": item.get("content", ""),
                        "timestamp": item.get("timestamp", datetime.now(timezone.utc).isoformat()),
                    }
                )

            # Add the current user message to the history
            user_message_text = message.get("message", "")
            chat_history.append(
                {
                    "role": "user",
                    "content": user_message_text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
            )

            # Stream RAG pipeline events and translate to frontend protocol
            current_response = ""
            async for event in async_get_answer_and_docs(
                question=user_message_text,
                collection_id=collection_id,
                chat_history=chat_history,
            ):
                event_type = event.get("event_type")

                if event_type == "on_chat_model_stream":

                    chunk = event.get("content", "")
                    current_response += chunk
                    # Frontend expects incrementally: { chunk: "..." }
                    await websocket.send_json({"chunk": chunk})
                elif event_type == "done":
                    quota.quota_remaining -= 1
                    db.commit()
                    # Finalize streaming for this prompt: { done: true }
                    await websocket.send_json({"done": True})
                elif event_type == "on_error":
                    # Send error as a chunk then end the stream so UI can stop loading
                    await websocket.send_json({"chunk": f"\n\n[Error] {event.get('content', '')}"})
                    await websocket.send_json({"done": True})
                else:
                    # Ignore other events (e.g., retriever docs) or forward if needed
                    # No-op to keep frontend protocol simple
                    pass

    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        # Ensure UI does not hang by signaling completion
        try:
            await websocket.send_json({"chunk": f"\n\n[Connection error] {str(e)}"})
            await websocket.send_json({"done": True})
        except Exception:
            pass
