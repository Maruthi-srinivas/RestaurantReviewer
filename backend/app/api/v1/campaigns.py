from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.core.deps import CurrentUser, DbDep
from app.models.campaign import Campaign
from app.models.coupon import Coupon
from app.models.message import Message
from app.schemas import CampaignOut, CampaignUpdate, MessageOut

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])


def _with_counts(db, campaign: Campaign) -> CampaignOut:
    sent = db.scalar(select(func.count()).select_from(Message).where(Message.campaign_id == campaign.id)) or 0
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


@router.get("/messages")
def recent_messages(user: CurrentUser, db: DbDep) -> list[MessageOut]:
    from app.models.customer import Customer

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
        )
        for message, customer, campaign in rows
    ]
