"""Pydantic models for API requests and responses."""
from pydantic import BaseModel, Field
from typing import Optional, List


class ChatMessage(BaseModel):
    """Single chat message."""
    role: str = Field(..., description="Message role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    """Request model for chat endpoint."""
    message: str = Field(..., description="User's message", min_length=1)
    conversation_history: Optional[List[ChatMessage]] = Field(
        default=[], description="Previous conversation messages"
    )


class ChatResponse(BaseModel):
    """Response model for chat endpoint."""
    response: str = Field(..., description="AI's response")
    sources: Optional[List[str]] = Field(default=[], description="Source references")
    route_info: Optional[str] = Field(default=None, description="Extracted route information")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    vector_store_loaded: bool
    message: str

