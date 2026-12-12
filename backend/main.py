from datetime import datetime
from typing import Optional
from pydantic import BaseModel
from fastapi import FastAPI, Depends, HTTPException, Query
from sqlalchemy import create_engine, and_, or_
from sqlalchemy.orm import sessionmaker, Session
from backend.models import Base, TestFailure
from agent_worker.worker import process_failure_task



DATABASE_URL = "postgresql://admin:password@localhost:5432/triage_agent_db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Test Validation Triage Dashboard")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        

class FailureCreate(BaseModel):
    job_id : str
    test_id : str
    test_name : str
    test_config : str
    status: str = "NEW"
    log_file: str


class FailureUpdate(BaseModel):
    status : str
    ticket_id : Optional[str] = None


@app.post("/api/failures")
def ingest_failure(payload: FailureCreate, db: Session=Depends(get_db)):
    entry = TestFailure(**payload.model_dump())
    db.add(entry)
    db.commit()
    db.refresh(entry)
    
    
    # Non-blocking enqueu so API returns immediately
    process_failure_task.delay(entry.id)
    return {"id": entry.id, "status": entry.status}

@app.get("/api/failures")
def list_failures_cursor(
    start_time : datetime,
    end_time: datetime,
    cursor_time: Optional[datetime] = None,
    cursor_id: Optional[int] = None,
    limit: int = Query(20, le=100),
    db : Session = Depends(get_db)
):
    query = db.query(TestFailure).filter(
        TestFailure.created_at >= start_time,
        TestFailure.created_at <= end_time
    )
    
    # Kyeset cursor pagination (tie-broken by id)
    if cursor_time is not None and cursor_id is not None:
        query = query.filter(
            or_(
                TestFailure.created_at > cursor_time,
                and_(TestFailure.created_at == cursor_time, TestFailure.id > cursor_id)
            )
        )
    
    items = query.order_by(TestFailure.created_at.asc(), TestFailure.id.asc()).limit(limit).all()
    
    next_cursor = None
    
    if items:
        last = items[-1]
        next_cursor = {"cursor_time": last.created_at.isoformat(), "cursor_id": last.id}
    
    return {"items": items, "next_cursor": next_cursor}

@app.patch("/api/failures/{failure_id}")
def update_failure(failure_id: int, payload: FailureUpdate, db: Session=Depends(get_db)):
    entry = db.query(TestFailure).filter(TestFailure.id == failure_id).first()
    
    if not entry:
        raise HTTPException(status_code=404, detail="Failure not found")
    
    entry.status = payload.status
    if payload.ticket_id:
        entry.ticket_id = payload.ticket_id
    db.commit()
    db.refresh(entry)
    return {"id": entry.id, "status": entry.status, "ticket_id": entry.ticket_id}

