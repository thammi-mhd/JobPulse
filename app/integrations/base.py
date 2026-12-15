from abc import ABC, abstractmethod
from typing import TypedDict


class NormalizedJob(TypedDict):
    external_id: str
    title: str
    location: str | None
    employment_type: str | None
    description: str
    url: str
    posted_at: str | None


class JobBoardAdapter(ABC):
    @abstractmethod
    async def fetch_jobs(self, board_identifier: str) -> list[NormalizedJob]:
        raise NotImplementedError