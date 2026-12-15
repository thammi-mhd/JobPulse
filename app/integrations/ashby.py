import httpx

from app.integrations.base import JobBoardAdapter, NormalizedJob


class AshbyAdapter(JobBoardAdapter):
    async def fetch_jobs(self, board_identifier: str) -> list[NormalizedJob]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board_identifier}"
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url)
            response.raise_for_status()
            payload = response.json()
        jobs: list[NormalizedJob] = []
        for item in payload.get("jobs", []):
            jobs.append({
                "external_id": item["id"],
                "title": item["title"],
                "location": item.get("location"),
                "employment_type": item.get("employmentType"),
                "description": item.get("descriptionPlain") or item.get("descriptionHtml") or "",
                "url": item["jobUrl"],
                "posted_at": item.get("publishedAt"),
            })
        return jobs