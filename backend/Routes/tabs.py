# FastAPI endpoints for tab management
from fastapi import APIRouter, Depends, HTTPException, Request, Body
import uuid
from services.qdrant_store import upload_to_collection
from utils.utils import authenticate_and_get_user_details
from services.qdrant_store import search_collection, delete_collection

router = APIRouter()


@router.post("/tabs/create")
async def create_tab(request: Request):
    try:
        # Authenticate user
        user_details = authenticate_and_get_user_details(request)
        user_id = user_details.get("user_id")

        if not user_id:
            # logger.error("Authentication failed: No user ID found")
            raise HTTPException(
                status_code=401, detail="Authentication failed")
        tab_id = f"tab_{uuid.uuid4().hex}"
        return {"tab_id": tab_id, "user_id": user_id}
    

    except Exception as e:
        # logger.exception(f"Quota endpoint error: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/tabs/{tab_id}/index")
async def index_url(
    request: Request,
    tab_id: str,
    url: str = Body(..., embed=True)
):
    user_details = authenticate_and_get_user_details(request)
    user_id = user_details.get("user_id")
    # Indexing logic here
    collection_id = f"{user_id}_{tab_id}"

    # Index URL in this collection
    result = upload_to_collection(url, collection_id)
    print(result)
    return result


@router.post("/tabs/{tab_id}/search")
async def search_tab(request: Request,
                     query: str,
                     tab_id: str
                     ):
    user_details = authenticate_and_get_user_details(request)
    user_id = user_details.get("user_id")
    collection_id = f"{user_id}_{tab_id}"
    return search_collection(query, collection_id)


@router.delete("/tabs/{tab_id}")
async def delete_tab_collection(request: Request,
                                tab_id: str

                                ):
    user_details = authenticate_and_get_user_details(request)
    user_id = user_details.get("user_id")
    collection_id = f"{user_id}_{tab_id}"
    result = delete_collection(collection_id)
    return {"status": "success", "message": result}
