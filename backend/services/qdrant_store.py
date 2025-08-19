from youtube_transcript_api import YouTubeTranscriptApi
from langchain_community.vectorstores import Qdrant
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient, models
import os
from decouple import config
from urllib.parse import urlparse, parse_qs
from typing import Optional
from langchain.schema import Document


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
    Uploads documents from a URL to the specified collection.
    For YouTube URLs, extracts and loads the video transcript instead of webpage content.
    """
    # Helper function to extract YouTube video ID
    def extract_youtube_video_id(url: str) -> Optional[str]:
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()
        path = parsed.path

        # Case 1: youtu.be short URLs
        if netloc == 'youtu.be':
            if path.startswith('/'):
                path = path[1:]
            if path:
                return path.split('/')[0]
            return None

        # Case 2: youtube.com standard URLs
        if netloc.endswith('youtube.com'):
            if path == '/watch':
                query = parse_qs(parsed.query)
                if 'v' in query:
                    return query['v'][0]
            elif path.startswith('/embed/'):
                parts = path.split('/')
                if len(parts) >= 3:
                    return parts[2]
            elif path.startswith('/v/'):
                parts = path.split('/')
                if len(parts) >= 3:
                    return parts[2]
            elif path.startswith('/shorts/'):
                parts = path.split('/')
                if len(parts) >= 3:
                    return parts[2]
        return None

    try:
        # Ensure collection exists
        create_response = create_collection(collection_id)
        print(create_response)

        # Check if URL is YouTube
        video_id = extract_youtube_video_id(url)
        print(video_id)
        if video_id:
            # Process YouTube transcript
            ytt_api = YouTubeTranscriptApi()
            transcript=ytt_api.fetch(video_id)
            '''transcript = YouTubeTranscriptApi.get_transcript(video_id)'''
            print(f"transcript{transcript}")

            full_text = " ".join([entry.text for entry in transcript])
            print(f"full text{full_text}")
            # Create single document and split
            doc = Document(page_content=full_text)
            docs = text_splitter.split_documents([doc])
            print(f"docs:{docs}")
        else:
            # Process regular web URL
            loader = WebBaseLoader(url)
            docs = loader.load_and_split(text_splitter)

        # Add consistent metadata to all documents
        for doc in docs:
            doc.metadata = {
                "source_url": url,
                "collection_id": collection_id,
                # Add YouTube-specific metadata if applicable
                **({"youtube_video_id": video_id} if video_id else {})
            }

        # Get vector store and add documents
        vector_store = get_vector_store(collection_id)
        vector_store.add_documents(docs)

        return {
            "status": "success",
            "message": f"Loaded {len(docs)} documents into collection {collection_id}",
            "doc_count": len(docs),
            "collection_id": collection_id,
            "is_youtube": bool(video_id)
        }
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error indexing URL: {str(e)}",
            "collection_id": collection_id,
            "is_youtube": bool(extract_youtube_video_id(url))
        }

def search_collection(query: str, collection_id: str, k=4):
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

        # Get vector store
        vector_store = get_vector_store(collection_id)

        # Perform search
        results = vector_store.similarity_search(query=query, k=k)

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
