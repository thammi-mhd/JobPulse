import pytest

from app.integrations.greenhouse import GreenhouseAdapter


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {
            "jobs": [{
                "id": 123,
                "title": "Backend Engineer",
                "location": {"name": "Remote"},
                "content": "<p>Build APIs</p>",
                "absolute_url": "https://example.com/jobs/123",
                "updated_at": "2026-12-01T10:00:00Z",
            }]
        }


class FakeAsyncClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return None

    async def get(self, *args, **kwargs):
        return FakeResponse()


@pytest.mark.asyncio
async def test_greenhouse_adapter_normalizes_real_api_shape(monkeypatch):
    import app.integrations.greenhouse as greenhouse
    monkeypatch.setattr(greenhouse.httpx, "AsyncClient", FakeAsyncClient)

    jobs = await GreenhouseAdapter().fetch_jobs("example")

    assert jobs[0]["external_id"] == "123"
    assert jobs[0]["title"] == "Backend Engineer"
    assert jobs[0]["location"] == "Remote"