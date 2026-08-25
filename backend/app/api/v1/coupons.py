from fastapi import APIRouter, HTTPException

from app.core.deps import CurrentUser, DbDep
from app.models.customer import Customer
from app.schemas import CouponOut, RedeemIn
from app.services.coupons import redeem_coupon

router = APIRouter(prefix="/api/v1/coupons", tags=["coupons"])


@router.post("/redeem")
def redeem(payload: RedeemIn, user: CurrentUser, db: DbDep) -> CouponOut:
    try:
        coupon, already = redeem_coupon(db, user.restaurant_id, payload.code)
    except LookupError:
        raise HTTPException(status_code=404, detail="Coupon not found")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    customer = db.get(Customer, coupon.customer_id)
    return CouponOut(
        id=coupon.id,
        code=coupon.code,
        offer=coupon.offer,
        customer_name=customer.name if customer else "",
        customer_phone=customer.phone if customer else "",
        expires_at=coupon.expires_at,
        redeemed_at=coupon.redeemed_at,
        already_redeemed=already,
    )
