"""Account recovery, closing slots and workshop-only reviews."""
from alembic import op
import sqlalchemy as sa

revision = "0008_workshop_only"
down_revision = "0006_guard_capacity_reduction"


def upgrade():
    op.execute("""
    ALTER TABLE user_account ADD COLUMN IF NOT EXISTS version integer NOT NULL DEFAULT 0;
    CREATE TABLE IF NOT EXISTS password_recovery (
        user_id bigint PRIMARY KEY REFERENCES user_account(id) ON DELETE CASCADE,
        digest varchar(64) NOT NULL, expires timestamptz NOT NULL,
        sent timestamptz NOT NULL, attempts integer NOT NULL, verified boolean NOT NULL
    );
    ALTER TABLE workshop_slot_template DROP CONSTRAINT ck_template_4h,
        ADD CONSTRAINT ck_template_4h CHECK (end_time > start_time AND end_time-start_time <= interval '4 hours');
    ALTER TABLE time_slot DROP CONSTRAINT ck_slot_4h,
        ADD CONSTRAINT ck_slot_4h CHECK (end_time > start_time AND end_time-start_time <= interval '4 hours');
    """)
    op.execute("""
    CREATE OR REPLACE FUNCTION fn_guard_slot_template() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
        PERFORM 1 FROM workshop_working_day w
        WHERE w.shop_id = NEW.shop_id AND w.weekday = NEW.weekday
          AND NEW.start_time >= w.open_time AND NEW.end_time <= w.close_time;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'slot template is outside the working hours of the shop' USING ERRCODE = 'CR020';
        END IF;
        IF NEW.end_time-NEW.start_time < interval '4 hours' AND NOT EXISTS (
            SELECT FROM workshop_working_day WHERE shop_id=NEW.shop_id AND weekday=NEW.weekday
            AND close_time=NEW.end_time
        ) THEN
            RAISE EXCEPTION 'ck_template_4h: only closing slot may be short' USING ERRCODE='23514', CONSTRAINT='ck_template_4h';
        END IF;
        RETURN NEW;
    END $$;
    """)

    # Only existing installations with retired tables need data archival.
    legacy = op.get_bind().scalar(sa.text(
        "SELECT to_regclass('workshop_mechanic') IS NOT NULL"
    ))
    if not legacy:
        return

    # Archive the retired data without any live FKs or API access. Keep the
    # original identifiers for an administrator restoring a previous backup.
    op.execute("""
    LOCK TABLE appointment, review, review_report, workshop_mechanic,
        workshop_service, service_category IN ACCESS EXCLUSIVE MODE;
    CREATE SCHEMA archive_workshop_legacy;
    REVOKE ALL ON SCHEMA archive_workshop_legacy FROM PUBLIC;
    CREATE TABLE archive_workshop_legacy.catalog AS TABLE service_category;
    CREATE TABLE archive_workshop_legacy.offerings AS TABLE workshop_service;
    CREATE TABLE archive_workshop_legacy.members AS TABLE workshop_mechanic;
    CREATE TABLE archive_workshop_legacy.appointments AS
        SELECT id, mechanic_id, services FROM appointment
        WHERE mechanic_id IS NOT NULL OR json_array_length(services) > 0;
    CREATE TABLE archive_workshop_legacy.reviews AS
        SELECT id, to_jsonb(r) AS original FROM review r
        WHERE r.target_type::text='MECHANIC'
           OR (r.target_type::text='CUSTOMER' AND EXISTS (
               SELECT 1 FROM appointment a JOIN workshop w ON w.id=a.shop_id
               WHERE a.id=r.appointment_id AND w.manager_id<>r.reviewer_id));
    CREATE TABLE archive_workshop_legacy.reports AS
        SELECT * FROM review_report WHERE review_id IN (SELECT id FROM archive_workshop_legacy.reviews);
    DELETE FROM review WHERE id IN (SELECT id FROM archive_workshop_legacy.reviews);

    DROP VIEW v_shop_rating;
    DROP TRIGGER trg_review_guard ON review;
    ALTER TYPE review_target RENAME TO review_target_old;
    CREATE TYPE review_target AS ENUM ('SHOP', 'CUSTOMER');
    ALTER TABLE review ALTER COLUMN target_type TYPE review_target
        USING target_type::text::review_target;
    DROP TYPE review_target_old;
    DROP TABLE workshop_mechanic, workshop_service;
    DROP TABLE service_category;
    ALTER TABLE appointment DROP COLUMN mechanic_id, DROP COLUMN services;
CREATE OR REPLACE FUNCTION fn_guard_review() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    a          appointment%ROWTYPE;
    v_manager  BIGINT;
BEGIN
    SELECT * INTO a FROM appointment WHERE id = NEW.appointment_id;

    IF a.status <> 'ATTENDED' THEN
        RAISE EXCEPTION 'reviews are allowed only for attended appointments' USING ERRCODE = 'CR010';
    END IF;

    IF NEW.target_type = 'SHOP' THEN
        IF NEW.reviewer_id <> a.customer_id THEN
            RAISE EXCEPTION 'only the customer of the appointment can review the shop'
                  USING ERRCODE = 'CR010';
        END IF;
    ELSE
        SELECT manager_id INTO v_manager FROM workshop WHERE id = a.shop_id;
        IF NEW.reviewer_id <> v_manager THEN
            RAISE EXCEPTION 'only the manager of the shop can review the customer'
                  USING ERRCODE = 'CR010';
        END IF;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER trg_review_guard
    BEFORE INSERT OR UPDATE OF appointment_id, reviewer_id, target_type ON review
    FOR EACH ROW EXECUTE FUNCTION fn_guard_review();
CREATE VIEW v_shop_rating AS
SELECT a.shop_id,
       round(avg(r.rating), 2) AS avg_rating,
       count(*)                AS rating_count
  FROM review r JOIN appointment a ON a.id = r.appointment_id
 WHERE r.target_type = 'SHOP' AND NOT r.is_hidden
 GROUP BY a.shop_id;
    """)


def downgrade():
    raise RuntimeError("Restore a pre-upgrade backup to return to the previous release.")
