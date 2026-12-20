from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.modules.auth.models import User, UserRole
from app.modules.reviews.models import ReportStatus, Review, ReviewReport
from app.modules.workshops.models import Workshop


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_users(
    db: Session,
    *,
    role: UserRole | None = None,
    is_active: bool | None = None,
    search: str | None = None,
    page: int = 1,
    page_size: int = 20,
) -> tuple[list[User], int]:
    stmt = select(User)

    if role is not None:
        stmt = stmt.where(User.role == role)
    if is_active is not None:
        stmt = stmt.where(User.is_active == is_active)

    term = search.strip() if search else ""
    if term:
        pattern = f"%{_escape_like(term)}%"
        stmt = stmt.where(
            or_(
                User.first_name.ilike(pattern, escape="\\"),
                User.last_name.ilike(pattern, escape="\\"),
                User.phone.ilike(pattern, escape="\\"),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    items = db.scalars(stmt.order_by(User.id).offset((page - 1) * page_size).limit(page_size)).all()
    return list(items), total


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def list_workshops(db: Session, offset: int, limit: int) -> list[Workshop]:
    return list(db.scalars(select(Workshop).order_by(Workshop.id).offset(offset).limit(limit)))


def list_review_reports(
    db: Session, state: ReportStatus | None, offset: int, limit: int
) -> list[dict]:
    query = select(ReviewReport, Review).join(Review)
    if state:
        query = query.where(ReviewReport.status == state)
    return [
        {"report": report, "review": review}
        for report, review in db.execute(
            query.order_by(ReviewReport.id.desc()).offset(offset).limit(limit)
        )
    ]
