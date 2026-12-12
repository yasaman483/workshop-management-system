import httpx
import pytest
from pydantic import SecretStr

from app.core.config import settings
from app.modules.notifications.smsir import SMSSendError, send_sms


@pytest.fixture(autouse=True)
def sms_credentials(monkeypatch):
    monkeypatch.setattr(settings, "SMSIR_API_KEY", SecretStr("test-key"))
    monkeypatch.setattr(settings, "SMSIR_LINE_NUMBER", "300000000000")


def test_smsir_request_and_success():
    def handler(request):
        import json

        assert request.url.path == "/v1/send/bulk"
        assert request.headers["X-API-KEY"] == "test-key"
        assert json.loads(request.content) == {
            "lineNumber": 300000000000,
            "messageText": "تأیید نوبت",
            "mobiles": ["09121111111"],
            "sendDateTime": None,
        }
        return httpx.Response(
            200,
            json={"status": 1, "data": {"messageIds": [12345]}},
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert send_sms(
            "09121111111", "تأیید نوبت", client=client
        ) == "12345"


@pytest.mark.parametrize("message_id", [0, None])
def test_rejected_recipient_is_not_success(message_id):
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            200,
            json={"status": 1, "data": {"messageIds": [message_id]}},
        )
    )
    with httpx.Client(transport=transport) as client:
        with pytest.raises(SMSSendError) as error:
            send_sms("09121111111", "متن", client=client)

    assert error.value.code == "recipient_rejected"
    assert error.value.retryable is False


@pytest.mark.parametrize(
    ("exception_type", "retryable"),
    [
        (httpx.ConnectTimeout, True),
        (httpx.ReadTimeout, False),
    ],
)
def test_timeout_classification(exception_type, retryable):
    def handler(request):
        raise exception_type("test", request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(SMSSendError) as error:
            send_sms("09121111111", "متن", client=client)

    assert error.value.retryable is retryable


def test_rate_limit_can_be_retried():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(429)
    )
    with httpx.Client(transport=transport) as client:
        with pytest.raises(SMSSendError) as error:
            send_sms("09121111111", "متن", client=client)

    assert error.value.code == "rate_limited"
    assert error.value.retryable is True

def test_provider_error_code_is_preserved():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(
            400,
            json={"status": 106, "message": "Rejected"},
        )
    )
    with httpx.Client(transport=transport) as client:
        with pytest.raises(SMSSendError) as error:
            send_sms("09121111111", "متن", client=client)

    assert error.value.code == "http_400_provider_106"
    assert error.value.retryable is False