from datetime import datetime

from app.integrations.ashby import AshbyAdapter
from app.integrations.greenhouse import GreenhouseAdapter
from app.integrations.lever import LeverAdapter
from app.repositories.job_repository import JobRepository


class MonitoringService:
    @staticmethod
    def adapter(provider: str):
        adapters = {
            "greenhouse": GreenhouseAdapter(),
            "lever": LeverAdapter(),
            "ashby": AshbyAdapter(),
        }
        if provider not in adapters:
            raise ValueError(f"Unsupported job provider: {provider}")
        return adapters[provider]

    @staticmethod
    def parse_datetime(value: str | None) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    async def sync_source(self, repository: JobRepository, source_id: int) -> int:
        source = repository.get_source(source_id)
        if source is None:
            raise ValueError("Job source not found")
        if not source.is_active:
            return 0
        adapter = self.adapter(source.provider.lower())
        normalized_jobs = await adapter.fetch_jobs(source.board_identifier)
        for normalized in normalized_jobs:
            repository.upsert_source_job(
                source_id=source.id,
                company_id=source.company_id,
                external_id=normalized["external_id"],
                title=normalized["title"],
                location=normalized["location"],
                employment_type=normalized["employment_type"],
                description=normalized["description"],
                url=normalized["url"],
                posted_at=self.parse_datetime(normalized["posted_at"]),
            )
        repository.mark_source_synced(source)
        return len(normalized_jobs)