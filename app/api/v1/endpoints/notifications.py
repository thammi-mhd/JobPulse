from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.dependency import get_current_user, get_notification_repository
from app.models.user import User
from app.repositories.notification_repository import NotificationRepository


router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("")
def list_notifications(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    repository: NotificationRepository = Depends(get_notification_repository),
) -> dict:
    notifications, total = repository.list_for_user(current_user.id, limit, offset)
    return {
        "message": "Notifications retrieved successfully",
        "total": total,
        "notifications": [
            {
                "id": item.id,
                "title": item.title,
                "message": item.message,
                "is_read": item.is_read,
                "created_at": item.created_at,
            }
            for item in notifications
        ],
    }


@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    repository: NotificationRepository = Depends(get_notification_repository),
) -> dict:
    notification = repository.mark_read(notification_id, current_user.id)
    if notification is None:
        raise HTTPException(404, "Notification not found")
    return {"message": "Notification marked as read"}