from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter(include_in_schema=False)
TEMPLATE_DIR = Path(__file__).parent / "templates"


@router.get("/signup")
def signup_page() -> FileResponse:
    return FileResponse(TEMPLATE_DIR / "auth" / "signup.html", media_type="text/html")


@router.get("/login")
def login_page() -> FileResponse:
    return FileResponse(TEMPLATE_DIR / "auth" / "signin.html", media_type="text/html")


@router.get("/onboarding")
def onboarding_page() -> FileResponse:
    return FileResponse(
        TEMPLATE_DIR / "dashboard" / "onboarding.html",
        media_type="text/html",
    )


@router.get("/")
def home_page() -> FileResponse:
    return FileResponse(TEMPLATE_DIR / "home.html", media_type="text/html")


@router.get("/dashboard")
def dashboard_page() -> FileResponse:
    return FileResponse(
        TEMPLATE_DIR / "dashboard" / "dashboard.html",
        media_type="text/html",
    )


@router.get("/profile")
def profile_page() -> FileResponse:
    return FileResponse(
        TEMPLATE_DIR / "dashboard" / "profile_settings.html",
        media_type="text/html",
    )


@router.get("/notifications")
def notifications_page() -> FileResponse:
    return FileResponse(
        TEMPLATE_DIR / "dashboard" / "notifications.html",
        media_type="text/html",
    )


@router.get("/jobs/{job_id}")
def job_detail_page(job_id: int) -> FileResponse:
    return FileResponse(
        TEMPLATE_DIR / "dashboard" / "job_view.html",
        media_type="text/html",
    )
