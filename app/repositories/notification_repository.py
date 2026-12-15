from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notification import Notification


class NotificationRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(self, user_id: int, title: str, message: str) -> Notification:
        notification = Notification(user_id=user_id, title=title, message=message)
        self.db.add(notification)
        self.db.commit()
        self.db.refresh(notification)
        return notification

    def list_for_user(self, user_id: int, limit: int, offset: int):
        statement = select(Notification).where(Notification.user_id == user_id)
        total = len(self.db.execute(statement).scalars().all())
        notifications = self.db.execute(
            statement.order_by(Notification.created_at.desc())
            .limit(limit)
            .offset(offset)
        ).scalars().all()
        return list(notifications), total

    def mark_read(self, notification_id: int, user_id: int) -> Notification | None:
        notification = self.db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
            )
        ).scalar_one_or_none()
        if notification is None:
            return None
        notification.is_read = True
        self.db.commit()
        self.db.refresh(notification)
        return notification
