from pydantic import BaseModel, Field


class RootCausePredictRequest(BaseModel):
    Algebra: int = Field(..., ge=0, le=100)
    Functions: int = Field(..., ge=0, le=100)
    Limits: int = Field(..., ge=0, le=100)
    Differentiation: int = Field(..., ge=0, le=100)
    Integration: int = Field(..., ge=0, le=100)


class RootCausePredictResponse(BaseModel):
    predicted_root_cause: str
