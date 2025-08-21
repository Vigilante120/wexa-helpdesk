import os
import asyncio
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
import motor.motor_asyncio
from dotenv import load_dotenv

from agents.triage_agent import TriageAgent
from agents.llm_provider import LLMProvider
from models.agent_models import (
    TriageRequest, 
    TriageResponse, 
    ClassificationResult,
    RetrievalResult,
    DraftResult
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global variables
db_client = None
database = None
triage_agent = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global db_client, database, triage_agent

    try:
        # Connect to MongoDB
        mongo_uri = os.getenv('MONGO_URI', 'mongodb://localhost:27017')
        db_client = motor.motor_asyncio.AsyncIOMotorClient(mongo_uri)
        database = db_client.helpdesk

        # Initialize LLM provider
        llm_provider = LLMProvider(
            stub_mode=os.getenv('STUB_MODE', 'true').lower() == 'true',
            openai_api_key=os.getenv('OPENAI_API_KEY')
        )

        # Initialize triage agent
        triage_agent = TriageAgent(database, llm_provider)

        logger.info("🤖 Agent worker started successfully")
        logger.info(f"📊 Stub mode: {llm_provider.stub_mode}")

        yield

    except Exception as e:
        logger.error(f"❌ Failed to start agent worker: {e}")
        raise

    finally:
        # Shutdown
        if db_client:
            db_client.close()
        logger.info("🔄 Agent worker shutdown complete")

# Create FastAPI app
app = FastAPI(
    title="Wexa AI Agent Worker",
    description="Smart Helpdesk AI Agent for Ticket Triage",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response Models
class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    stub_mode: bool

# Health check endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="healthy",
        timestamp=datetime.utcnow().isoformat(),
        version="1.0.0",
        stub_mode=triage_agent.llm_provider.stub_mode if triage_agent else True
    )

# Main triage endpoint
@app.post("/api/agent/triage", response_model=TriageResponse)
async def trigger_triage(
    request: TriageRequest,
    background_tasks: BackgroundTasks
):
    try:
        if not triage_agent:
            raise HTTPException(status_code=503, detail="Agent not initialized")

        logger.info(f"🎯 Starting triage for ticket: {request.ticket_id}")

        # Run triage in background
        background_tasks.add_task(
            triage_agent.process_ticket,
            request.ticket_id,
            request.trace_id
        )

        return TriageResponse(
            success=True,
            message="Triage started successfully",
            ticket_id=request.ticket_id,
            trace_id=request.trace_id
        )

    except Exception as e:
        logger.error(f"❌ Triage failed for ticket {request.ticket_id}: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Triage failed: {str(e)}"
        )

# Get agent suggestion
@app.get("/api/agent/suggestion/{ticket_id}")
async def get_suggestion(ticket_id: str):
    try:
        if not database:
            raise HTTPException(status_code=503, detail="Database not available")

        # Find the suggestion
        suggestion = await database.agentsuggestions.find_one(
            {"ticketId": ticket_id}
        )

        if not suggestion:
            raise HTTPException(status_code=404, detail="Suggestion not found")

        return {
            "success": True,
            "suggestion": {
                "id": str(suggestion["_id"]),
                "ticketId": suggestion["ticketId"],
                "traceId": suggestion["traceId"],
                "predictedCategory": suggestion["predictedCategory"],
                "articleIds": [str(aid) for aid in suggestion["articleIds"]],
                "draftReply": suggestion["draftReply"],
                "confidence": suggestion["confidence"],
                "autoClosed": suggestion["autoClosed"],
                "modelInfo": suggestion["modelInfo"],
                "reasoning": suggestion.get("reasoning", {}),
                "createdAt": suggestion["createdAt"]
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to get suggestion for ticket {ticket_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Test classification endpoint
@app.post("/api/agent/classify")
async def test_classify(data: dict):
    try:
        if not triage_agent:
            raise HTTPException(status_code=503, detail="Agent not initialized")

        text = data.get("text", "")
        if not text:
            raise HTTPException(status_code=400, detail="Text required")

        result = await triage_agent.classify_ticket(text)

        return {
            "success": True,
            "classification": {
                "predicted_category": result.predicted_category,
                "confidence": result.confidence,
                "reasoning": result.reasoning
            }
        }

    except Exception as e:
        logger.error(f"❌ Classification test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Test retrieval endpoint
@app.post("/api/agent/retrieve")
async def test_retrieve(data: dict):
    try:
        if not triage_agent:
            raise HTTPException(status_code=503, detail="Agent not initialized")

        query = data.get("query", "")
        if not query:
            raise HTTPException(status_code=400, detail="Query required")

        result = await triage_agent.retrieve_articles(query)

        return {
            "success": True,
            "retrieval": {
                "articles": [
                    {
                        "id": str(article["_id"]),
                        "title": article["title"],
                        "score": article.get("score", 0)
                    }
                    for article in result.articles
                ],
                "total_found": len(result.articles)
            }
        }

    except Exception as e:
        logger.error(f"❌ Retrieval test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
