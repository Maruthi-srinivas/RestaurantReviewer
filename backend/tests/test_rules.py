from datetime import date

from app.services.campaign_engine import birthday_in_window
from app.services.importer import merge_customer
from app.services.phones import normalize_phone
from app.models.customer import Customer


def test_normalize_phone_digits_and_plus():
    assert normalize_phone("98450 11111") == "9845011111"
    assert normalize_phone("+91 98450-11111") == "+919845011111"
    assert normalize_phone("123") is None
    assert normalize_phone("") is None


def test_birthday_window_wraps_and_matches():
    today = date(2026, 8, 25)
    assert birthday_in_window(date(1992, 8, 25), today, 1)
    assert birthday_in_window(date(1992, 8, 26), today, 1)
    assert birthday_in_window(date(1992, 8, 24), today, 1)
    assert not birthday_in_window(date(1992, 8, 20), today, 1)
    assert not birthday_in_window(None, today, 1)


def test_merge_keeps_true_consent_and_fills_blanks():
    existing = Customer(
        name="Old",
        phone="9845011111",
        birthday=None,
        favorite_dish=None,
        source="qr",
        consent=True,
    )
    merge_customer(existing, name="CSV Name", birthday=date(1990, 1, 1), favorite_dish="Dosa", consent=False)
    assert existing.consent is True
    assert existing.name == "Old"
    assert existing.birthday == date(1990, 1, 1)
    assert existing.favorite_dish == "Dosa"


def test_coupon_code_length():
    from app.services.restaurants import coupon_code

    code = coupon_code()
    assert len(code) == 8
    assert code.isalnum()
