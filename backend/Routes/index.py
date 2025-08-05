from fastapi import APIRouter
from fastapi.responses import JSONResponse
from services.qdrant_store import upload_website_to_collection
from models.response import InputUrl




router = APIRouter(prefix="/api",
    tags=["index"]
)

#now the most important endpoint the one from where we will insert web site data in our vector db
@router.post("/index",description="Index website through this end point")

def indexing(url:InputUrl):
    try:
        response= upload_website_to_collection(url.url)
        return JSONResponse({"content":response},status_code=200)


    except Exception as e:
        return JSONResponse({"error":f"failed:  {str(e)}"},status_code=400)
    
