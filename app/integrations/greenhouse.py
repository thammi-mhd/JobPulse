import httpx

from app.integrations.base import JobBoardAdapter, NormalizedJob


class GreenhouseAdapter(JobBoardAdapter):
    async def fetch_jobs(self, board_identifier: str) -> list[NormalizedJob]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{board_identifier}/jobs"
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, params={"content": "true"})
            response.raise_for_status()
            payload = response.json()
        jobs: list[NormalizedJob] = []
        for item in payload.get("jobs", []):
            location = item.get("location") or {}
            jobs.append({
                "external_id": str(item["id"]),
                "title": item["title"],
                "location": location.get("name") if isinstance(location, dict) else str(location),
                "employment_type": None,
                "description": item.get("content") or "",
                "url": item["absolute_url"],
                "posted_at": item.get("updated_at"),
            })
        return jobs