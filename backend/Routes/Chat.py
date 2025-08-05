from fastapi import FastAPI,APIRouter,HTTPException
from fastapi.responses import JSONResponse
from services.rag import get_answer_and_docs
from services.qdrant_store import upload_website_to_collection
from models.job import InputJobResponse
from models.response import InputUrl,OutputResponse,Question
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from db.db import get_db,create_tables
from db.ChatJob import ChatJob,ChatJobPy
from db.quota import get_useage_quota

router = APIRouter(prefix="/api",
    tags=["chat"]
)

#this will be responsible for handling chat queries from vectore store
@router.post("/chat",response_model=OutputResponse)
def chat(question:Question,
        background_tasks: BackgroundTasks,
        db : Session = Depends(get_db)):
    #crate a job record
    job_id= str(uuid.uuid4())

    job = ChatJob(
        job_id= job_id,
        status= "pending",
        question= question.message,
        created_at=datetime.now(timezone.utc)
        
    )

    db.add(job)
    db.commit()

    background_tasks.add_task(
        process_question_job,
        job_id=job.job_id,
        db=db,
        question=job.question
    )

    return OutputResponse(
            ai_message="processing your request.......",
            job_id= job_id,
            status= job.status,
            created_at= job.created_at,
            completed_at= None,
            error=  None

    )


def process_question_job(job_id:str ,question:str,db:Session=Depends(get_db)):
    try:
        #fetch job from Chat-Job table and mark that as processing
        job=db.query(ChatJob).filter(ChatJob.job_id==job_id).first()
        job.status="processing"
        db.commit()

        #do processing
        response= get_answer_and_docs(question)


        #update job with results
        job.status="completed"
        job.ai_message=response["answer"]
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

    except Exception as e:
        job.status="failed"
        job.error=str(e)
        job.completed_at = datetime.now(timezone.utc)
        db.commit()

#this end point is responsible for showing the generated answer and docs 
@router.get("/{job_id}/complete", response_model=OutputResponse)
def get_complete_answer( job_id:str, db:Session = Depends(get_db)):
    job=db.query(ChatJob).filter(ChatJob.job_id == job_id).first()

    if not job:
         raise HTTPException(status_code=404, detail="Job not found")
    
    return OutputResponse(
            ai_message=job.ai_message,
            job_id= job_id,
            status= job.status,
            created_at= job.created_at,
            completed_at= job.completed_at,
            error=  None

    )

#now an end point to get job status
@router.get("/{job_id}", response_model=ChatJobPy)
def get_job_status(job_id:str,db:Session=Depends(get_db)):
    job=db.query(ChatJob).filter(ChatJob.job_id == job_id).first()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job



