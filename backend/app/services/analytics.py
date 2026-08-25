from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.campaign import Campaign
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

    sent = (
        db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.restaurant_id == restaurant_id, Message.status != "failed")
        )
        or 0
    )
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
        "campaigns": _campaign_breakdown(db, restaurant_id),
        "series": _series(db, restaurant_id, today),
    }


def _campaign_breakdown(db: Session, restaurant_id) -> list[dict]:
    campaigns = db.scalars(
        select(Campaign).where(Campaign.restaurant_id == restaurant_id).order_by(Campaign.created_at)
    ).all()
    rows = []
    for campaign in campaigns:
        sent = (
            db.scalar(
                select(func.count())
                .select_from(Message)
                .where(Message.campaign_id == campaign.id, Message.status != "failed")
            )
            or 0
        )
        delivered = (
            db.scalar(
                select(func.count())
                .select_from(Message)
                .where(
                    Message.campaign_id == campaign.id,
                    Message.status.in_(("delivered", "read")),
                )
            )
            or 0
        )
        read = (
            db.scalar(
                select(func.count()).select_from(Message).where(Message.campaign_id == campaign.id, Message.status == "read")
            )
            or 0
        )
        redeemed = (
            db.scalar(
                select(func.count())
                .select_from(Coupon)
                .where(Coupon.campaign_id == campaign.id, Coupon.redeemed_at.isnot(None))
            )
            or 0
        )
        revenue = db.scalar(
            select(func.coalesce(func.sum(Visit.amount), 0))
            .join(Coupon, Coupon.id == Visit.coupon_id)
            .where(Coupon.campaign_id == campaign.id)
        )
        rows.append(
            {
                "id": campaign.id,
                "name": campaign.name,
                "rule_type": campaign.rule_type,
                "sent": int(sent),
                "delivered": int(delivered),
                "read": int(read),
                "redeemed": int(redeemed),
                "redemption_rate": round((int(redeemed) / int(sent) * 100) if sent else 0.0, 1),
                "attributed_revenue": float(revenue or 0),
            }
        )
    return rows


def _as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _series(db: Session, restaurant_id, today: date) -> list[dict]:
    start = today - timedelta(days=29)
    sent_rows = db.execute(
        select(func.date(Message.created_at), func.count())
        .where(
            Message.restaurant_id == restaurant_id,
            Message.status != "failed",
            func.date(Message.created_at) >= start,
        )
        .group_by(func.date(Message.created_at))
    ).all()
    redeemed_rows = db.execute(
        select(func.date(Coupon.redeemed_at), func.count())
        .where(
            Coupon.restaurant_id == restaurant_id,
            Coupon.redeemed_at.isnot(None),
            func.date(Coupon.redeemed_at) >= start,
        )
        .group_by(func.date(Coupon.redeemed_at))
    ).all()
    sent_map = {_as_date(row[0]): int(row[1]) for row in sent_rows if row[0] is not None}
    redeemed_map = {_as_date(row[0]): int(row[1]) for row in redeemed_rows if row[0] is not None}
    points = []
    for offset in range(30):
        day = start + timedelta(days=offset)
        points.append({"date": day, "sent": sent_map.get(day, 0), "redeemed": redeemed_map.get(day, 0)})
    return points
