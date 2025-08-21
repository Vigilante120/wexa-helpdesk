from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum

class TicketCategory(str, Enum):
    BILLING = "billing"
    TECH = "tech"
    SHIPPING = "shipping"
    OTHER = "other"

class TicketStatus(str, Enum):
    OPEN = "open"
    TRIAGED = "triaged"
    WAITING_HUMAN = "waiting_human"
    RESOLVED = "resolved"
    CLOSED = "closed"

class ActorType(str, Enum):
    SYSTEM = "system"
    AGENT = "agent"
    USER = "user"

class AuditAction(str, Enum):
    TICKET_CREATED = "TICKET_CREATED"
    AGENT_PLANNING = "AGENT_PLANNING"
    AGENT_CLASSIFIED = "AGENT_CLASSIFIED"
    KB_RETRIEVED = "KB_RETRIEVED"
    DRAFT_GENERATED = "DRAFT_GENERATED"
    AUTO_CLOSED = "AUTO_CLOSED"
    ASSIGNED_TO_HUMAN = "ASSIGNED_TO_HUMAN"
    REPLY_SENT = "REPLY_SENT"
    STATUS_CHANGED = "STATUS_CHANGED"
    TICKET_REOPENED = "TICKET_REOPENED"
    TICKET_CLOSED = "TICKET_CLOSED"
    AGENT_ERROR = "AGENT_ERROR"

# Request/Response Models for API
class TriageRequest(BaseModel):
    ticket_id: str = Field(..., description="Ticket ID to process")
    trace_id: str = Field(..., description="Unique trace ID for logging")

class TriageResponse(BaseModel):
    success: bool
    message: str
    ticket_id: str
    trace_id: str

class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    stub_mode: bool
    database_connected: bool = True
    redis_connected: bool = True

# AI Processing Models
class ClassificationResult(BaseModel):
    predicted_category: TicketCategory = Field(..., description="Predicted category")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score (0-1)")
    reasoning: str = Field(..., description="Explanation of classification decision")
    keyword_scores: Dict[str, int] = Field(default_factory=dict, description="Keyword match scores per category")
    processing_time_ms: int = Field(default=0, description="Processing time in milliseconds")

class RetrievalResult(BaseModel):
    articles: List[Dict[str, Any]] = Field(..., description="Retrieved knowledge base articles")
    query: str = Field(..., description="Search query used for retrieval")
    total_found: int = Field(..., description="Total number of articles found")
    search_method: str = Field(default="text_search", description="Search method used (text_search, keyword, fallback)")
    processing_time_ms: int = Field(default=0, description="Processing time in milliseconds")

class DraftResult(BaseModel):
    draft_reply: str = Field(..., description="Generated draft reply")
    citations: List[str] = Field(..., description="Article IDs cited in the response")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Generation confidence score")
    reasoning: str = Field(..., description="Explanation of draft generation process")
    template_used: str = Field(default="", description="Response template used")
    processing_time_ms: int = Field(default=0, description="Processing time in milliseconds")

class DecisionResult(BaseModel):
    auto_close: bool = Field(..., description="Whether to automatically close the ticket")
    combined_confidence: float = Field(..., ge=0.0, le=1.0, description="Combined confidence score")
    threshold: float = Field(..., ge=0.0, le=1.0, description="Threshold used for decision")
    reasoning: str = Field(..., description="Explanation of the decision")
    factors: List[str] = Field(default_factory=list, description="Factors that influenced the decision")

# Database Models (for validation)
class ModelInfo(BaseModel):
    provider: str = Field(default="stub", description="AI provider (stub, openai, etc.)")
    model: str = Field(default="deterministic", description="Model name or version")
    prompt_version: str = Field(default="1.0", description="Prompt template version")
    latency_ms: int = Field(default=0, description="Processing latency in milliseconds")
    temperature: float = Field(default=0.1, description="Model temperature setting")

class ReasoningInfo(BaseModel):
    classification_reason: str = Field(..., description="Why this category was chosen")
    retrieval_score: int = Field(default=0, description="Number of articles retrieved")
    confidence_factors: List[str] = Field(default_factory=list, description="Factors affecting confidence")
    decision_factors: List[str] = Field(default_factory=list, description="Factors in auto-close decision")

class AgentSuggestion(BaseModel):
    ticket_id: str = Field(..., description="Associated ticket ID")
    trace_id: str = Field(..., description="Unique trace ID for this workflow")
    predicted_category: TicketCategory = Field(..., description="AI-predicted ticket category")
    article_ids: List[str] = Field(default_factory=list, description="Knowledge base article IDs used")
    draft_reply: str = Field(..., description="AI-generated draft response")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Overall confidence score")
    auto_closed: bool = Field(default=False, description="Whether ticket was auto-closed")
    model_info: ModelInfo = Field(..., description="Information about the AI model used")
    reasoning: ReasoningInfo = Field(..., description="Detailed reasoning for the suggestion")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="When suggestion was created")

# Test and Debug Models
class ClassificationTestRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, description="Text to classify")

class ClassificationTestResponse(BaseModel):
    success: bool
    classification: ClassificationResult

class RetrievalTestRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    limit: int = Field(default=3, ge=1, le=10, description="Maximum number of articles to retrieve")

class RetrievalTestResponse(BaseModel):
    success: bool
    retrieval: RetrievalResult

class DraftTestRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000, description="Customer message")
    category: TicketCategory = Field(..., description="Ticket category")
    articles: List[Dict[str, Any]] = Field(default_factory=list, description="Knowledge base articles to use")

class DraftTestResponse(BaseModel):
    success: bool
    draft: DraftResult

# Error Models
class ErrorDetail(BaseModel):
    code: str = Field(..., description="Error code")
    message: str = Field(..., description="Human-readable error message")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional error details")

class ErrorResponse(BaseModel):
    success: bool = False
    error: ErrorDetail
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    trace_id: Optional[str] = None
