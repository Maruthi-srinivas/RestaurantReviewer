from __future__ import annotations

from typing import Protocol

import httpx

from app.core.config import settings
from app.core.crypto import decrypt_secret
from app.models.restaurant import Restaurant


class WhatsAppError(Exception):
    def __init__(self, message: str, *, code: str | None = None, retryable: bool = False):
        super().__init__(message)
        self.code = code
        self.retryable = retryable


class MetaRetryableError(WhatsAppError):
    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message, code=code, retryable=True)


class MetaSendError(WhatsAppError):
    def __init__(self, message: str, *, code: str | None = None):
        super().__init__(message, code=code, retryable=False)


class WhatsAppProvider(Protocol):
    name: str

    def send_template(
        self,
        *,
        from_phone: str,
        to_phone: str,
        template_name: str,
        variables: dict[str, str],
    ) -> dict:
        ...


class MockWhatsAppProvider:
    """Local stand-in for WhatsApp Business Platform. Logs only; never sends."""

    name = "mock"

    def send_template(
        self,
        *,
        from_phone: str,
        to_phone: str,
        template_name: str,
        variables: dict[str, str],
    ) -> dict:
        payload = {
            "from": from_phone,
            "to": to_phone,
            "template": template_name,
            "variables": variables,
            "provider": "mock",
            "id": f"mock-{to_phone}-{template_name}",
        }
        print(f"[mock-whatsapp] from={from_phone} to={to_phone} template={template_name} vars={variables}")
        return payload


class MetaWhatsAppProvider:
    name = "meta"

    def __init__(self, *, phone_number_id: str, access_token: str, graph_version: str | None = None):
        self.phone_number_id = phone_number_id
        self.access_token = access_token
        self.graph_version = graph_version or settings.whatsapp_graph_version

    def send_template(
        self,
        *,
        from_phone: str,
        to_phone: str,
        template_name: str,
        variables: dict[str, str],
        http_client: httpx.Client | None = None,
    ) -> dict:
        digits = "".join(ch for ch in to_phone if ch.isdigit())
        url = f"https://graph.facebook.com/{self.graph_version}/{self.phone_number_id}/messages"
        body = {
            "messaging_product": "whatsapp",
            "to": digits,
            "type": "template",
            "template": {
                "name": template_name,
                "language": {"code": "en"},
                "components": [
                    {
                        "type": "body",
                        "parameters": [
                            {"type": "text", "text": variables.get("name") or ""},
                            {"type": "text", "text": variables.get("restaurant") or ""},
                            {"type": "text", "text": variables.get("offer") or ""},
                            {"type": "text", "text": variables.get("code") or ""},
                        ],
                    }
                ],
            },
        }
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        client = http_client or httpx.Client(timeout=20.0)
        owns_client = http_client is None
        try:
            response = client.post(url, json=body, headers=headers)
        except httpx.HTTPError as exc:
            raise MetaRetryableError(str(exc), code="network") from exc
        finally:
            if owns_client:
                client.close()

        if response.status_code in {429, 500, 502, 503, 504}:
            raise MetaRetryableError(response.text[:300], code=str(response.status_code))
        if response.status_code >= 400:
            detail = _meta_error_message(response)
            raise MetaSendError(detail, code=str(response.status_code))

        data = response.json()
        message_id = None
        messages = data.get("messages") or []
        if messages:
            message_id = messages[0].get("id")
        return {
            "from": from_phone,
            "to": to_phone,
            "template": template_name,
            "variables": variables,
            "provider": "meta",
            "id": message_id,
            "raw": data,
        }


def _meta_error_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
        err = payload.get("error") or {}
        return str(err.get("message") or response.text)[:300]
    except Exception:
        return response.text[:300]


def restaurant_whatsapp_connected(restaurant: Restaurant) -> bool:
    token = decrypt_secret(restaurant.whatsapp_access_token)
    return bool(restaurant.whatsapp_phone_number_id and token)


def get_whatsapp_provider(restaurant: Restaurant) -> WhatsAppProvider:
    token = decrypt_secret(restaurant.whatsapp_access_token)
    if restaurant.whatsapp_phone_number_id and token:
        return MetaWhatsAppProvider(
            phone_number_id=restaurant.whatsapp_phone_number_id,
            access_token=token,
        )
    return MockWhatsAppProvider()
