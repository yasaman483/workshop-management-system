"""Read queries shared by workshop listings, details and suggestions."""

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from .models import City, Specialty, Workshop, WorkshopSpecialty


def workshop_query() -> Select[tuple[Workshop]]:
    return select(Workshop).options(
        joinedload(Workshop.manager),
        selectinload(Workshop.images),
        selectinload(Workshop.specialty_links),
    )


def active_workshops(
    city_ids: list[int] | None, specialty_ids: list[int] | None
) -> Select[tuple[Workshop]]:
    stmt = workshop_query().where(Workshop.is_active.is_(True))
    if city_ids:
        stmt = stmt.where(Workshop.city_id.in_(city_ids))
    if specialty_ids:
        stmt = stmt.where(
            Workshop.id.in_(
                select(WorkshopSpecialty.shop_id).where(
                    WorkshopSpecialty.specialty_id.in_(specialty_ids)
                )
            )
        )
    return stmt


def search_workshops(
    db: Session,
    *,
    q: str | None,
    city_ids: list[int] | None,
    specialty_ids: list[int] | None,
    sort_by: str,
    sort_order: str,
    offset: int,
    limit: int,
):
    stmt = active_workshops(city_ids, specialty_ids)
    if q is not None:
        pattern = f'%{q.strip()}%'
        stmt = stmt.where(
            Workshop.name.ilike(pattern)
            | Workshop.city.has(City.name.ilike(pattern))
            | Workshop.id.in_(
                select(WorkshopSpecialty.shop_id)
                .join(Specialty)
                .where(Specialty.name.ilike(pattern), Specialty.is_active.is_(True))
            )
        )
    city = select(City.name).where(City.id == Workshop.city_id).scalar_subquery()
    specialty = (
        select(func.min(Specialty.name))
        .select_from(WorkshopSpecialty)
        .join(Specialty)
        .where(WorkshopSpecialty.shop_id == Workshop.id, Specialty.is_active.is_(True))
        .scalar_subquery()
    )
    sort_col = {
        'id': Workshop.id,
        'name': Workshop.name,
        'city_id': Workshop.city_id,
        'city': city,
        'specialty': specialty,
    }[sort_by]
    order_expr = sort_col.desc() if sort_order == 'desc' else sort_col.asc()
    return db.scalars(
        stmt.order_by(order_expr, Workshop.id.asc()).offset(offset).limit(limit)
    ).all()
