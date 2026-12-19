from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class RepoCreate(BaseModel):
    github_url: str = Field(min_length=1, max_length=300)


class RepoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    github_url: str
    status: str
    stage: str
    progress: int
    error: str | None
    file_count: int
    commit_sha: str | None = None
    created_at: datetime
    updated_at: datetime
