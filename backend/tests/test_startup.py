from fastapi.testclient import TestClient


def test_startup_ensures_the_fixed_admin(monkeypatch):
    import app.main as main

    calls = []
    monkeypatch.setattr(
        main, "ensure_fixed_admin", lambda *args, **kwargs: calls.append(args)
    )

    with TestClient(main.app, base_url="https://testserver"):
        pass

    assert len(calls) == 1