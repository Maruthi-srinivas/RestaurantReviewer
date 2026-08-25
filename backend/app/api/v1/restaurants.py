from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy import select

from app.core.crypto import encrypt_secret
from app.core.deps import CurrentUser, DbDep
from app.models.campaign import Campaign
from app.models.restaurant import Restaurant
from app.providers.whatsapp import MetaRetryableError, MetaSendError, get_whatsapp_provider, restaurant_whatsapp_connected
from app.schemas import RestaurantOut, RestaurantUpdate
from app.services.qr import qr_png_bytes
from app.services.restaurants import parse_hhmm, restaurant_out, validate_timezone
from app.services.storage import put_bytes, unique_key

router = APIRouter(prefix="/api/v1/restaurants", tags=["restaurants"])

ALLOWED_FONTS = {"inter", "source-serif", "plus-jakarta"}
_UNSET = object()


@router.get("/me")
def get_me(user: CurrentUser, db: DbDep) -> RestaurantOut:
    restaurant = db.get(Restaurant, user.restaurant_id)
    return RestaurantOut(**restaurant_out(restaurant))


@router.patch("/me")
def update_me(payload: RestaurantUpdate, user: CurrentUser, db: DbDep) -> RestaurantOut:
    restaurant = db.get(Restaurant, user.restaurant_id)
    data = payload.model_dump(exclude_unset=True)
    token = data.pop("whatsapp_access_token", _UNSET)
    if data.get("font_choice") and data["font_choice"] not in ALLOWED_FONTS:
        raise HTTPException(status_code=400, detail="Font must be one of the approved set")
    if "timezone" in data and data["timezone"]:
        try:
            data["timezone"] = validate_timezone(data["timezone"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
    for field in ("quiet_hours_start", "quiet_hours_end"):
        if field in data:
            try:
                data[field] = parse_hhmm(data[field])
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
    for key, value in data.items():
        setattr(restaurant, key, value)
    if token is not _UNSET:
        restaurant.whatsapp_access_token = encrypt_secret(token) if token else None
    if restaurant_whatsapp_connected(restaurant):
        if restaurant.whatsapp_connected_at is None:
            restaurant.whatsapp_connected_at = datetime.now(timezone.utc)
    else:
        restaurant.whatsapp_connected_at = None
    db.commit()
    db.refresh(restaurant)
    return RestaurantOut(**restaurant_out(restaurant))


@router.post("/me/logo")
async def upload_logo(user: CurrentUser, db: DbDep, file: UploadFile = File(...)) -> RestaurantOut:
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise HTTPException(status_code=400, detail="Logo must be PNG, JPEG, or WebP")
    data = await file.read()
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Logo must be under 2MB")
    key = unique_key(f"logos/{user.restaurant_id}", file.filename or "logo.png")
    put_bytes(key, data, file.content_type or "image/png")
    restaurant = db.get(Restaurant, user.restaurant_id)
    restaurant.logo_object_key = key
    db.commit()
    db.refresh(restaurant)
    return RestaurantOut(**restaurant_out(restaurant))


@router.get("/me/qr")
def restaurant_qr(user: CurrentUser, db: DbDep) -> Response:
    restaurant = db.get(Restaurant, user.restaurant_id)
    png = qr_png_bytes(restaurant.slug)
    return Response(content=png, media_type="image/png")


@router.post("/me/whatsapp/test")
def test_whatsapp(user: CurrentUser, db: DbDep) -> dict:
    restaurant = db.get(Restaurant, user.restaurant_id)
    if not restaurant_whatsapp_connected(restaurant):
        raise HTTPException(status_code=400, detail="Connect WhatsApp before sending a test")
    campaign = db.scalar(
        select(Campaign)
        .where(Campaign.restaurant_id == restaurant.id, Campaign.is_active.is_(True))
        .order_by(Campaign.created_at)
    )
    if not campaign:
        raise HTTPException(status_code=400, detail="No active campaign to use as a template")
    provider = get_whatsapp_provider(restaurant)
    try:
        payload = provider.send_template(
            from_phone=restaurant.business_phone,
            to_phone=restaurant.business_phone,
            template_name=campaign.template_name or campaign.rule_type,
            variables={
                "name": "Test",
                "restaurant": restaurant.name,
                "offer": "Test send",
                "code": "TESTCODE",
            },
        )
    except MetaRetryableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except MetaSendError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "provider": provider.name, "id": payload.get("id")}
