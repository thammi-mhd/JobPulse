import httpx

from app.integrations.base import JobBoardAdapter, NormalizedJob


class LeverAdapter(JobBoardAdapter):
    async def fetch_jobs(self, board_identifier: str) -> list[NormalizedJob]:
        url = f"https://api.lever.co/v0/postings/{board_identifier}"
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(url, params={"mode": "json"})
            response.raise_for_status()
            payload = response.json()
        jobs: list[NormalizedJob] = []
        for item in payload:
            categories = item.get("categories") or {}
            jobs.append({
                "external_id": item["id"],
                "title": item["text"],
                "location": categories.get("location"),
                "employment_type": categories.get("commitment"),
                "description": item.get("descriptionPlain") or item.get("description") or "",
                "url": item["hostedUrl"],
                "posted_at": None,
            })
        return jobs