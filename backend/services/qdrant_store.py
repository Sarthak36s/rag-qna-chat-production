from langchain_community.vectorstores import Qdrant
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient, models
import os
from decouple import config

# Initialize Qdrant client
qdrant_api_key = config("QDRANT_API_KEY")
qdrant_url = config("QDRANT_URL")
os.environ["HF_TOKEN"] = config("HF_TOKEN")

# Create a reusable Qdrant client instance
qdrant_client = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

# Initialize embeddings model (reusable across collections)
embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

# Initialize text splitter (reusable)
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=20,
    length_function=len
)


def create_collection(collection_id: str):
    """
    Creates a new Qdrant collection with the specified ID
    """
    try:
        # Check if collection already exists

        if qdrant_client.collection_exists(collection_name=collection_id):
            return f"Collection {collection_id} already exists"

        # Create new collection
        qdrant_client.create_collection(
            collection_name=collection_id,
            vectors_config=models.VectorParams(
                size=384,
                distance=models.Distance.COSINE
            )
        )
        return f"Collection {collection_id} created successfully"
    except Exception as e:
        return f"Error creating collection: {str(e)}"


def get_vector_store(collection_id: str):
    """
    Returns a vector store instance for the specified collection
    """
    return Qdrant(
        client=qdrant_client,
        collection_name=collection_id,
        embeddings=embeddings
    )


def upload_to_collection(url: str, collection_id: str):
    """
    Uploads documents from a URL to the specified collection
    """
    try:
        # Ensure collection exists
        create_response = create_collection(collection_id)
        print(create_response)

        # Load and process documents
        loader = WebBaseLoader(url)
        docs = loader.load_and_split(text_splitter)

        # Add metadata to documents
        for doc in docs:
            doc.metadata = {
                "source_url": url,
                "collection_id": collection_id
            }

        # Get vector store and add documents
        vector_store = get_vector_store(collection_id)
        vector_store.add_documents(docs)

        return {
            "status": "success",
            "message": f"Loaded {len(docs)} documents into collection {collection_id}",
            "doc_count": len(docs),
            "collection_id": collection_id
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error indexing URL: {str(e)}",
            "collection_id": collection_id
        }


def search_collection(query: str, collection_id: str, history_context: str = "", k=4):
    """
    History-aware document retrieval
    """
    try:
        # If the collection doesn't exist yet, return no results gracefully
        if not qdrant_client.collection_exists(collection_name=collection_id):
            return {
                "collection_id": collection_id,
                "results": []
            }

        # Combine history context with current query
        expanded_query = f"{history_context}\n\nCurrent question: {query}"[
            :1000]  # Truncate

        # Get vector store
        vector_store = get_vector_store(collection_id)

        # Perform search
        results = vector_store.similarity_search(query=expanded_query, k=k)

        # Format results
        return {
            "collection_id": collection_id,
            "results": [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": doc.metadata.get("score", 0)
                } for doc in results
            ]
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Search failed: {str(e)}",
            "collection_id": collection_id
        }


def delete_collection(collection_id: str):
    """
    Deletes a collection and all its documents
    """
    try:
        qdrant_client.delete_collection(collection_name=collection_id)
        return f"Collection {collection_id} deleted successfully"
    except Exception as e:
        return f"Error deleting collection: {str(e)}"


def collection_info(collection_id: str):
    """
    Gets information about a collection
    """
    try:
        info = qdrant_client.get_collection(collection_name=collection_id)
        return {
            "status": "success",
            "collection_id": collection_id,
            "vectors_count": info.vectors_count,
            "indexed_vectors_count": info.indexed_vectors_count,
            "config": {
                "params": info.config.params.dict(),
                "optimizer_config": info.config.optimizer_config.dict(),
                "hnsw_config": info.config.hnsw_config.dict()
            }
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
            "collection_id": collection_id
        }
