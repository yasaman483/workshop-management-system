from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification


class NotificationNotFoundError(Exception):
    pass


def list_notifications(
    db: Session,
    user_id: int,
    limit: int,
    before_id: int | None = None,
) -> tuple[list[Notification], int | None]:
    statement = select(Notification).where(
        Notification.user_id == user_id,
    )

    if before_id is not None:
        statement = statement.where(Notification.id < before_id)

    rows = list(
        db.scalars(
            statement
            .order_by(Notification.id.desc())
            .limit(limit + 1)
        ).all()
    )

    has_more = len(rows) > limit
    items = rows[:limit]
    next_before_id = items[-1].id if has_more else None

    return items, next_before_id


def count_unread_notifications(db: Session, user_id: int) -> int:
    return db.scalar(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.is_read.is_(False),
        )
    ) or 0


def mark_notification_read(
    db: Session,
    user_id: int,
    notification_id: int,
) -> Notification:
    notification = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
    )

    if notification is None:
        raise NotificationNotFoundError()

    if notification.is_read:
        return notification

    try:
        db.execute(
            update(Notification)
            .where(
                Notification.id == notification_id,
                Notification.user_id == user_id,
                Notification.is_read.is_(False),
            )
            .values(
                is_read=True,
                read_at=datetime.now(timezone.utc),
            )
            .execution_options(synchronize_session=False)
        )
        db.commit()
        db.refresh(notification)
    except Exception:
        db.rollback()
        raise

    return notification