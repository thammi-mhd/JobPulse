from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    jobs,
    matches,
    notifications,
    preferences,
    profile,
    resumes,
    users,
)

router = APIRouter()


router.include_router(jobs.router, tags=["jobs"])
router.include_router(users.router, tags=["users"])
router.include_router(auth.router, tags=["auth"])
router.include_router(resumes.router, tags=["resumes"])
router.include_router(profile.router, tags=["profile"])
router.include_router(preferences.router, tags=["preferences"])
router.include_router(matches.router, tags=["matches"])
router.include_router(notifications.router, tags=["notifications"])