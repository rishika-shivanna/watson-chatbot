from pydantic import BaseModel
from typing import List, Optional

class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None

class SourceItem(BaseModel):
    title: str
    url: str

class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceItem]