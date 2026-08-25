from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, Request, Response
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import DbDep
from app.models.message import Message

router = APIRouter(prefix="/api/webhooks", tags=["webhooks"])

STATUS_RANK = {"queued": 0, "sent": 1, "delivered": 2, "read": 3, "failed": 4}


@router.get("/whatsapp")
def verify_whatsapp(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_webhook_verify_token:
        return Response(content=hub_challenge or "", media_type="text/plain")
    raise HTTPException(status_code=403, detail="Invalid verify token")


@router.post("/whatsapp")
async def whatsapp_status(request: Request, db: DbDep) -> dict:
    try:
        payload = await request.json()
    except Exception:
        return {"ok": True}
    now = datetime.now(timezone.utc)
    for status in _iter_statuses(payload):
        message_id = status.get("id")
        if not message_id:
            continue
        message = db.scalar(select(Message).where(Message.provider_message_id == message_id))
        if not message:
            continue
        apply_status(message, status.get("status"), now, status)
    db.commit()
    return {"ok": True}


def _iter_statuses(payload: dict):
    for entry in payload.get("entry") or []:
        for change in entry.get("changes") or []:
            value = change.get("value") or {}
            for status in value.get("statuses") or []:
                yield status


def apply_status(message: Message, status: str | None, now: datetime, raw: dict | None = None) -> None:
    if not status:
        return
    status = status.lower()
    current = STATUS_RANK.get(message.status, 0)
    incoming = STATUS_RANK.get(status, 0)
    if status != "failed" and incoming < current:
        return
    if status == "sent" and current < STATUS_RANK["sent"]:
        message.status = "sent"
    elif status == "delivered":
        message.status = "delivered"
        message.delivered_at = message.delivered_at or now
    elif status == "read":
        message.status = "read"
        message.read_at = message.read_at or now
        if message.delivered_at is None:
            message.delivered_at = now
    elif status == "failed":
        message.status = "failed"
        message.failed_at = now
        errors = (raw or {}).get("errors") or []
        if errors:
            message.error_code = str(errors[0].get("code") or "")[:64]
            message.error_message = str(errors[0].get("title") or errors[0].get("message") or "")[:500]
