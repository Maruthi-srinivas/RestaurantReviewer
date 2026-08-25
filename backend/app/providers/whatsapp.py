from __future__ import annotations

from typing import Protocol


class WhatsAppProvider(Protocol):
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
        }
        print(f"[mock-whatsapp] from={from_phone} to={to_phone} template={template_name} vars={variables}")
        return payload


def get_whatsapp_provider() -> WhatsAppProvider:
    return MockWhatsAppProvider()
