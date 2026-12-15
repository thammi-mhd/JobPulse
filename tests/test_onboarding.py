import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import delete

from app.api.dependency import get_current_user
from app.core.database import SessionLocal
from app.main import app
from app.models.company import Company
from app.models.company_monitor import CompanyMonitor
from app.models.job import Job
from app.models.job_source import JobSource
from app.models.user import User
from app.schemas.preference import CompanyWebsiteVerification, PreferenceUpdate


def test_signup_and_onboarding_pages_serve_their_assets():
    with TestClient(app) as client:
        signup = client.get("/signup")
        login = client.get("/login")
        onboarding = client.get("/onboarding")
        dashboard = client.get("/dashboard")
        profile = client.get("/profile")
        job_detail = client.get("/jobs/1")
        notifications = client.get("/notifications")
        script = client.get("/static/js/onboarding.js")

    assert signup.status_code == 200
    assert 'src="/static/js/auth.js"' in signup.text
    assert login.status_code == 200
    assert onboarding.status_code == 200
    assert 'src="/static/js/onboarding.js"' in onboarding.text
    assert dashboard.status_code == 200
    assert profile.status_code == 200
    assert job_detail.status_code == 200
    assert notifications.status_code == 200
    assert script.status_code == 200


@pytest.mark.parametrize(
    "website",
    [
        "http://example.com",
        "https://localhost",
        "https://127.0.0.1",
        "https://example.com:8443",
        "https://user:password@example.com",
    ],
)
def test_company_website_verification_rejects_unsafe_urls(website):
    with pytest.raises(ValidationError):
        CompanyWebsiteVerification.model_validate({"website": website})


def test_company_website_verification_accepts_https():
    verified = CompanyWebsiteVerification.model_validate(
        {"website": "https://example.com/jobs"}
    )
    assert str(verified.website) == "https://example.com/jobs"


def test_company_url_endpoint_reports_format_checks_without_visiting_site():
    app.dependency_overrides[get_current_user] = lambda: User(
        username="url-check",
        email="url-check@example.test",
        hashed_password="unused-test-hash",
    )
    try:
        with TestClient(app) as client:
            response = client.post(
                "/api/v1/preferences/verify-company-url",
                json={"website": "https://example.com/jobs"},
            )
    finally:
        app.dependency_overrides.pop(get_current_user, None)

    assert response.status_code == 200
    assert response.json()["valid"] is True
    assert "was not requested" in response.json()["message"]


def test_preference_update_normalizes_company_names_and_accepts_company_website():
    update = PreferenceUpdate.model_validate({
        "desired_roles": ["Backend Engineer"],
        "company_monitors": [{
            "company_name": "  Example   Company ",
            "company_website": "https://example.com",
        }],
    })

    assert update.company_monitors[0].company_name == "Example Company"
    assert str(update.company_monitors[0].company_website) == "https://example.com/"


def test_preference_update_rejects_duplicate_company_names():
    with pytest.raises(ValidationError, match="only be selected once"):
        PreferenceUpdate.model_validate({
            "company_monitors": [
                {"company_name": "Example"},
                {"company_name": " example "},
            ],
        })


def test_saving_preferences_persists_company_requests_and_status():
    suffix = uuid.uuid4().hex[:12]
    db = SessionLocal()
    user = User(
        username=f"onboard-{suffix}",
        email=f"onboard-{suffix}@example.test",
        hashed_password="unused-test-hash",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    user_id = user.id
    db.close()
    app.dependency_overrides[get_current_user] = lambda: user
    company_id = None
    other_company_id = None

    try:
        with TestClient(app) as client:
            response = client.put(
                "/api/v1/preferences",
                json={
                    "desired_roles": ["Backend Engineer"],
                    "skills": ["Python"],
                    "locations": ["Remote"],
                    "employment_types": ["Full-time"],
                    "remote_only": True,
                    "company_monitors": [{
                        "company_name": f"Requested Company {suffix}",
                        "company_website": "https://example.test",
                        "is_active": True,
                    }],
                },
            )
            assert response.status_code == 200, response.text
            saved = response.json()
            assert saved["onboarding_completed"] is True
            assert saved["desired_roles"] == ["Backend Engineer"]
            assert saved["skills"] == ["Python"]
            assert saved["company_monitors"][0]["monitoring_status"] == "awaiting_setup"
            company_id = saved["company_monitors"][0]["company_id"]

            db = SessionLocal()
            other_company = Company(name=f"Other Company {suffix}")
            db.add(other_company)
            db.flush()
            other_company_id = other_company.id
            selected_source = JobSource(
                company_id=company_id,
                provider="greenhouse",
                board_identifier=f"selected-{suffix}",
            )
            other_source = JobSource(
                company_id=other_company_id,
                provider="greenhouse",
                board_identifier=f"other-{suffix}",
            )
            db.add_all([selected_source, other_source])
            db.flush()
            posted_at = datetime.now(timezone.utc)
            db.add_all([
                Job(
                    source_id=selected_source.id,
                    company_id=company_id,
                    external_id="preferred-role",
                    title="Backend Engineer",
                    location="Remote",
                    employment_type="Full-time",
                    description="Build backend services with Python",
                    url="https://example.test/jobs/preferred-role",
                    posted_at=posted_at,
                ),
                Job(
                    source_id=selected_source.id,
                    company_id=company_id,
                    external_id="unrelated-role",
                    title="Product Manager",
                    location="Remote",
                    employment_type="Full-time",
                    description="Lead product strategy",
                    url="https://example.test/jobs/unrelated-role",
                    posted_at=posted_at,
                ),
                Job(
                    source_id=other_source.id,
                    company_id=other_company_id,
                    external_id="unmonitored-company-role",
                    title="Backend Engineer",
                    location="Remote",
                    employment_type="Full-time",
                    description="Build backend services",
                    url="https://other.example.test/jobs/backend",
                    posted_at=posted_at,
                ),
            ])
            db.commit()
            db.close()

            preferences = client.get("/api/v1/preferences")
            assert preferences.json()["company_monitors"][0]["company_id"] == company_id
            assert preferences.json()["company_monitors"][0]["monitoring_status"] == "enabled"
            recommendations = client.get("/api/v1/jobs/recommended")
            assert recommendations.status_code == 200
            assert [job["title"] for job in recommendations.json()["jobs"]] == [
                "Backend Engineer"
            ]
    finally:
        app.dependency_overrides.pop(get_current_user, None)
        cleanup = SessionLocal()
        company_ids = [item for item in (company_id, other_company_id) if item is not None]
        if company_ids:
            cleanup.execute(
                delete(CompanyMonitor).where(CompanyMonitor.company_id.in_(company_ids))
            )
            cleanup.execute(delete(Job).where(Job.company_id.in_(company_ids)))
            cleanup.execute(delete(JobSource).where(JobSource.company_id.in_(company_ids)))
            cleanup.execute(delete(Company).where(Company.id.in_(company_ids)))
        cleanup.execute(delete(User).where(User.id == user_id))
        cleanup.commit()
        cleanup.close()


def test_monitoring_worker_only_syncs_enabled_company_subscriptions(monkeypatch):
    import app.workers.monitoring_tasks as monitoring_tasks

    suffix = uuid.uuid4().hex[:12]
    db = SessionLocal()
    user = User(
        username=f"worker-{suffix}",
        email=f"worker-{suffix}@example.test",
        hashed_password="unused-test-hash",
    )
    companies = [
        Company(name=f"{label} {suffix}")
        for label in ("Selected", "Unselected", "Paused")
    ]
    db.add_all([user, *companies])
    db.flush()
    user_id = user.id
    company_ids = [company.id for company in companies]
    sources = [
        JobSource(
            company_id=company.id,
            provider="greenhouse",
            board_identifier=str(index),
        )
        for index, company in enumerate(companies)
    ]
    db.add_all(sources)
    db.flush()
    source_ids = [source.id for source in sources]
    db.add_all([
        CompanyMonitor(user_id=user_id, company_id=company_ids[0], is_active=True),
        CompanyMonitor(user_id=user_id, company_id=company_ids[2], is_active=False),
    ])
    db.commit()
    db.close()
    seen = []
    monkeypatch.setattr(
        monitoring_tasks,
        "sync_source",
        lambda source_id: seen.append(source_id) or 1,
    )

    try:
        monitoring_tasks.sync_active_sources.run()
        assert source_ids[0] in seen
        assert source_ids[1] not in seen
        assert source_ids[2] not in seen
    finally:
        cleanup = SessionLocal()
        cleanup.execute(
            delete(CompanyMonitor).where(CompanyMonitor.company_id.in_(company_ids))
        )
        cleanup.execute(delete(JobSource).where(JobSource.company_id.in_(company_ids)))
        cleanup.execute(delete(User).where(User.id == user_id))
        cleanup.execute(delete(Company).where(Company.id.in_(company_ids)))
        cleanup.commit()
        cleanup.close()
