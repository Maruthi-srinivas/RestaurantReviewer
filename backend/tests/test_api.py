from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.main import app
from app.models.campaign import Campaign
from app.models.coupon import Coupon
from app.models.customer import Customer
from app.models.restaurant import Restaurant
from app.services.coupons import redeem_coupon


def test_health():
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["ok"] is True


def test_register_login_and_me():
    client = TestClient(app)
    email = f"unit-{int(datetime.now(timezone.utc).timestamp())}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "restaurant_name": "Unit Cafe",
            "business_phone": "+919811122233",
            "email": email,
            "password": "CafePass123",
        },
    )
    assert response.status_code == 201, response.text
    assert "unit-cafe" in response.json()["restaurant"]["slug"]
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["user"]["email"] == email


def test_guest_register_requires_consent():
    client = TestClient(app)
    response = client.post(
        "/api/public/restaurants/demo/register",
        json={"name": "Guest", "phone": "9998887776", "consent": False},
    )
    assert response.status_code == 400


def test_redeem_is_idempotent(db_session):
    restaurant = db_session.query(Restaurant).filter_by(slug="demo").one()
    customer = db_session.query(Customer).filter_by(restaurant_id=restaurant.id).first()
    campaign = db_session.query(Campaign).filter_by(restaurant_id=restaurant.id).first()
    code = f"T{int(datetime.now(timezone.utc).timestamp()) % 10000000:07d}"[:8]
    coupon = Coupon(
        restaurant_id=restaurant.id,
        customer_id=customer.id,
        campaign_id=campaign.id,
        code=code,
        offer="Free dessert",
        expires_at=datetime.now(timezone.utc) + timedelta(days=7),
    )
    db_session.add(coupon)
    db_session.commit()

    first, already_first = redeem_coupon(db_session, restaurant.id, code.lower())
    second, already_second = redeem_coupon(db_session, restaurant.id, code)
    assert already_first is False
    assert already_second is True
    assert first.redeemed_at is not None
    assert second.redeemed_at == first.redeemed_at
