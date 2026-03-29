from pydantic import BaseModel, Field


class CognitiveAnalyzeRequest(BaseModel):
    image: str = Field(..., min_length=20)
    session_id: str = Field(..., min_length=6, max_length=128)
    elapsed_seconds: int = Field(..., ge=0)


class CognitiveAnalyzeResponse(BaseModel):
    cognitive_state: str
    face_detected: bool
    face_presence_value: int = Field(..., ge=0, le=1)
    elapsed_seconds: int
