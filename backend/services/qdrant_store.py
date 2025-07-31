from langchain_community.vectorstores import Qdrant
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import WebBaseLoader
from langchain_huggingface import HuggingFaceEmbeddings
from qdrant_client import QdrantClient, models
import os
from decouple import config

qdrant_api_key=config("QDRANT_API_KEY")
qdrant_url=config("QDRANT_URL")
collection_name="rag-02"
os.environ["HF_TOKEN"] = config("HF_TOKEN")

client = QdrantClient(
    url=qdrant_url,
    api_key=qdrant_api_key
)

vector_store = Qdrant(
    client=client,
    collection_name=collection_name,
    embeddings=HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
        
)

text_splitter=RecursiveCharacterTextSplitter(chunk_size=1000,chunk_overlap=20,length_function=len)

def create_collection(collection_name):
    client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE)
    )
    print(f"Collection {collection_name} created successfully")

def upload_website_to_collection(url:str):
    if not client.collection_exists(collection_name=collection_name):
        create_collection(collection_name)
    loader=WebBaseLoader(url)
    docs=loader.load_and_split(text_splitter)
    for doc in docs:
        doc.metadata={"source-url":url}

    vector_store.add_documents(docs)
    return (f"succesfully loaded {len(docs)} documents in collection {collection_name} from {url}")

def qdrant_search(question:str):
    docs = vector_store.similarity_search(query=question,k=4)
    return docs




