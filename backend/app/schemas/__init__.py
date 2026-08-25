from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    restaurant_name: str = Field(min_length=2, max_length=120)
    tagline: str | None = Field(default=None, max_length=180)
    business_phone: str = Field(min_length=8, max_length=32)
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str


class UserOut(BaseModel):
    id: UUID
    email: str
    role: str
    restaurant_id: UUID

    model_config = {"from_attributes": True}


class RestaurantOut(BaseModel):
    id: UUID
    name: str
    slug: str
    tagline: str | None
    business_phone: str
    whatsapp_account_id: str | None
    whatsapp_phone_number_id: str | None
    whatsapp_connected: bool
    logo_url: str | None
    primary_color: str
    secondary_color: str
    font_choice: str | None
    timezone: str
    high_spender_threshold: float
    quiet_hours_start: str | None
    quiet_hours_end: str | None

    model_config = {"from_attributes": True}


class RestaurantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    tagline: str | None = Field(default=None, max_length=180)
    business_phone: str | None = Field(default=None, min_length=8, max_length=32)
    whatsapp_account_id: str | None = None
    whatsapp_phone_number_id: str | None = None
    whatsapp_access_token: str | None = None
    primary_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    secondary_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    font_choice: str | None = Field(default=None, pattern=r"^(inter|source-serif|plus-jakarta)$")
    timezone: str | None = None
    high_spender_threshold: float | None = None
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None


class PublicRestaurantOut(BaseModel):
    name: str
    slug: str
    tagline: str | None
    logo_url: str | None
    primary_color: str
    secondary_color: str
    font_choice: str | None


class GuestRegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=8, max_length=32)
    birthday: date | None = None
    favorite_dish: str | None = Field(default=None, max_length=120)
    consent: bool


class CustomerOut(BaseModel):
    id: UUID
    name: str
    phone: str
    birthday: date | None
    favorite_dish: str | None
    source: str
    consent: bool
    created_at: datetime
    visit_count: int = 0
    total_spend: float = 0
    last_visit: date | None = None

    model_config = {"from_attributes": True}


class VisitOut(BaseModel):
    id: UUID
    visit_date: date
    amount: float
    items: list | dict | None

    model_config = {"from_attributes": True}


class CustomerDetailOut(CustomerOut):
    visits: list[VisitOut] = []


class CampaignOut(BaseModel):
    id: UUID
    name: str
    offer: str
    rule_type: str
    template_name: str | None
    config: dict
    is_active: bool
    sent_count: int = 0
    redeemed_count: int = 0

    model_config = {"from_attributes": True}


class CampaignUpdate(BaseModel):
    is_active: bool | None = None
    offer: str | None = None
    template_name: str | None = None
    config: dict | None = None


class CampaignRunOut(BaseModel):
    id: UUID
    trigger: str
    sent: int
    skipped: int
    failed: int
    started_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class CampaignRunResult(BaseModel):
    sent: int
    skipped: int
    failed: int
    quiet_hours: bool = False


class CouponOut(BaseModel):
    id: UUID
    code: str
    offer: str
    customer_name: str
    customer_phone: str
    expires_at: datetime
    redeemed_at: datetime | None
    already_redeemed: bool = False
    status: str | None = None
    campaign_name: str | None = None

    model_config = {"from_attributes": True}


class RedeemIn(BaseModel):
    code: str = Field(min_length=4, max_length=16)


class ImportJobOut(BaseModel):
    id: UUID
    filename: str
    status: str
    stats: dict | None
    created_at: datetime
    finished_at: datetime | None

    model_config = {"from_attributes": True}


class CampaignAnalytics(BaseModel):
    id: UUID
    name: str
    rule_type: str
    sent: int
    delivered: int
    read: int
    redeemed: int
    redemption_rate: float
    attributed_revenue: float


class AnalyticsSeriesPoint(BaseModel):
    date: date
    sent: int
    redeemed: int


class AnalyticsOut(BaseModel):
    customer_count: int
    active_customers: int
    inactive_customers: int
    repeat_customers: int
    campaigns_sent: int
    coupons_redeemed: int
    attributed_revenue: float
    redemption_rate: float
    campaigns: list[CampaignAnalytics] = []
    series: list[AnalyticsSeriesPoint] = []


class MessageOut(BaseModel):
    id: UUID
    status: str
    provider: str
    created_at: datetime
    customer_name: str
    campaign_name: str
    offer: str
    delivered_at: datetime | None = None
    read_at: datetime | None = None
    error_message: str | None = None

    model_config = {"from_attributes": True}


class MeOut(BaseModel):
    user: UserOut
    restaurant: RestaurantOut


def format_hhmm(value: time | None) -> str | None:
    if value is None:
        return None
    return value.strftime("%H:%M")
