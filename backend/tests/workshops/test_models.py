from decimal import Decimal

import pytest
from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.exc import IntegrityError

from app.modules.auth.models import UserRole
from app.modules.workshops.models import (
    City,
    Province,
    Specialty,
    Workshop,
    WorkshopImage,
    WorkshopSpecialty,
)


def test_province_and_city_match_database_schema_and_relationships(db_session):
    province_col = City.__table__.c.province_id
    assert province_col.nullable is False
    assert any(
        isinstance(fk, ForeignKey) and fk.column.table.name == 'province' and fk.column.name == 'id'
        for fk in province_col.foreign_keys
    )
    assert any(
        isinstance(constraint, UniqueConstraint)
        and constraint.name == 'uq_city_province_name'
        and set(constraint.columns.keys()) == {'province_id', 'name'}
        for constraint in City.__table__.constraints
    )

    tehran_province = Province(name='تهران')
    fars_province = Province(name='فارس')
    db_session.add_all([tehran_province, fars_province])
    db_session.flush()

    tehran_city = City(name='تهران', province_id=tehran_province.id)
    shiraz_city = City(name='شیراز', province_id=fars_province.id)
    same_name_other_province = City(name='تهران', province_id=fars_province.id)
    db_session.add_all([tehran_city, shiraz_city, same_name_other_province])
    db_session.commit()
    db_session.refresh(tehran_province)
    db_session.refresh(tehran_city)

    assert tehran_city.province.id == tehran_province.id
    assert [c.id for c in tehran_province.cities] == [tehran_city.id]

    db_session.add(City(name='تهران', province_id=tehran_province.id))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    db_session.add(City(name='بدون استان'))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_workshop_relationships_and_properties(db_session, create_user, create_city):
    manager = create_user(role=UserRole.SHOP_MANAGER)
    city = create_city(name='تهران')
    s1 = Specialty(name='برق خودرو')
    s2 = Specialty(name='موتور')
    db_session.add_all([s1, s2])
    db_session.commit()

    shop = Workshop(
        manager_id=manager.id,
        name='تعمیرگاه مرکزی',
        phone='02112345678',
        city_id=city.id,
        address='خیابان آزادی',
        latitude=Decimal('35.700100'),
        longitude=Decimal('51.337700'),
        specialty_links=[WorkshopSpecialty(specialty_id=s1.id), WorkshopSpecialty(specialty_id=s2.id)],
    )
    db_session.add(shop)
    db_session.flush()

    img = WorkshopImage(shop_id=shop.id, file_path='media/workshops/1/a.jpg', is_cover=True, sort_order=0)
    db_session.add(img)
    db_session.commit()
    db_session.refresh(shop)

    assert shop.owner.id == manager.id
    assert shop.specialty_ids == [s1.id, s2.id]
    assert img.url == f'/workshops/{shop.id}/images/{img.id}/content'
    assert shop.is_active is True
    assert shop.change_deadline_hours == 12


def test_only_one_cover_image_per_workshop(db_session, create_user, create_city):
    manager = create_user(role=UserRole.SHOP_MANAGER)
    city = create_city(name='تهران')

    shop = Workshop(
        manager_id=manager.id,
        name='تعمیرگاه نمونه',
        phone='02112345678',
        city_id=city.id,
        address='خیابان انقلاب',
        latitude=Decimal('35.700000'),
        longitude=Decimal('51.400000'),
    )
    db_session.add(shop)
    db_session.commit()

    db_session.add(WorkshopImage(shop_id=shop.id, file_path='a.jpg', is_cover=True, sort_order=0))
    db_session.commit()

    db_session.add(WorkshopImage(shop_id=shop.id, file_path='b.jpg', is_cover=True, sort_order=1))
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_deleting_workshop_cascades_images_and_specialties(db_session, create_user, create_city):
    manager = create_user(role=UserRole.SHOP_MANAGER)
    city = create_city(name='تهران')
    spec = Specialty(name='جلوبندی')
    db_session.add(spec)
    db_session.commit()

    shop = Workshop(
        manager_id=manager.id,
        name='تعمیرگاه تست',
        phone='02112345678',
        city_id=city.id,
        address='تهران',
        latitude=Decimal('35.700000'),
        longitude=Decimal('51.400000'),
        specialty_links=[WorkshopSpecialty(specialty_id=spec.id)],
        images=[WorkshopImage(file_path='a.jpg', is_cover=True, sort_order=0)],
    )
    db_session.add(shop)
    db_session.commit()

    db_session.delete(shop)
    db_session.commit()
    assert db_session.query(WorkshopImage).count() == 0
    assert db_session.query(WorkshopSpecialty).count() == 0
