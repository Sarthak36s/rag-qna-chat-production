from fastapi import APIRouter
from fastapi import  WebSocket
from services.rag import async_get_answer_and_docs
from datetime import datetime
from fastapi import WebSocket, WebSocketDisconnect
import json


router =APIRouter()
@router.websocket("/async_chat/{collection_id}")
async def websocket_chat(websocket: WebSocket, collection_id: str):
    await websocket.accept()
    chat_history = []
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Add user message to history
            chat_history.append({
                "role": "user",
                "content": message["text"],
                "timestamp": datetime.now().isoformat()
            })
            
            # Process through RAG pipeline
            async for event in async_get_answer_and_docs(
                question=message["text"],
                collection_id=collection_id,
                chat_history=chat_history
            ):
                await websocket.send_json(event)
                
                # Add AI response to history when done
                if event["event_type"] == "done":
                    chat_history.append({
                        "role": "assistant",
                        "content": current_response,
                        "timestamp": datetime.now().isoformat()
                    })
                    current_response = ""
                
                # Accumulate response chunks
                elif event["event_type"] == "on_chat_model_stream":
                    current_response += event["content"]
    
    except WebSocketDisconnect:
        print("Client disconnected")
    except Exception as e:
        await websocket.send_json({
            "event_type": "error",
            "content": f"Connection error: {str(e)}"
        })