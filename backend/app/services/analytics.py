from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.message import Message
from app.models.visit import Visit


def analytics_for(db: Session, restaurant_id) -> dict:
    today = date.today()
    cutoff = today - timedelta(days=30)

    customer_count = db.scalar(
        select(func.count()).select_from(Customer).where(Customer.restaurant_id == restaurant_id)
    ) or 0

    last_visit = (
        select(Visit.customer_id, func.max(Visit.visit_date).label("last_visit"))
        .join(Customer, Customer.id == Visit.customer_id)
        .where(Customer.restaurant_id == restaurant_id)
        .group_by(Visit.customer_id)
        .subquery()
    )
    active = db.scalar(select(func.count()).select_from(last_visit).where(last_visit.c.last_visit >= cutoff)) or 0

    visit_counts = (
        select(Visit.customer_id, func.count().label("n"))
        .join(Customer, Customer.id == Visit.customer_id)
        .where(Customer.restaurant_id == restaurant_id)
        .group_by(Visit.customer_id)
        .subquery()
    )
    repeat = db.scalar(select(func.count()).select_from(visit_counts).where(visit_counts.c.n >= 2)) or 0

    sent = db.scalar(select(func.count()).select_from(Message).where(Message.restaurant_id == restaurant_id)) or 0
    redeemed = (
        db.scalar(
            select(func.count())
            .select_from(Coupon)
            .where(Coupon.restaurant_id == restaurant_id, Coupon.redeemed_at.isnot(None))
        )
        or 0
    )

    revenue = db.scalar(
        select(func.coalesce(func.sum(Visit.amount), 0))
        .join(Customer, Customer.id == Visit.customer_id)
        .where(Customer.restaurant_id == restaurant_id, Visit.coupon_id.isnot(None))
    )
    attributed = float(revenue or 0)

    inactive = max(int(customer_count) - int(active), 0)
    rate = (int(redeemed) / int(sent) * 100) if sent else 0.0

    return {
        "customer_count": int(customer_count),
        "active_customers": int(active),
        "inactive_customers": inactive,
        "repeat_customers": int(repeat),
        "campaigns_sent": int(sent),
        "coupons_redeemed": int(redeemed),
        "attributed_revenue": attributed,
        "redemption_rate": round(rate, 1),
    }
