from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.core.deps import DbDep
from app.models.customer import Customer
from app.models.restaurant import Restaurant
from app.schemas import GuestRegisterIn, PublicRestaurantOut
from app.services.phones import normalize_phone
from app.services.importer import merge_customer
from app.services.storage import public_url

router = APIRouter(prefix="/api/public/restaurants", tags=["public"])


@router.get("/{slug}")
def public_restaurant(slug: str, db: DbDep) -> PublicRestaurantOut:
    restaurant = db.scalar(select(Restaurant).where(Restaurant.slug == slug))
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return PublicRestaurantOut(
        name=restaurant.name,
        slug=restaurant.slug,
        tagline=restaurant.tagline,
        logo_url=public_url(restaurant.logo_object_key),
        primary_color=restaurant.primary_color,
        secondary_color=restaurant.secondary_color,
        font_choice=restaurant.font_choice,
    )


@router.post("/{slug}/register", status_code=status.HTTP_201_CREATED)
def guest_register(slug: str, payload: GuestRegisterIn, db: DbDep) -> dict:
    if not payload.consent:
        raise HTTPException(status_code=400, detail="WhatsApp marketing consent is required")
    restaurant = db.scalar(select(Restaurant).where(Restaurant.slug == slug))
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    phone = normalize_phone(payload.phone)
    if not phone:
        raise HTTPException(status_code=400, detail="Enter a valid phone number")
    existing = db.scalar(
        select(Customer).where(Customer.restaurant_id == restaurant.id, Customer.phone == phone)
    )
    if existing:
        merge_customer(
            existing,
            name=payload.name.strip(),
            birthday=payload.birthday,
            favorite_dish=payload.favorite_dish,
            consent=True,
        )
        if existing.source == "csv":
            existing.source = "qr"
        db.commit()
        return {"ok": True, "status": "updated"}
    db.add(
        Customer(
            restaurant_id=restaurant.id,
            name=payload.name.strip(),
            phone=phone,
            birthday=payload.birthday,
            favorite_dish=payload.favorite_dish,
            source="qr",
            consent=True,
        )
    )
    db.commit()
    return {"ok": True, "status": "created"}
