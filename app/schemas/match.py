from datetime import datetime
from pydantic import BaseModel, ConfigDict


class MatchResponse(BaseModel):
    id: int
    job_id: int
    score: float
    explanation: dict
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)