import uuid
from mcp.server.fastmcp import FastMCP
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sentence_transformers import SentenceTransformer
from backend.models import Ticket

mcp = FastMCP("TicketingMCP")
engine = create_engine("postgresql://admin:password@localhost:5432/triage_agent_db")
SessionLocal = sessionmaker(bind=engine)
embedder = SentenceTransformer("all-MiniLM-L6-v2")

@mcp.tool()
def search_similar_tickets(error_summary: str, threshold:float=0.85) -> list[dict]:
    """
    Search existing tickets using sematic similarity on error context"""
    Args:
        error_summary (str): _description_
        threshold (float, optional): _description_. Defaults to 0.85.

    Returns:
        list[dict]: _description_
    """