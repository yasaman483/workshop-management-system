import re

import httpx

from app.core.config import settings


class SMSSendError(Exception):
    def __init__(self, code: str, *, retryable: bool = False):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


def send_sms(
    phone: str,
    message: str,
    *,
    client: httpx.Client | None = None,
) -> str:
    api_key = settings.SMSIR_API_KEY.get_secret_value()
    line_number = settings.SMSIR_LINE_NUMBER.strip()

    if not api_key or not line_number.isdigit():
        raise SMSSendError("configuration_missing")

    if not re.fullmatch(r"09[0-9]{9}", phone):
        raise SMSSendError("invalid_phone")

    if client is None:
        with httpx.Client(timeout=10.0) as owned_client:
            return send_sms(phone, message, client=owned_client)

    try:
        response = client.post(
            "https://api.sms.ir/v1/send/bulk",
            headers={
                "X-API-KEY": api_key,
                "Accept": "application/json",
            },
            json={
                "lineNumber": int(line_number),
                "messageText": message,
                "mobiles": [phone],
                "sendDateTime": None,
            },
        )
    except (
        httpx.ConnectError,
        httpx.ConnectTimeout,
        httpx.PoolTimeout,
    ) as exc:
        raise SMSSendError(
            "connection_unavailable",
            retryable=True,
        ) from exc
    except httpx.RequestError as exc:
        # The request may have reached the provider.
        raise SMSSendError("delivery_unknown") from exc

    if response.status_code == 429:
        raise SMSSendError("rate_limited", retryable=True)

    if response.status_code >= 500:
        raise SMSSendError("delivery_unknown")

    if response.status_code != 200:
        code = f"http_{response.status_code}"

        try:
            error_payload = response.json()
        except ValueError:
            error_payload = None

        if isinstance(error_payload, dict):
            provider_status = error_payload.get("status")
            if (
                isinstance(provider_status, int)
                and not isinstance(provider_status, bool)
            ):
                code += f"_provider_{provider_status}"

        raise SMSSendError(code)

    try:
        payload = response.json()
        if payload["status"] != 1:
            raise SMSSendError("provider_rejected")

        message_ids = payload["data"]["messageIds"]
        if not isinstance(message_ids, list) or len(message_ids) != 1:
            raise SMSSendError("delivery_unknown")

        message_id = message_ids[0]
        if message_id is None or message_id == 0:
            raise SMSSendError("recipient_rejected")

        if isinstance(message_id, bool) or int(message_id) <= 0:
            raise SMSSendError("delivery_unknown")

        return str(message_id)

    except (ValueError, KeyError, TypeError) as exc:
        raise SMSSendError("delivery_unknown") from exc