from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.core.deps import CurrentUser, DbDep
from app.models.restaurant import Restaurant
from app.schemas import RestaurantOut, RestaurantUpdate
from app.services.qr import qr_png_bytes
from app.services.restaurants import restaurant_out
from app.services.storage import put_bytes, unique_key

router = APIRouter(prefix="/api/v1/restaurants", tags=["restaurants"])

ALLOWED_FONTS = {"inter", "source-serif", "plus-jakarta"}


@router.get("/me")
def get_me(user: CurrentUser, db: DbDep) -> RestaurantOut:
    restaurant = db.get(Restaurant, user.restaurant_id)
    return RestaurantOut(**restaurant_out(restaurant))


@router.patch("/me")
def update_me(payload: RestaurantUpdate, user: CurrentUser, db: DbDep) -> RestaurantOut:
    restaurant = db.get(Restaurant, user.restaurant_id)
    data = payload.model_dump(exclude_unset=True)
    if data.get("font_choice") and data["font_choice"] not in ALLOWED_FONTS:
        raise HTTPException(status_code=400, detail="Font must be one of the approved set")
    for key, value in data.items():
        setattr(restaurant, key, value)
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
