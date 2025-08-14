from fastapi import APIRouter
from fastapi import WebSocket
from services.rag import async_get_answer_and_docs
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
import json
from db.db import SessionLocal
from db.quota import get_useage_quota


router = APIRouter()


@router.websocket("/async_chat/{collection_id}")
async def websocket_chat(websocket: WebSocket, collection_id: str):
    await websocket.accept()

    try:
        # Derive user_id from collection_id: format is "{user_id}_{tab_id}" and tab_id starts with "tab_"
        user_id = None
        split_token = "_tab_"
        idx = collection_id.rfind(split_token)
        if idx != -1:
            user_id = collection_id[:idx]

        while True:
            # Receive a message from the client
            data = await websocket.receive_text()
            message = json.loads(data)

            # Enforce quota per message if user_id could be parsed (read-only check).
            # The actual decrement happens via REST /quota/consume prior to opening the socket.
            if user_id:
                db = SessionLocal()
                try:
                    quota = get_useage_quota(db, user_id)
                    if not quota or quota.quota_remaining <= 0:
                        await websocket.send_json({"chunk": "\n\n[Error] Daily quota exceeded"})
                        await websocket.send_json({"done": True})
                        await websocket.close()
                        break
                finally:
                    db.close()

            # Build chat history from client-provided messages
            chat_history = []
            for item in message.get("history", []):
                chat_history.append(
                    {
                        "role": item.get("role", "user"),
                        "content": item.get("content", ""),
                        "timestamp": item.get("timestamp", datetime.now().isoformat()),
                    }
                )

            # Add the current user message to the history
            user_message_text = message.get("message", "")
            chat_history.append(
                {
                    "role": "user",
                    "content": user_message_text,
                    "timestamp": datetime.now().isoformat(),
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
