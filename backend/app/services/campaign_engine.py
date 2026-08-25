from datetime import date, datetime, timedelta, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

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
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.message import Message
from app.models.restaurant import Restaurant
from app.models.visit import Visit
from app.providers.whatsapp import get_whatsapp_provider
from app.services.restaurants import coupon_code


def _local_now(tz_name: str) -> datetime:
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
    return datetime.now(tz)


def _has_live_coupon(db: Session, customer_id: UUID, campaign_id: UUID, now: datetime) -> bool:
    return bool(
        db.scalar(
            select(func.count())
            .select_from(Coupon)
            .where(
                Coupon.customer_id == customer_id,
                Coupon.campaign_id == campaign_id,
                Coupon.redeemed_at.is_(None),
                Coupon.expires_at > now,
            )
        )
    )


def _last_visit(db: Session, customer_id: UUID) -> date | None:
    return db.scalar(select(func.max(Visit.visit_date)).where(Visit.customer_id == customer_id))


def _spend(db: Session, customer_id: UUID) -> float:
    value = db.scalar(select(func.coalesce(func.sum(Visit.amount), 0)).where(Visit.customer_id == customer_id))
    return float(value or 0)


def _visits_since(db: Session, customer_id: UUID, since: date) -> int:
    return int(
        db.scalar(
            select(func.count()).select_from(Visit).where(Visit.customer_id == customer_id, Visit.visit_date >= since)
        )
        or 0
    )


def _weekend_visits(db: Session, customer_id: UUID, since: date) -> int:
    visits = db.scalars(select(Visit).where(Visit.customer_id == customer_id, Visit.visit_date >= since)).all()
    return sum(1 for v in visits if v.visit_date.weekday() in (4, 5, 6))


def birthday_in_window(birthday: date | None, today: date, window_days: int) -> bool:
    if not birthday:
        return False
    for delta in range(-window_days, window_days + 1):
        check = today + timedelta(days=delta)
        if birthday.month == check.month and birthday.day == check.day:
            return True
    return False


def matches_rule(
    db: Session,
    *,
    restaurant: Restaurant,
    campaign: Campaign,
    customer: Customer,
    today: date,
    weekday: int,
) -> bool:
    cfg = campaign.config or {}
    if campaign.rule_type == RULE_LAPSED:
        days = int(cfg.get("days", 30))
        last = _last_visit(db, customer.id)
        cutoff = today - timedelta(days=days)
        return last is None or last <= cutoff
    if campaign.rule_type == RULE_BIRTHDAY:
        window = int(cfg.get("window_days", 1))
        return birthday_in_window(customer.birthday, today, window)
    if campaign.rule_type == RULE_HIGH_SPENDER:
        threshold = float(cfg.get("threshold", restaurant.high_spender_threshold))
        return _spend(db, customer.id) >= threshold
    if campaign.rule_type == RULE_FREQUENT:
        days = int(cfg.get("days", 30))
        needed = int(cfg.get("visits", 4))
        return _visits_since(db, customer.id, today - timedelta(days=days)) >= needed
    if campaign.rule_type == RULE_WEEKEND:
        if weekday != 4:
            return False
        days = int(cfg.get("days", 60))
        needed = int(cfg.get("visits", 2))
        return _weekend_visits(db, customer.id, today - timedelta(days=days)) >= needed
    return False


def grant_offer(db: Session, restaurant: Restaurant, campaign: Campaign, customer: Customer) -> Coupon:
    now = datetime.now(timezone.utc)
    coupon = Coupon(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        code=coupon_code(),
        offer=campaign.offer,
        expires_at=now + timedelta(days=14),
    )
    db.add(coupon)
    db.flush()

    provider = get_whatsapp_provider()
    payload = provider.send_template(
        from_phone=restaurant.business_phone,
        to_phone=customer.phone,
        template_name=campaign.rule_type,
        variables={
            "name": customer.name,
            "restaurant": restaurant.name,
            "offer": campaign.offer,
            "code": coupon.code,
        },
    )
    db.add(
        Message(
            restaurant_id=restaurant.id,
            customer_id=customer.id,
            campaign_id=campaign.id,
            coupon_id=coupon.id,
            status="sent",
            provider="mock",
            provider_payload=payload,
        )
    )
    return coupon


def evaluate_campaign(
    db: Session,
    campaign: Campaign,
    restaurant: Restaurant,
    *,
    ignore_weekday: bool = False,
) -> int:
    local = _local_now(restaurant.timezone)
    today = local.date()
    weekday = local.weekday()
    now = datetime.now(timezone.utc)
    created = 0

    customers = db.scalars(
        select(Customer).where(Customer.restaurant_id == restaurant.id, Customer.consent.is_(True))
    ).all()
    for customer in customers:
        if _has_live_coupon(db, customer.id, campaign.id, now):
            continue
        if campaign.rule_type == RULE_WEEKEND and ignore_weekday:
            cfg = campaign.config or {}
            days = int(cfg.get("days", 60))
            needed = int(cfg.get("visits", 2))
            if _weekend_visits(db, customer.id, today - timedelta(days=days)) < needed:
                continue
        elif not matches_rule(
            db,
            restaurant=restaurant,
            campaign=campaign,
            customer=customer,
            today=today,
            weekday=weekday,
        ):
            continue
        grant_offer(db, restaurant, campaign, customer)
        created += 1
    return created


def evaluate_all(db: Session, *, ignore_weekday: bool = False) -> int:
    total = 0
    restaurants = db.scalars(select(Restaurant)).all()
    for restaurant in restaurants:
        campaigns = db.scalars(
            select(Campaign).where(Campaign.restaurant_id == restaurant.id, Campaign.is_active.is_(True))
        ).all()
        for campaign in campaigns:
            total += evaluate_campaign(db, campaign, restaurant, ignore_weekday=ignore_weekday)
    db.commit()
    return total
