from pydantic import BaseModel, Field


class RelearnGenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1)
    topic_content: str = Field(..., min_length=20)


class RelearnGenerateResponse(BaseModel):
    summary: str
    image_url: str | None = None
    audio_data_url: str | None = None
