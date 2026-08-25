import re
import secrets
from datetime import time
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.campaign import (
    RULE_BIRTHDAY,
    RULE_FREQUENT,
    RULE_HIGH_SPENDER,
    RULE_LAPSED,
    RULE_WEEKEND,
    Campaign,
)
from app.models.restaurant import Restaurant
from app.providers.whatsapp import restaurant_whatsapp_connected
from app.schemas import format_hhmm
from app.services.storage import public_url

SLUG_RE = re.compile(r"[^a-z0-9]+")

DEFAULT_CAMPAIGNS = [
    {
        "name": "Win them back",
        "offer": "20% off your next visit",
        "rule_type": RULE_LAPSED,
        "config": {"days": 30, "discount_percent": 20},
        "template_name": RULE_LAPSED,
    },
    {
        "name": "Birthday treat",
        "offer": "Free dessert on us",
        "rule_type": RULE_BIRTHDAY,
        "config": {"window_days": 1},
        "template_name": RULE_BIRTHDAY,
    },
    {
        "name": "High spender premium",
        "offer": "Chef's tasting welcome — a premium offer just for you",
        "rule_type": RULE_HIGH_SPENDER,
        "config": {},
        "template_name": RULE_HIGH_SPENDER,
    },
    {
        "name": "Loyalty reward",
        "offer": "A loyalty reward on us — thanks for coming back",
        "rule_type": RULE_FREQUENT,
        "config": {"visits": 4, "days": 30},
        "template_name": RULE_FREQUENT,
    },
    {
        "name": "Friday weekend",
        "offer": "Friday special for our weekend regulars",
        "rule_type": RULE_WEEKEND,
        "config": {"visits": 2, "days": 60},
        "template_name": RULE_WEEKEND,
    },
]


def slugify(name: str) -> str:
    slug = SLUG_RE.sub("-", name.lower()).strip("-")
    return slug[:60] or "restaurant"


def unique_slug(db: Session, name: str) -> str:
    base = slugify(name)
    slug = base
    n = 2
    while db.scalar(select(func.count()).select_from(Restaurant).where(Restaurant.slug == slug)):
        slug = f"{base}-{n}"
        n += 1
    return slug


def coupon_code() -> str:
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    return "".join(secrets.choice(alphabet) for _ in range(8))


def parse_hhmm(value: str | None) -> time | None:
    if value is None or value == "":
        return None
    parts = value.split(":")
    if len(parts) < 2:
        raise ValueError("Time must be HH:MM")
    hour, minute = int(parts[0]), int(parts[1])
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError("Time must be HH:MM")
    return time(hour, minute)


def validate_timezone(name: str) -> str:
    try:
        ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise ValueError("Unknown timezone") from exc
    return name


def restaurant_out(restaurant: Restaurant) -> dict:
    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "slug": restaurant.slug,
        "tagline": restaurant.tagline,
        "business_phone": restaurant.business_phone,
        "whatsapp_account_id": restaurant.whatsapp_account_id,
        "whatsapp_phone_number_id": restaurant.whatsapp_phone_number_id,
        "whatsapp_connected": restaurant_whatsapp_connected(restaurant),
        "logo_url": public_url(restaurant.logo_object_key),
        "primary_color": restaurant.primary_color,
        "secondary_color": restaurant.secondary_color,
        "font_choice": restaurant.font_choice,
        "timezone": restaurant.timezone,
        "high_spender_threshold": float(restaurant.high_spender_threshold),
        "quiet_hours_start": format_hhmm(restaurant.quiet_hours_start),
        "quiet_hours_end": format_hhmm(restaurant.quiet_hours_end),
    }


def seed_default_campaigns(db: Session, restaurant_id: UUID) -> None:
    existing = db.scalar(
        select(func.count()).select_from(Campaign).where(Campaign.restaurant_id == restaurant_id)
    )
    if existing:
        return
    for spec in DEFAULT_CAMPAIGNS:
        db.add(Campaign(restaurant_id=restaurant_id, **spec))
