from datetime import datetime
from typing import get_type_hints

import sqlalchemy as sa
from sqlalchemy.orm import Mapped

from app.modules.reviews.models import (
    ReportStatus,
    Review,
    ReviewReport,
    ReviewTarget,
)


def test_review_table_name_and_columns():
    assert Review.__tablename__ == "review"

    assert set(Review.__table__.columns.keys()) == {
        "id",
        "appointment_id",
        "reviewer_id",
        "target_type",
        "rating",
        "comment",
        "is_hidden",
        "created_at",
        "updated_at",
    }


def test_review_target_enum_values():
    assert {item.value for item in ReviewTarget} == {"SHOP", "CUSTOMER"}


def test_review_has_unique_constraint_per_appointment_reviewer_and_target():
    constraints = {
        constraint.name: constraint
        for constraint in Review.__table__.constraints
    }

    assert "uq_review_once" in constraints

    unique_constraint = constraints["uq_review_once"]
    assert isinstance(unique_constraint, sa.UniqueConstraint)
    assert {column.name for column in unique_constraint.columns} == {
        "appointment_id",
        "reviewer_id",
        "target_type",
    }


def test_review_rating_constraint():
    constraints = {
        constraint.name: constraint
        for constraint in Review.__table__.constraints
    }

    assert "ck_review_rating" in constraints
    assert isinstance(constraints["ck_review_rating"], sa.CheckConstraint)
    assert "rating BETWEEN 1 AND 5" in str(
        constraints["ck_review_rating"].sqltext
    )


def test_review_report_table_name_and_columns():
    assert ReviewReport.__tablename__ == "review_report"

    assert set(ReviewReport.__table__.columns.keys()) == {
        "id",
        "review_id",
        "reporter_id",
        "reason",
        "status",
        "resolved_by",
        "resolved_at",
        "resolution_note",
        "created_at",
    }


def test_report_status_enum_values():
    assert {item.value for item in ReportStatus} == {
        "PENDING",
        "UPHELD",
        "DISMISSED",
    }


def test_review_report_unique_constraint():
    constraints = {
        constraint.name: constraint
        for constraint in ReviewReport.__table__.constraints
    }

    assert "uq_report_once" in constraints

    unique_constraint = constraints["uq_report_once"]
    assert isinstance(unique_constraint, sa.UniqueConstraint)
    assert {column.name for column in unique_constraint.columns} == {
        "review_id",
        "reporter_id",
    }


def test_review_timestamp_annotations_use_datetime():
    review_types = get_type_hints(Review)
    report_types = get_type_hints(ReviewReport)

    assert review_types["created_at"] == Mapped[datetime]
    assert review_types["updated_at"] == Mapped[datetime]
    assert report_types["created_at"] == Mapped[datetime]
    assert report_types["resolved_at"] == Mapped[datetime | None]

def test_review_and_report_partial_indexes():
    review_indexes = {
        index.name: index for index in Review.__table__.indexes
    }
    report_indexes = {
        index.name: index for index in ReviewReport.__table__.indexes
    }

    assert "idx_review_appointment" in review_indexes
    assert "idx_report_pending" in report_indexes

    review_index = review_indexes["idx_review_appointment"]
    report_index = report_indexes["idx_report_pending"]

    assert [column.name for column in review_index.columns] == [
        "appointment_id",
        "target_type",
    ]
    assert [column.name for column in report_index.columns] == ["created_at"]

    assert "is_hidden" in str(review_index.dialect_options["postgresql"]["where"])
    assert "PENDING" in str(report_index.dialect_options["postgresql"]["where"])


def test_review_report_review_foreign_key_cascades_on_delete():
    foreign_keys = {
        foreign_key.target_fullname: foreign_key
        for foreign_key in ReviewReport.__table__.foreign_keys
    }

    review_fk = foreign_keys["review.id"]
    assert review_fk.ondelete == "CASCADE"


def test_review_report_resolution_constraint():
    constraints = {
        constraint.name: constraint
        for constraint in ReviewReport.__table__.constraints
    }

    constraint = constraints["ck_report_resolution"]
    assert isinstance(constraint, sa.CheckConstraint)
    sql = str(constraint.sqltext).upper()
    assert "PENDING" in sql
    assert "RESOLVED_AT IS NULL" in sql
    assert "RESOLVED_BY IS NULL" in sql
    assert "RESOLVED_AT IS NOT NULL" in sql
    assert "RESOLVED_BY IS NOT NULL" in sql
