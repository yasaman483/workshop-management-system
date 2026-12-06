CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TYPE user_role          AS ENUM ('CUSTOMER', 'SHOP_MANAGER', 'ADMIN');
CREATE TYPE appointment_status AS ENUM ('BOOKED', 'ATTENDED', 'CANCELLED', 'NO_SHOW');
CREATE TYPE slot_status        AS ENUM ('OPEN', 'BLOCKED');
CREATE TYPE review_target      AS ENUM ('SHOP', 'CUSTOMER');
CREATE TYPE report_status      AS ENUM ('PENDING', 'UPHELD', 'DISMISSED');
CREATE TYPE notification_type  AS ENUM ('APPOINTMENT_BOOKED', 'APPOINTMENT_RESCHEDULED',
                                        'APPOINTMENT_CANCELLED', 'APPOINTMENT_STATUS_CHANGED',
                                        'APPOINTMENT_REMINDER', 'SYSTEM');
CREATE TYPE sms_status         AS ENUM ('PENDING', 'SENT', 'FAILED');
CREATE TYPE vehicle_type       AS ENUM ('CAR', 'SUV', 'PICKUP', 'VAN', 'MOTORCYCLE', 'TRUCK');

CREATE FUNCTION fn_set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;

CREATE FUNCTION iran_weekday(p_date date) RETURNS smallint
LANGUAGE sql IMMUTABLE AS $$
    SELECT ((EXTRACT(DOW FROM p_date)::int + 1) % 7)::smallint
$$;

CREATE FUNCTION haversine_km(lat1 double precision, lon1 double precision,
                             lat2 double precision, lon2 double precision)
RETURNS double precision LANGUAGE sql IMMUTABLE PARALLEL SAFE AS $$
    SELECT 2 * 6371.0088 * asin(LEAST(1.0, sqrt(
             power(sin(radians(lat2 - lat1) / 2), 2) +
             cos(radians(lat1)) * cos(radians(lat2)) * power(sin(radians(lon2 - lon1) / 2), 2)
           )))
$$;

CREATE TABLE province (
    id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE city (
    id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    province_id  INT NOT NULL REFERENCES province(id),
    name         VARCHAR(60) NOT NULL,
    CONSTRAINT uq_city_province_name UNIQUE (province_id, name)
);

CREATE TABLE user_account (
    id                  BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    first_name          VARCHAR(60)  NOT NULL,
    last_name           VARCHAR(60)  NOT NULL,
    phone               VARCHAR(11)  NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    role                user_role    NOT NULL DEFAULT 'CUSTOMER',
    is_active           BOOLEAN      NOT NULL DEFAULT TRUE,
    failed_login_count  SMALLINT     NOT NULL DEFAULT 0,
    locked_until        TIMESTAMPTZ,
    last_login_at       TIMESTAMPTZ,
    created_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ  NOT NULL DEFAULT now(),
    CONSTRAINT uq_user_phone        UNIQUE (phone),
    CONSTRAINT ck_user_phone_format CHECK (phone ~ '^09[0-9]{9}$'),
    CONSTRAINT ck_user_names        CHECK (btrim(first_name) <> '' AND btrim(last_name) <> '')
);

CREATE TABLE specialty (
    id         INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       VARCHAR(80) NOT NULL UNIQUE,
    is_active  BOOLEAN NOT NULL DEFAULT TRUE
);


CREATE TABLE workshop (
    id                    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    manager_id            BIGINT        NOT NULL REFERENCES user_account(id),
    name                  VARCHAR(150)  NOT NULL,
    phone                 VARCHAR(11)   NOT NULL,
    city_id               INT           NOT NULL REFERENCES city(id),
    address               TEXT          NOT NULL,
    latitude              NUMERIC(9,6)  NOT NULL,
    longitude             NUMERIC(9,6)  NOT NULL,
    description           TEXT,
    change_deadline_hours SMALLINT      NOT NULL DEFAULT 12,
    is_active             BOOLEAN       NOT NULL DEFAULT TRUE,
    deactivated_at        TIMESTAMPTZ,
    deactivation_reason   TEXT,
    created_at            TIMESTAMPTZ   NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CONSTRAINT ck_shop_lat      CHECK (latitude  BETWEEN -90  AND 90),
    CONSTRAINT ck_shop_lng      CHECK (longitude BETWEEN -180 AND 180),
    CONSTRAINT ck_shop_phone    CHECK (phone ~ '^0[0-9]{10}$'),
    CONSTRAINT ck_shop_deadline CHECK (change_deadline_hours >= 0),
    CONSTRAINT ck_shop_deactivation CHECK (is_active OR deactivated_at IS NOT NULL),
    CONSTRAINT ck_shop_name     CHECK (btrim(name) <> '')
);

CREATE TABLE workshop_image (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id     BIGINT NOT NULL REFERENCES workshop(id) ON DELETE CASCADE,
    file_path   VARCHAR(500) NOT NULL,
    is_cover    BOOLEAN NOT NULL DEFAULT FALSE,
    sort_order  SMALLINT NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE workshop_specialty (
    shop_id       BIGINT NOT NULL REFERENCES workshop(id) ON DELETE CASCADE,
    specialty_id  INT    NOT NULL REFERENCES specialty(id),
    PRIMARY KEY (shop_id, specialty_id)
);


CREATE TABLE workshop_working_day (
    shop_id     BIGINT   NOT NULL REFERENCES workshop(id) ON DELETE CASCADE,
    weekday     SMALLINT NOT NULL,
    open_time   TIME     NOT NULL,
    close_time  TIME     NOT NULL,
    PRIMARY KEY (shop_id, weekday),
    CONSTRAINT ck_working_weekday CHECK (weekday BETWEEN 0 AND 6),
    CONSTRAINT ck_working_hours   CHECK (close_time > open_time)
);


CREATE TABLE workshop_slot_template (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id     BIGINT   NOT NULL REFERENCES workshop(id) ON DELETE CASCADE,
    weekday     SMALLINT NOT NULL,
    start_time  TIME     NOT NULL,
    end_time    TIME     NOT NULL,
    capacity    SMALLINT NOT NULL,
    is_active   BOOLEAN  NOT NULL DEFAULT TRUE,
    CONSTRAINT fk_template_working_day FOREIGN KEY (shop_id, weekday)
        REFERENCES workshop_working_day (shop_id, weekday),
    CONSTRAINT ck_template_4h       CHECK (end_time - start_time = INTERVAL '4 hours'),
    CONSTRAINT ck_template_capacity CHECK (capacity > 0),
    CONSTRAINT ex_template_no_overlap EXCLUDE USING gist (
        shop_id WITH =,
        weekday WITH =,
        tsrange(DATE '2000-01-01' + start_time, DATE '2000-01-01' + end_time) WITH &&
    ) WHERE (is_active)
);

CREATE FUNCTION fn_guard_slot_template() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM 1 FROM workshop_working_day w
     WHERE w.shop_id = NEW.shop_id AND w.weekday = NEW.weekday
       AND NEW.start_time >= w.open_time AND NEW.end_time <= w.close_time;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'slot template is outside the working hours of the shop'
              USING ERRCODE = 'CR020';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER trg_slot_template_guard
    BEFORE INSERT OR UPDATE OF shop_id, weekday, start_time, end_time ON workshop_slot_template
    FOR EACH ROW EXECUTE FUNCTION fn_guard_slot_template();

CREATE TABLE workshop_holiday (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id       BIGINT NOT NULL REFERENCES workshop(id) ON DELETE CASCADE,
    holiday_date  DATE   NOT NULL,
    reason        VARCHAR(200),
    CONSTRAINT uq_holiday UNIQUE (shop_id, holiday_date)
);


CREATE TABLE time_slot (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    shop_id         BIGINT      NOT NULL REFERENCES workshop(id),
    template_id     BIGINT      REFERENCES workshop_slot_template(id) ON DELETE SET NULL,
    slot_date       DATE        NOT NULL,
    start_time      TIME        NOT NULL,
    end_time        TIME        NOT NULL,
    capacity        SMALLINT    NOT NULL,
    status          slot_status NOT NULL DEFAULT 'OPEN',
    blocked_reason  VARCHAR(200),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_slot_id_shop     UNIQUE (id, shop_id),
    CONSTRAINT uq_slot_shop_start  UNIQUE (shop_id, slot_date, start_time),
    CONSTRAINT ck_slot_4h          CHECK (end_time - start_time = INTERVAL '4 hours'),
    CONSTRAINT ck_slot_capacity    CHECK (capacity > 0),
    CONSTRAINT ck_slot_blocked_reason CHECK (status = 'BLOCKED' OR blocked_reason IS NULL),
    CONSTRAINT ex_slot_no_overlap  EXCLUDE USING gist (
        shop_id WITH =,
        tsrange(slot_date + start_time, slot_date + end_time) WITH &&
    )
);
CREATE INDEX idx_slot_date ON time_slot (slot_date, shop_id) WHERE status = 'OPEN';

CREATE FUNCTION fn_generate_time_slots(p_shop_id BIGINT, p_from DATE, p_to DATE)
RETURNS INT LANGUAGE plpgsql AS $$
DECLARE v_count INT;
BEGIN
    INSERT INTO time_slot (shop_id, template_id, slot_date, start_time, end_time,
                           capacity, status, blocked_reason)
    SELECT t.shop_id, t.id, d::date, t.start_time, t.end_time, t.capacity,
           CASE WHEN h.id IS NULL THEN 'OPEN'::slot_status ELSE 'BLOCKED'::slot_status END,
           CASE WHEN h.id IS NULL THEN NULL ELSE 'HOLIDAY' END
      FROM generate_series(p_from, p_to, INTERVAL '1 day') AS d
      JOIN workshop_slot_template t
        ON t.shop_id = p_shop_id AND t.is_active AND t.weekday = iran_weekday(d::date)
      LEFT JOIN workshop_holiday h
        ON h.shop_id = t.shop_id AND h.holiday_date = d::date
    ON CONFLICT DO NOTHING;
    GET DIAGNOSTICS v_count = ROW_COUNT;
    RETURN v_count;
END $$;

CREATE TABLE vehicle_brand (
    id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name  VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE vehicle_model (
    id            INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    brand_id      INT NOT NULL REFERENCES vehicle_brand(id),
    name          VARCHAR(80) NOT NULL,
    vehicle_type  vehicle_type NOT NULL,
    CONSTRAINT uq_model_brand_name UNIQUE (brand_id, name)
);

CREATE TABLE vehicle (
    id            BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id      BIGINT NOT NULL REFERENCES user_account(id),
    model_id      INT    NOT NULL REFERENCES vehicle_model(id),
    plate_left    VARCHAR(2) NOT NULL,
    plate_letter  VARCHAR(3) NOT NULL,
    plate_serial  VARCHAR(3) NOT NULL,
    plate_region  VARCHAR(2) NOT NULL,
    plate_number  TEXT GENERATED ALWAYS AS
                  (plate_left || plate_letter || plate_serial || '-' || plate_region) STORED,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at    TIMESTAMPTZ,
    CONSTRAINT uq_vehicle_id_owner UNIQUE (id, owner_id),
    CONSTRAINT ck_plate_left   CHECK (plate_left   ~ '^[0-9]{2}$'),
    CONSTRAINT ck_plate_serial CHECK (plate_serial ~ '^[0-9]{3}$'),
    CONSTRAINT ck_plate_region CHECK (plate_region ~ '^[0-9]{2}$'),
    CONSTRAINT ck_plate_letter CHECK (plate_letter IN
        ('الف','ب','پ','ت','ث','ج','چ','د','ز','س','ش','ص','ط','ع','ف','ق','ک','گ','ل','م','ن','و','ه','ی'))
);

CREATE UNIQUE INDEX uq_vehicle_plate_active ON vehicle (plate_number) WHERE deleted_at IS NULL;
CREATE INDEX idx_vehicle_owner ON vehicle (owner_id) WHERE deleted_at IS NULL;


CREATE TABLE appointment (
    id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id          BIGINT NOT NULL REFERENCES user_account(id),
    vehicle_id           BIGINT NOT NULL,
    shop_id              BIGINT NOT NULL REFERENCES workshop(id),
    slot_id              BIGINT NOT NULL,
    status               appointment_status NOT NULL DEFAULT 'BOOKED',
    customer_note        TEXT,
    shop_note            TEXT,
    status_changed_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    cancelled_at         TIMESTAMPTZ,
    cancelled_by         BIGINT REFERENCES user_account(id),
    cancel_reason        TEXT,
    reminder_sent_at     TIMESTAMPTZ,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT fk_appt_vehicle_owner FOREIGN KEY (vehicle_id, customer_id)
        REFERENCES vehicle (id, owner_id),
    CONSTRAINT fk_appt_slot_shop FOREIGN KEY (slot_id, shop_id)
        REFERENCES time_slot (id, shop_id),
    CONSTRAINT ck_appt_cancel_consistency
        CHECK ((status = 'CANCELLED') = (cancelled_at IS NOT NULL))
);

CREATE UNIQUE INDEX uq_appt_one_active_per_vehicle ON appointment (vehicle_id) WHERE status = 'BOOKED';
CREATE INDEX idx_appt_slot_booked     ON appointment (slot_id) WHERE status = 'BOOKED';
CREATE INDEX idx_appt_shop_slot       ON appointment (shop_id, slot_id);
CREATE INDEX idx_appt_customer        ON appointment (customer_id, created_at DESC);
CREATE INDEX idx_appt_vehicle         ON appointment (vehicle_id, created_at DESC);
CREATE INDEX idx_appt_reminder_due    ON appointment (slot_id) WHERE status = 'BOOKED' AND reminder_sent_at IS NULL;


CREATE FUNCTION fn_guard_slot_capacity() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    v_slot   time_slot%ROWTYPE;
    v_booked INT;
BEGIN
    IF NEW.status <> 'BOOKED' THEN
        RETURN NEW;
    END IF;
    IF TG_OP = 'UPDATE' AND OLD.status = 'BOOKED' AND OLD.slot_id = NEW.slot_id THEN
        RETURN NEW;
    END IF;

    SELECT * INTO v_slot FROM time_slot WHERE id = NEW.slot_id FOR UPDATE;

    IF v_slot.status <> 'OPEN' THEN
        RAISE EXCEPTION 'time slot % is blocked', NEW.slot_id USING ERRCODE = 'CR002';
    END IF;
    IF (v_slot.slot_date + v_slot.start_time) <= (clock_timestamp() AT TIME ZONE 'Asia/Tehran') THEN
        RAISE EXCEPTION 'time slot % has already started', NEW.slot_id USING ERRCODE = 'CR003';
    END IF;

    SELECT count(*) INTO v_booked
      FROM appointment
     WHERE slot_id = NEW.slot_id AND status = 'BOOKED' AND id <> NEW.id;

    IF v_booked >= v_slot.capacity THEN
        RAISE EXCEPTION 'time slot % is full (capacity %)', NEW.slot_id, v_slot.capacity
              USING ERRCODE = 'CR001';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER trg_appointment_capacity
    BEFORE INSERT OR UPDATE OF slot_id, status ON appointment
    FOR EACH ROW EXECUTE FUNCTION fn_guard_slot_capacity();

CREATE FUNCTION fn_guard_capacity_reduction() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    v_booked INT;
BEGIN
    -- UPDATE already holds the slot row lock used by booking inserts.
    SELECT count(*) INTO v_booked
      FROM appointment
     WHERE slot_id = OLD.id AND status = 'BOOKED';

    IF NEW.capacity < v_booked THEN
        RAISE EXCEPTION 'time slot % has % bookings; capacity cannot be reduced to %',
            OLD.id, v_booked, NEW.capacity USING ERRCODE = 'CR004';
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER trg_slot_capacity_reduction
    BEFORE UPDATE OF capacity ON time_slot
    FOR EACH ROW
    WHEN (NEW.capacity > 0 AND NEW.capacity < OLD.capacity)
    EXECUTE FUNCTION fn_guard_capacity_reduction();


CREATE TABLE review (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    appointment_id  BIGINT NOT NULL REFERENCES appointment(id),
    reviewer_id     BIGINT NOT NULL REFERENCES user_account(id),
    target_type     review_target NOT NULL,
    rating          SMALLINT NOT NULL,
    comment         TEXT,
    is_hidden       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_review_once UNIQUE (appointment_id, reviewer_id, target_type),
    CONSTRAINT ck_review_rating CHECK (rating BETWEEN 1 AND 5)
);
CREATE INDEX idx_review_appointment ON review (appointment_id, target_type) WHERE NOT is_hidden;

CREATE FUNCTION fn_guard_review() RETURNS trigger LANGUAGE plpgsql AS $$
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

CREATE TABLE review_report (
    id               BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    review_id        BIGINT NOT NULL REFERENCES review(id) ON DELETE CASCADE,
    reporter_id      BIGINT NOT NULL REFERENCES user_account(id),
    reason           TEXT   NOT NULL,
    status           report_status NOT NULL DEFAULT 'PENDING',
    resolved_by      BIGINT REFERENCES user_account(id),
    resolved_at      TIMESTAMPTZ,
    resolution_note  TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_report_once UNIQUE (review_id, reporter_id),
    CONSTRAINT ck_report_resolution CHECK (
        (status = 'PENDING' AND resolved_at IS NULL AND resolved_by IS NULL) OR
        (status <> 'PENDING' AND resolved_at IS NOT NULL AND resolved_by IS NOT NULL))
);
CREATE INDEX idx_report_pending ON review_report (created_at) WHERE status = 'PENDING';


CREATE FUNCTION fn_hide_review_on_upheld() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status = 'UPHELD' AND OLD.status IS DISTINCT FROM 'UPHELD' THEN
        UPDATE review SET is_hidden = TRUE WHERE id = NEW.review_id;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER trg_report_hide_review
    AFTER UPDATE OF status ON review_report
    FOR EACH ROW EXECUTE FUNCTION fn_hide_review_on_upheld();


CREATE TABLE notification (
    id              BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         BIGINT NOT NULL REFERENCES user_account(id),
    appointment_id  BIGINT REFERENCES appointment(id),
    type            notification_type NOT NULL,
    title           VARCHAR(150) NOT NULL,
    body            TEXT NOT NULL,
    is_read         BOOLEAN NOT NULL DEFAULT FALSE,
    read_at         TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_notification_read CHECK (is_read = (read_at IS NOT NULL))
);
CREATE INDEX idx_notification_user   ON notification (user_id, created_at DESC);
CREATE INDEX idx_notification_unread ON notification (user_id) WHERE NOT is_read;

CREATE TABLE sms_log (
    id                   BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    notification_id      BIGINT REFERENCES notification(id) ON DELETE SET NULL,
    user_id              BIGINT REFERENCES user_account(id),
    phone                VARCHAR(11) NOT NULL,
    message              TEXT NOT NULL,
    status               sms_status NOT NULL DEFAULT 'PENDING',
    attempt_count        SMALLINT NOT NULL DEFAULT 0,
    next_attempt_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_error           TEXT,
    provider_message_id  VARCHAR(100),
    sent_at              TIMESTAMPTZ,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_sms_phone CHECK (phone ~ '^09[0-9]{9}$'),
    CONSTRAINT ck_sms_sent  CHECK ((status = 'SENT') = (sent_at IS NOT NULL))
);
CREATE INDEX idx_sms_queue ON sms_log (next_attempt_at) WHERE status = 'PENDING';

CREATE TABLE audit_log (
    id             BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    actor_user_id  BIGINT REFERENCES user_account(id) ON DELETE SET NULL,
    action         VARCHAR(50) NOT NULL,
    entity_type    VARCHAR(50) NOT NULL,
    entity_id      BIGINT NOT NULL,
    old_data       JSONB,
    new_data       JSONB,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_audit_entity  ON audit_log (entity_type, entity_id, created_at DESC);
CREATE INDEX idx_audit_created ON audit_log (created_at DESC);

CREATE FUNCTION fn_audit_appointment() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    v_actor  BIGINT := NULLIF(current_setting('app.current_user_id', true), '')::BIGINT;
    v_action TEXT;
BEGIN
    IF TG_OP = 'INSERT' THEN
        INSERT INTO audit_log (actor_user_id, action, entity_type, entity_id, new_data)
        VALUES (v_actor, 'APPOINTMENT_CREATED', 'appointment', NEW.id, to_jsonb(NEW));
    ELSE
        v_action := CASE
            WHEN NEW.status = 'CANCELLED' AND OLD.status <> 'CANCELLED' THEN 'APPOINTMENT_CANCELLED'
            WHEN NEW.slot_id <> OLD.slot_id                              THEN 'APPOINTMENT_RESCHEDULED'
            WHEN NEW.status <> OLD.status                                THEN 'APPOINTMENT_STATUS_CHANGED'
            ELSE 'APPOINTMENT_UPDATED' END;
        INSERT INTO audit_log (actor_user_id, action, entity_type, entity_id, old_data, new_data)
        VALUES (v_actor, v_action, 'appointment', NEW.id, to_jsonb(OLD), to_jsonb(NEW));
    END IF;
    RETURN NULL;
END $$;

CREATE TRIGGER trg_appointment_audit
    AFTER INSERT OR UPDATE ON appointment
    FOR EACH ROW EXECUTE FUNCTION fn_audit_appointment();

CREATE TRIGGER trg_user_updated_at        BEFORE UPDATE ON user_account FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_shop_updated_at        BEFORE UPDATE ON workshop  FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_vehicle_updated_at     BEFORE UPDATE ON vehicle      FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_appointment_updated_at BEFORE UPDATE ON appointment  FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();
CREATE TRIGGER trg_review_updated_at      BEFORE UPDATE ON review       FOR EACH ROW EXECUTE FUNCTION fn_set_updated_at();

CREATE INDEX idx_shop_city      ON workshop (city_id) WHERE is_active;
CREATE INDEX idx_shop_geo       ON workshop (latitude, longitude) WHERE is_active;  -- Bounding Box
CREATE INDEX idx_shop_name_trgm ON workshop USING gin (name gin_trgm_ops);
CREATE INDEX idx_shop_manager   ON workshop (manager_id);
CREATE INDEX idx_workshop_specialty_rev ON workshop_specialty (specialty_id, shop_id);
CREATE UNIQUE INDEX uq_shop_cover_image ON workshop_image (shop_id) WHERE is_cover;

CREATE VIEW v_slot_availability AS
SELECT s.id AS slot_id, s.shop_id, s.slot_date, s.start_time, s.end_time,
       s.capacity, s.status,
       b.booked AS booked_count,
       GREATEST(s.capacity - b.booked, 0) AS remaining_capacity
  FROM time_slot s
 CROSS JOIN LATERAL (SELECT count(*)::int AS booked
                       FROM appointment a
                      WHERE a.slot_id = s.id AND a.status = 'BOOKED') b;

CREATE VIEW v_shop_rating AS
SELECT a.shop_id,
       round(avg(r.rating), 2) AS avg_rating,
       count(*)                AS rating_count
  FROM review r JOIN appointment a ON a.id = r.appointment_id
 WHERE r.target_type = 'SHOP' AND NOT r.is_hidden
 GROUP BY a.shop_id;

CREATE VIEW v_vehicle_appointment_history AS
SELECT a.vehicle_id, a.id AS appointment_id, a.status,
       sh.id AS shop_id, sh.name AS shop_name,
       s.slot_date, s.start_time, s.end_time,
       a.shop_note
  FROM appointment a
  JOIN time_slot   s  ON s.id  = a.slot_id
  JOIN workshop sh ON sh.id = a.shop_id;

COMMENT ON TABLE workshop_working_day IS NULL;
COMMENT ON COLUMN workshop.name IS NULL;
select * from information_schema.tables;
