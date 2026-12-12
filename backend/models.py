from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Text, Index
from sqlalchemy.orm import declarative_base
from pgvector.sqlalchemy import Vector

Base = declarative_base()

class TestFailure(Base):
    __tablename__ = "test_failures"
    
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), nullable=False)
    test_id = Column(String(100), nullable=False)
    test_name = Column(String(255), nullable=False)
    test_config = Column(String(500), nullable=False)
    status = Column(String(50), default="NEW")
    log_file = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


    # Composite index for fast cursor pagination
    __table_args__ = (
        Index("idx_created_at_id", "created_at", "id"),
    )


class Ticket(Base):
    __tablename__ = "tickets"
    
    ticket_id = Column(String(50), primary_key=True)     # e.g., BUG-101
    title = Column(String(255), nullable=False)
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    creator_id = Column(String(100), default="triage-agent")
    description = Column(String(200), nullable=False)    # Strictly 200 chars per spec
    embedding = Column(Vector(384))  # Hot-issue semantic cache