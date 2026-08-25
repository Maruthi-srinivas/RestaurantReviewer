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
from app.models.campaign_run import CampaignRun
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.message import Message
from app.models.restaurant import Restaurant
from app.models.visit import Visit
from app.providers.whatsapp import MetaRetryableError, MetaSendError, get_whatsapp_provider
from app.services.restaurants import coupon_code


def _local_now(tz_name: str) -> datetime:
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Kolkata")
    return datetime.now(tz)


def in_quiet_hours(restaurant: Restaurant, local_dt: datetime | None = None) -> bool:
    start = restaurant.quiet_hours_start
    end = restaurant.quiet_hours_end
    if not start or not end:
        return False
    now = local_dt or _local_now(restaurant.timezone)
    current = now.time().replace(tzinfo=None)
    if start <= end:
        return start <= current < end
    return current >= start or current < end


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


def grant_offer(db: Session, restaurant: Restaurant, campaign: Campaign, customer: Customer) -> Coupon | None:
    now = datetime.now(timezone.utc)
    code = coupon_code()
    template_name = campaign.template_name or campaign.rule_type
    provider = get_whatsapp_provider(restaurant)
    variables = {
        "name": customer.name,
        "restaurant": restaurant.name,
        "offer": campaign.offer,
        "code": code,
    }

    coupon = Coupon(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        code=code,
        offer=campaign.offer,
        expires_at=now + timedelta(days=14),
    )
    db.add(coupon)
    db.flush()

    message = Message(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        coupon_id=coupon.id,
        status="queued",
        provider=provider.name,
    )
    db.add(message)
    db.flush()

    try:
        payload = provider.send_template(
            from_phone=restaurant.business_phone,
            to_phone=customer.phone,
            template_name=template_name,
            variables=variables,
        )
    except MetaRetryableError:
        db.delete(message)
        db.delete(coupon)
        raise
    except MetaSendError as exc:
        message.coupon_id = None
        message.status = "failed"
        message.failed_at = now
        message.error_code = exc.code
        message.error_message = str(exc)[:500]
        db.flush()
        db.delete(coupon)
        db.flush()
        return None

    message.status = "sent"
    message.provider_payload = payload
    message.provider_message_id = payload.get("id")
    db.flush()
    return coupon


def evaluate_campaign(
    db: Session,
    campaign: Campaign,
    restaurant: Restaurant,
    *,
    ignore_weekday: bool = False,
) -> tuple[int, int, int]:
    local = _local_now(restaurant.timezone)
    today = local.date()
    weekday = local.weekday()
    now = datetime.now(timezone.utc)
    sent = 0
    skipped = 0
    failed = 0

    customers = db.scalars(
        select(Customer).where(Customer.restaurant_id == restaurant.id, Customer.consent.is_(True))
    ).all()
    for customer in customers:
        if _has_live_coupon(db, customer.id, campaign.id, now):
            skipped += 1
            continue
        if campaign.rule_type == RULE_WEEKEND and ignore_weekday:
            cfg = campaign.config or {}
            days = int(cfg.get("days", 60))
            needed = int(cfg.get("visits", 2))
            if _weekend_visits(db, customer.id, today - timedelta(days=days)) < needed:
                skipped += 1
                continue
        elif not matches_rule(
            db,
            restaurant=restaurant,
            campaign=campaign,
            customer=customer,
            today=today,
            weekday=weekday,
        ):
            skipped += 1
            continue
        coupon = grant_offer(db, restaurant, campaign, customer)
        if coupon is None:
            failed += 1
        else:
            sent += 1
    return sent, skipped, failed


def evaluate_restaurant(
    db: Session,
    restaurant: Restaurant,
    *,
    ignore_weekday: bool = False,
    trigger: str = "beat",
) -> dict:
    started = datetime.now(timezone.utc)
    if not ignore_weekday and in_quiet_hours(restaurant):
        run = CampaignRun(
            restaurant_id=restaurant.id,
            trigger=trigger,
            sent=0,
            skipped=0,
            failed=0,
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()
        return {"sent": 0, "skipped": 0, "failed": 0, "quiet_hours": True}

    sent = skipped = failed = 0
    campaigns = db.scalars(
        select(Campaign).where(Campaign.restaurant_id == restaurant.id, Campaign.is_active.is_(True))
    ).all()
    try:
        for campaign in campaigns:
            s, k, f = evaluate_campaign(db, campaign, restaurant, ignore_weekday=ignore_weekday)
            sent += s
            skipped += k
            failed += f
        run = CampaignRun(
            restaurant_id=restaurant.id,
            trigger=trigger,
            sent=sent,
            skipped=skipped,
            failed=failed,
            started_at=started,
            finished_at=datetime.now(timezone.utc),
        )
        db.add(run)
        db.commit()
    except MetaRetryableError:
        db.rollback()
        raise
    return {"sent": sent, "skipped": skipped, "failed": failed, "quiet_hours": False}


def evaluate_all(db: Session, *, ignore_weekday: bool = False, trigger: str = "beat") -> int:
    total = 0
    restaurants = db.scalars(select(Restaurant)).all()
    for restaurant in restaurants:
        result = evaluate_restaurant(db, restaurant, ignore_weekday=ignore_weekday, trigger=trigger)
        total += int(result["sent"])
    return total
