from app.core.database import SessionLocal
from app.repositories.notification_repository import NotificationRepository
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.notification_tasks.create_notification")
def create_notification(user_id: int, title: str, message: str) -> int:
    db = SessionLocal()
    try:
        notification = NotificationRepository(db).create(user_id, title, message)
        return notification.id
    finally:
        db.close()