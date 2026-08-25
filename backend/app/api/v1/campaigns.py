from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.core.deps import CurrentUser, DbDep
from app.models.campaign import Campaign
from app.models.campaign_run import CampaignRun
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.message import Message
from app.models.restaurant import Restaurant
from app.providers.whatsapp import MetaRetryableError
from app.schemas import CampaignOut, CampaignRunOut, CampaignRunResult, CampaignUpdate, MessageOut
from app.services.campaign_engine import evaluate_restaurant

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])


def _with_counts(db, campaign: Campaign) -> CampaignOut:
    sent = (
        db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.campaign_id == campaign.id, Message.status != "failed")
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
    return CampaignOut(
        id=campaign.id,
        name=campaign.name,
        offer=campaign.offer,
        rule_type=campaign.rule_type,
        template_name=campaign.template_name or campaign.rule_type,
        config=campaign.config or {},
        is_active=campaign.is_active,
        sent_count=int(sent),
        redeemed_count=int(redeemed),
    )


@router.get("")
def list_campaigns(user: CurrentUser, db: DbDep) -> list[CampaignOut]:
    rows = db.scalars(
        select(Campaign).where(Campaign.restaurant_id == user.restaurant_id).order_by(Campaign.created_at)
    ).all()
    return [_with_counts(db, c) for c in rows]


@router.post("/run")
def run_now(user: CurrentUser, db: DbDep) -> CampaignRunResult:
    restaurant = db.get(Restaurant, user.restaurant_id)
    try:
        result = evaluate_restaurant(db, restaurant, ignore_weekday=True, trigger="manual")
    except MetaRetryableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return CampaignRunResult(**result)


@router.get("/runs")
def list_runs(user: CurrentUser, db: DbDep) -> list[CampaignRunOut]:
    rows = db.scalars(
        select(CampaignRun)
        .where(CampaignRun.restaurant_id == user.restaurant_id)
        .order_by(CampaignRun.started_at.desc())
        .limit(20)
    ).all()
    return [CampaignRunOut.model_validate(row) for row in rows]


@router.get("/messages")
def recent_messages(user: CurrentUser, db: DbDep) -> list[MessageOut]:
    rows = db.execute(
        select(Message, Customer, Campaign)
        .join(Customer, Customer.id == Message.customer_id)
        .join(Campaign, Campaign.id == Message.campaign_id)
        .where(Message.restaurant_id == user.restaurant_id)
        .order_by(Message.created_at.desc())
        .limit(30)
    ).all()
    return [
        MessageOut(
            id=message.id,
            status=message.status,
            provider=message.provider,
            created_at=message.created_at,
            customer_name=customer.name,
            campaign_name=campaign.name,
            offer=campaign.offer,
            delivered_at=message.delivered_at,
            read_at=message.read_at,
            error_message=message.error_message,
        )
        for message, customer, campaign in rows
    ]


@router.patch("/{campaign_id}")
def update_campaign(campaign_id: UUID, payload: CampaignUpdate, user: CurrentUser, db: DbDep) -> CampaignOut:
    campaign = db.get(Campaign, campaign_id)
    if not campaign or campaign.restaurant_id != user.restaurant_id:
        raise HTTPException(status_code=404, detail="Campaign not found")
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(campaign, key, value)
    db.commit()
    db.refresh(campaign)
    return _with_counts(db, campaign)
