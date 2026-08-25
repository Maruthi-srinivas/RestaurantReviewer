from datetime import datetime, timedelta, timezone

import httpx
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.crypto import encrypt_secret
from app.main import app
from app.models.campaign import Campaign
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.message import Message
from app.models.restaurant import Restaurant
from app.providers.whatsapp import (
    MetaRetryableError,
    MetaWhatsAppProvider,
    get_whatsapp_provider,
)
from app.services.analytics import analytics_for
from app.services.campaign_engine import evaluate_restaurant
from app.services.coupons import redeem_coupon


def test_provider_defaults_to_mock():
    restaurant = Restaurant(name="Cafe", slug="cafe-mock", business_phone="+9198")
    assert get_whatsapp_provider(restaurant).name == "mock"


def test_provider_uses_meta_when_creds_present():
    restaurant = Restaurant(
        name="Cafe",
        slug="cafe-meta",
        business_phone="+9198",
        whatsapp_phone_number_id="123456",
        whatsapp_access_token=encrypt_secret("secret-token"),
    )
    assert get_whatsapp_provider(restaurant).name == "meta"


def test_meta_send_success_and_retryable():
    provider = MetaWhatsAppProvider(phone_number_id="123456", access_token="tok")

    def ok(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"messages": [{"id": "wamid.abc"}]})

    client = httpx.Client(transport=httpx.MockTransport(ok))
    payload = provider.send_template(
        from_phone="+919800011223",
        to_phone="+919845011111",
        template_name="lapsed_30",
        variables={"name": "Asha", "restaurant": "Demo", "offer": "20%", "code": "ABCD1234"},
        http_client=client,
    )
    assert payload["id"] == "wamid.abc"
    assert payload["provider"] == "meta"

    def busy(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, text="rate limited")

    busy_client = httpx.Client(transport=httpx.MockTransport(busy))
    try:
        provider.send_template(
            from_phone="+919800011223",
            to_phone="+919845011111",
            template_name="lapsed_30",
            variables={"name": "Asha", "restaurant": "Demo", "offer": "20%", "code": "ABCD1234"},
            http_client=busy_client,
        )
        assert False, "expected retryable error"
    except MetaRetryableError:
        pass


def test_webhook_verify_and_status(db_session):
    client = TestClient(app)
    denied = client.get(
        "/api/webhooks/whatsapp",
        params={"hub.mode": "subscribe", "hub.verify_token": "wrong", "hub.challenge": "nope"},
    )
    assert denied.status_code == 403

    ok = client.get(
        "/api/webhooks/whatsapp",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": settings.whatsapp_webhook_verify_token,
            "hub.challenge": "42",
        },
    )
    assert ok.status_code == 200
    assert ok.text == "42"

    restaurant = db_session.query(Restaurant).filter_by(slug="demo").one()
    customer = db_session.query(Customer).filter_by(restaurant_id=restaurant.id).first()
    campaign = db_session.query(Campaign).filter_by(restaurant_id=restaurant.id).first()
    wamid = f"wamid-{int(datetime.now(timezone.utc).timestamp())}"
    message = Message(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        status="sent",
        provider="meta",
        provider_message_id=wamid,
    )
    db_session.add(message)
    db_session.commit()

    posted = client.post(
        "/api/webhooks/whatsapp",
        json={
            "entry": [
                {
                    "changes": [
                        {"value": {"statuses": [{"id": wamid, "status": "delivered"}]}}
                    ]
                }
            ]
        },
    )
    assert posted.status_code == 200
    db_session.expire_all()
    updated = db_session.get(Message, message.id)
    assert updated.status == "delivered"
    assert updated.delivered_at is not None

    client.post(
        "/api/webhooks/whatsapp",
        json={"entry": [{"changes": [{"value": {"statuses": [{"id": wamid, "status": "read"}]}}]}]},
    )
    db_session.expire_all()
    updated = db_session.get(Message, message.id)
    assert updated.status == "read"


def test_quiet_hours_skip_beat_not_manual(db_session):
    client = TestClient(app)
    email = f"quiet-{int(datetime.now(timezone.utc).timestamp())}@example.com"
    registered = client.post(
        "/api/v1/auth/register",
        json={
            "restaurant_name": "Quiet Hours Cafe",
            "business_phone": "+919811100099",
            "email": email,
            "password": "CafePass123",
        },
    )
    assert registered.status_code == 201, registered.text
    patched = client.patch(
        "/api/v1/restaurants/me",
        json={"quiet_hours_start": "00:00", "quiet_hours_end": "23:59"},
    )
    assert patched.status_code == 200, patched.text

    db_session.expire_all()
    restaurant = db_session.query(Restaurant).filter_by(slug=registered.json()["restaurant"]["slug"]).one()
    db_session.add(
        Customer(
            restaurant_id=restaurant.id,
            name="Lapsed Guest",
            phone=f"98{int(datetime.now(timezone.utc).timestamp()) % 100000000:08d}"[:10],
            consent=True,
            source="qr",
        )
    )
    db_session.commit()
    db_session.refresh(restaurant)

    beat = evaluate_restaurant(db_session, restaurant, ignore_weekday=False, trigger="beat")
    assert beat["quiet_hours"] is True
    assert beat["sent"] == 0

    restaurant = db_session.get(Restaurant, restaurant.id)
    manual = evaluate_restaurant(db_session, restaurant, ignore_weekday=True, trigger="manual")
    assert manual["quiet_hours"] is False
    assert manual["sent"] >= 1


def test_analytics_includes_campaigns_and_series(db_session):
    restaurant = db_session.query(Restaurant).filter_by(slug="demo").one()
    stats = analytics_for(db_session, restaurant.id)
    assert "campaigns" in stats
    assert len(stats["series"]) == 30
    client = TestClient(app)
    client.post("/api/v1/auth/login", json={"email": settings.seed_email, "password": settings.seed_password})
    response = client.get("/api/v1/analytics")
    assert response.status_code == 200
    body = response.json()
    assert len(body["series"]) == 30
    assert isinstance(body["campaigns"], list)


def test_expired_coupon_cannot_redeem(db_session):
    restaurant = db_session.query(Restaurant).filter_by(slug="demo").one()
    customer = db_session.query(Customer).filter_by(restaurant_id=restaurant.id).first()
    campaign = db_session.query(Campaign).filter_by(restaurant_id=restaurant.id).first()
    code = f"E{int(datetime.now(timezone.utc).timestamp()) % 10000000:07d}"[:8]
    coupon = Coupon(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        code=code,
        offer="Too late",
        expires_at=datetime.now(timezone.utc) - timedelta(days=1),
    )
    db_session.add(coupon)
    db_session.commit()
    try:
        redeem_coupon(db_session, restaurant.id, code)
        assert False, "expired coupon should not redeem"
    except ValueError as exc:
        assert "expired" in str(exc).lower()


def test_access_token_never_returned():
    client = TestClient(app)
    email = f"tok-{int(datetime.now(timezone.utc).timestamp())}@example.com"
    registered = client.post(
        "/api/v1/auth/register",
        json={
            "restaurant_name": "Token Cafe",
            "business_phone": "+919822233344",
            "email": email,
            "password": "CafePass123",
        },
    )
    assert registered.status_code == 201
    patched = client.patch(
        "/api/v1/restaurants/me",
        json={
            "whatsapp_phone_number_id": "999111",
            "whatsapp_account_id": "waba-1",
            "whatsapp_access_token": "super-secret-token-value",
        },
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["whatsapp_connected"] is True
    assert "whatsapp_access_token" not in patched.json()
    assert "super-secret-token-value" not in patched.text
    me = client.get("/api/v1/auth/me")
    assert "whatsapp_access_token" not in me.json()["restaurant"]
    assert "super-secret-token-value" not in me.text
    again = client.get("/api/v1/restaurants/me")
    assert again.json()["whatsapp_connected"] is True
    assert "whatsapp_access_token" not in again.json()
