from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select

from app.core.deps import CurrentUser, DbDep
from app.models.campaign import Campaign
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.schemas import CouponOut, RedeemIn
from app.services.coupons import coupon_status, redeem_coupon

router = APIRouter(prefix="/api/v1/coupons", tags=["coupons"])


def _out(db, coupon: Coupon, already: bool = False) -> CouponOut:
    customer = db.get(Customer, coupon.customer_id)
    campaign = db.get(Campaign, coupon.campaign_id)
    return CouponOut(
        id=coupon.id,
        code=coupon.code,
        offer=coupon.offer,
        customer_name=customer.name if customer else "",
        customer_phone=customer.phone if customer else "",
        expires_at=coupon.expires_at,
        redeemed_at=coupon.redeemed_at,
        already_redeemed=already or coupon.redeemed_at is not None,
        status=coupon_status(coupon),
        campaign_name=campaign.name if campaign else None,
    )


@router.get("")
def list_coupons(
    user: CurrentUser,
    db: DbDep,
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[CouponOut]:
    now = datetime.now(timezone.utc)
    query = select(Coupon).where(Coupon.restaurant_id == user.restaurant_id)
    if status == "redeemed":
        query = query.where(Coupon.redeemed_at.isnot(None)).order_by(Coupon.redeemed_at.desc())
    elif status == "expired":
        query = query.where(Coupon.redeemed_at.is_(None), Coupon.expires_at < now).order_by(Coupon.expires_at.desc())
    elif status == "live":
        query = query.where(Coupon.redeemed_at.is_(None), Coupon.expires_at >= now).order_by(Coupon.expires_at)
    else:
        query = query.order_by(Coupon.created_at.desc())
    rows = db.scalars(query.limit(limit)).all()
    return [_out(db, coupon) for coupon in rows]


@router.post("/redeem")
def redeem(payload: RedeemIn, user: CurrentUser, db: DbDep) -> CouponOut:
    try:
        coupon, already = redeem_coupon(db, user.restaurant_id, payload.code)
    except LookupError:
        raise HTTPException(status_code=404, detail="Coupon not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return _out(db, coupon, already=already)
