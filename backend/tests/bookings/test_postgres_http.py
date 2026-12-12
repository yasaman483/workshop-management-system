"""Real TCP HTTP -> authentication -> service -> production PostgreSQL schema."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from threading import Barrier, Event
from time import monotonic
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.security import hash_password


pytestmark = pytest.mark.skipif(
    not os.getenv("POSTGRES_TEST_SERVER_URL"),
    reason="PostgreSQL test server is not configured",
)


@pytest.fixture
def postgres_http(postgres_booking_context, monkeypatch, tmp_path, request):
    context = postgres_booking_context
    engine = context["engine"]
    backend_dir = Path(__file__).resolve().parents[2]
    database_url = engine.url.render_as_string(hide_password=False)
    monkeypatch.setenv("DATABASE_URL", database_url)
    config = Config(str(backend_dir / "alembic.ini"))
    config.set_main_option("script_location", str(backend_dir / "alembic"))
    # This also verifies a clean init schema can run the complete migration chain.
    command.upgrade(config, "head")
    with engine.begin() as connection:
        connection.execute(text("UPDATE user_account SET password_hash = :hash"), {
            "hash": hash_password("BookingTest123"),
        })
        dates = connection.execute(text("""
            SELECT min(slot_date), max(slot_date) FROM time_slot
        """)).one()
    context["dates"] = {"from_date": dates[0].isoformat(), "to_date": dates[1].isoformat()}
    trace = []
    with socket.socket() as listener, (tmp_path / "uvicorn.log").open("w+") as server_log:
        listener.bind(("127.0.0.1", 0))
        listener.listen()
        base_url = f"http://127.0.0.1:{listener.getsockname()[1]}"
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--fd", str(listener.fileno()),
             "--no-access-log"],
            cwd=backend_dir, env={**os.environ, "DATABASE_URL": database_url},
            pass_fds=(listener.fileno(),), stdout=server_log, stderr=subprocess.STDOUT,
        )
        try:
            with httpx.Client(base_url=base_url, timeout=10) as client:
                deadline = monotonic() + 15
                while True:
                    if process.poll() is not None:
                        server_log.seek(0)
                        pytest.fail(f"Test server exited: {server_log.read()}")
                    try:
                        if client.get("/health").status_code == 200:
                            break
                    except httpx.TransportError:
                        pass
                    if monotonic() >= deadline:
                        pytest.fail("Timed out waiting for isolated HTTP test server")
                    Event().wait(0.05)

                def send(method, path, **kwargs):
                    response = client.request(method, path, **kwargs)
                    # Tokens, passwords and cookies never enter the evidence file.
                    body = response.json() if response.content else None
                    if path == "/auth/login":
                        body = {"token_received": "access_token" in (body or {})}
                    trace.append({
                        "method": method, "path": path,
                        "status": response.status_code, "response": body,
                    })
                    return response

                context.update({"client": client, "send": send, "base_url": base_url})
                yield context
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            evidence_dir = os.getenv("BOOKING_EVIDENCE_DIR")
            if evidence_dir:
                destination = Path(evidence_dir)
                destination.mkdir(parents=True, exist_ok=True)
                name = request.node.name.replace("[", "-").replace("]", "")
                (destination / f"{name}.json").write_text(json.dumps({
                    "test": request.node.name,
                    "transport": "TCP HTTP to isolated uvicorn server",
                    "database": "temporary PostgreSQL with init SQL and all migrations",
                    "trace": trace,
                }, ensure_ascii=False, indent=2), encoding="utf-8")


def _login(context, phone="09121111111"):
    response = context["send"]("POST", "/auth/login", json={
        "phone": phone, "password": "BookingTest123",
    })
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _availability(context):
    response = context["send"](
        "GET", f"/workshops/{context['shop_id']}/availability", params=context["dates"],
    )
    assert response.status_code == 200, response.text
    assert all("booked_count" not in slot and "capacity" not in slot for slot in response.json())
    return {row["slot_id"]: row["availability"] for row in response.json()}


def test_postgres_http_booking_lifecycle(postgres_http):
    context = postgres_http
    send = context["send"]
    headers = _login(context)
    first, second = context["slot_ids"]
    assert _availability(context) == {first: "OPEN", second: "OPEN"}
    created = send("POST", "/appointments", headers=headers, json={
        "vehicle_id": context["vehicle_ids"][0], "slot_id": first,
        "customer_note": "HTTP integration test",
    })
    assert created.status_code == 201, created.text
    appointment_id = created.json()["id"]
    assert _availability(context) == {first: "FULL", second: "OPEN"}
    listed = send("GET", "/appointments", headers=headers)
    assert listed.status_code == 200 and [row["id"] for row in listed.json()] == [appointment_id]
    assert send("GET", f"/appointments/{appointment_id}", headers=headers).status_code == 200
    history = send("GET", f"/vehicles/{context['vehicle_ids'][0]}/appointment-history", headers=headers)
    assert history.status_code == 200 and history.json()[0]["appointment_id"] == appointment_id
    moved = send("POST", f"/appointments/{appointment_id}/reschedule", headers=headers,
                 json={"new_slot_id": second})
    assert moved.status_code == 200 and moved.json()["slot_id"] == second
    assert _availability(context) == {first: "OPEN", second: "FULL"}
    cancelled = send("POST", f"/appointments/{appointment_id}/cancel", headers=headers,
                     json={"cancel_reason": "HTTP test completed"})
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "CANCELLED"
    assert send("POST", f"/appointments/{appointment_id}/cancel", headers=headers, json={}).status_code == 409
    assert _availability(context) == {first: "OPEN", second: "OPEN"}
    rebooked = send("POST", "/appointments", headers=headers, json={
        "vehicle_id": context["vehicle_ids"][1], "slot_id": second,
    })
    assert rebooked.status_code == 201
    with context["engine"].connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM appointment")) == 2
        assert connection.execute(text("SELECT action FROM audit_log ORDER BY id")).scalars().all() == [
            "APPOINTMENT_CREATED", "APPOINTMENT_RESCHEDULED",
            "APPOINTMENT_CANCELLED", "APPOINTMENT_CREATED",
        ]


def test_postgres_http_access_and_conflicts(postgres_http):
    context = postgres_http
    send = context["send"]
    payload = {"vehicle_id": context["vehicle_ids"][0], "slot_id": context["slot_ids"][0]}
    assert send("POST", "/appointments", json=payload).status_code == 401
    manager = _login(context, "09122222222")
    assert send("POST", "/appointments", headers=manager, json=payload).status_code == 403
    owner = _login(context)
    assert send("POST", "/auth/register", json={
        "first_name": "Other", "last_name": "Customer", "phone": "09123333333",
        "password": "BookingTest123",
    }).status_code == 201
    other = _login(context, "09123333333")
    assert send("POST", "/appointments", headers=other, json=payload).status_code == 404
    created = send("POST", "/appointments", headers=owner, json=payload)
    assert created.status_code == 201, created.text
    appointment_id = created.json()["id"]
    assert send("GET", f"/appointments/{appointment_id}", headers=other).status_code == 404
    assert send("POST", f"/appointments/{appointment_id}/cancel", headers=other, json={}).status_code == 404
    assert send("POST", f"/appointments/{appointment_id}/reschedule", headers=other,
                json={"new_slot_id": context["slot_ids"][1]}).status_code == 404
    assert send("POST", "/appointments", headers=owner, json={
        **payload, "slot_id": context["slot_ids"][1],
    }).status_code == 409
    assert send("POST", "/appointments", headers=owner, json={
        **payload, "vehicle_id": context["vehicle_ids"][1],
    }).status_code == 409
    assert send("POST", "/appointments", headers=owner, json={"vehicle_id": 0}).status_code == 422


@pytest.mark.parametrize("conflict", ["capacity", "vehicle"])
def test_postgres_http_concurrent_reservations(postgres_http, conflict):
    context = postgres_http
    headers = _login(context)
    barrier = Barrier(2, timeout=5)
    payloads = [
        {"vehicle_id": context["vehicle_ids"][0], "slot_id": context["slot_ids"][0]},
        {"vehicle_id": context["vehicle_ids"][1 if conflict == "capacity" else 0],
         "slot_id": context["slot_ids"][0 if conflict == "capacity" else 1]},
    ]

    def book(payload):
        barrier.wait()
        with httpx.Client(base_url=context["base_url"], timeout=10) as client:
            response = client.post("/appointments", headers=headers, json=payload)
            return {"method": "POST", "path": "/appointments", "status": response.status_code,
                    "response": response.json()}

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(book, payloads))
    # Concurrent requests use independent clients; append redacted evidence here.
    evidence_path = os.getenv("BOOKING_EVIDENCE_DIR")
    if evidence_path:
        Path(evidence_path).mkdir(parents=True, exist_ok=True)
        Path(evidence_path, f"http-concurrent-{conflict}.json").write_text(
            json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8",
        )
    assert sorted(result["status"] for result in results) == [201, 409], results
    with context["engine"].connect() as connection:
        assert connection.scalar(text("SELECT count(*) FROM appointment WHERE status = 'BOOKED'")) == 1
        assert connection.scalar(text("SELECT count(*) FROM audit_log")) == 1
