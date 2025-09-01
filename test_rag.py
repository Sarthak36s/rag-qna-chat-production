from services.rag import async_get_answer_and_docs
from services.qdrant_store import upload_to_collection
import asyncio
import sys
import os

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'backend'))


async def test_rag_pipeline():
    """Test the RAG pipeline with a sample URL and question"""

    # Test collection ID
    collection_id = "test_collection"

    # Test URL (a simple webpage)
    test_url = "https://en.wikipedia.org/wiki/Artificial_intelligence"

    print("1. Indexing test URL...")
    try:
        result = upload_to_collection(test_url, collection_id)
        print(f"Indexing result: {result}")
    except Exception as e:
        print(f"Indexing failed: {e}")
        return

    print("\n2. Testing RAG pipeline...")
    test_question = "What is artificial intelligence?"

    try:
        async for event in async_get_answer_and_docs(
            question=test_question,
            collection_id=collection_id,
            chat_history=[]
        ):
            event_type = event.get("event_type")

            if event_type == "on_retriever_end":
                docs = event.get("content", {}).get("documents", [])
                print(f"Retrieved {len(docs)} documents")
                if docs:
                    print(f"First doc preview: {docs[0][:200]}...")

            elif event_type == "on_chat_model_stream":
                chunk = event.get("content", "")
                print(f"AI Response: {chunk}")

            elif event_type == "on_error":
                error = event.get("content", "")
                print(f"Error: {error}")

            elif event_type == "done":
                print("Pipeline completed")
                break

    except Exception as e:
        print(f"RAG pipeline failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_rag_pipeline())
