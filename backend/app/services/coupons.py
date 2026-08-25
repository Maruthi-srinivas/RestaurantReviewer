from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.coupon import Coupon


def coupon_status(coupon: Coupon, now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    expires = coupon.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if coupon.redeemed_at is not None:
        return "redeemed"
    if expires < now:
        return "expired"
    return "live"


def redeem_coupon(db: Session, restaurant_id, code: str) -> tuple[Coupon, bool]:
    coupon = db.scalar(
        select(Coupon).where(
            Coupon.restaurant_id == restaurant_id,
            Coupon.code == code.strip().upper(),
        )
    )
    if not coupon:
        raise LookupError("Coupon not found")
    now = datetime.now(timezone.utc)
    already = coupon.redeemed_at is not None
    if already:
        return coupon, True
    expires = coupon.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires < now:
        raise ValueError("Coupon has expired")
    coupon.redeemed_at = now
    db.commit()
    db.refresh(coupon)
    return coupon, False
