from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough, RunnableParallel
from langchain_groq import ChatGroq

from decouple import config
from langchain_core.prompts.chat import ChatPromptTemplate
from langchain_groq import ChatGroq
from decouple import config
from services.qdrant_store import search_collection  # Updated import
from langchain_core.messages import HumanMessage
import json
from datetime import datetime

model = ChatGroq(
    model="llama3-8b-8192", 
    groq_api_key=config("GROQ_API_KEY"),
    temperature=0.3
)

# Updated prompt to include conversation history
initial_prompt = """
You are an AI assistant answering questions based on the provided context and conversation history. 
Follow these guidelines:
1. Answer concisely in markdown format
2. Use bullet points when listing items
3. Maintain context from previous messages
4. If you don't know the answer, say so

Conversation History:
{history}

Context:
{context}

Question: {question}

Answer:
"""

prompt_template = ChatPromptTemplate.from_template(initial_prompt)

async def stream_completion(question: str, context: str, history: str):
    """Streams completion with conversation history context"""
    try:
        # Format prompt with all components
        prompt = prompt_template.format(
            history=history,
            context=context,
            question=question
        )
        
        # Stream response from model
        async for chunk in model.astream(prompt):
            content = chunk.content
            if content:
                yield content
                
    except Exception as e:
        yield f"\n\n⚠️ Error: {str(e)}"

def format_history(chat_history: list) -> str:
    """Formats chat history into a conversation string"""
    history_str = ""
    for msg in chat_history:
        role = "User" if msg['role'] == 'user' else "Assistant"
        history_str += f"{role}: {msg['content']}\n"
    return history_str.strip()

async def async_get_answer_and_docs(
    question: str, 
    collection_id: str,
    chat_history: list = None
):
    """
    Main RAG pipeline with history awareness and tab-specific context
    
    Args:
        question: Current user question
        collection_id: Tab-specific collection ID (user_id + tab_id)
        chat_history: List of previous messages in the conversation
    """
    # Format conversation history
    history_str = format_history(chat_history or [])
    
    # 1. Perform history-aware document retrieval
    search_results = search_collection(
        query=question,
        collection_id=collection_id,
        history_context=history_str  # Pass history for better retrieval
    )
    
    # Handle search errors
    if "error" in search_results:
        yield {
            "event_type": "on_error",
            "content": f"Search failed: {search_results.get('message')}"
        }
        yield {"event_type": "done"}
        return
    
    # Extract relevant documents
    docs = search_results.get("results", [])
    
    # Prepare context from documents
    context = "\n\n".join([doc.get("content", "") for doc in docs])
    
    # Yield document event
    yield {
        "event_type": "on_retriever_end",
        "content": {
            "documents": [doc.get("content", "") for doc in docs],
            "metadata": [doc.get("metadata", {}) for doc in docs]
        }
    }
    
    try:
        # Stream completion with context and history
        async for chunk in stream_completion(question, context, history_str):
            yield {
                "event_type": "on_chat_model_stream",
                "content": chunk
            }
            
    except Exception as e:
        yield {
            "event_type": "on_error",
            "content": f"Streaming error: {str(e)}"
        }
    
    finally:
        yield {"event_type": "done"}