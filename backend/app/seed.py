from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models.customer import Customer
from app.models.restaurant import Restaurant
from app.models.user import User
from app.models.visit import Visit
from app.services.restaurants import seed_default_campaigns


def seed_if_empty(db: Session) -> None:
    if db.scalar(select(User).where(User.email == settings.seed_email)):
        return

    restaurant = Restaurant(
        name="Demo Kitchen",
        slug="demo",
        tagline="Warm plates. Familiar number. Come back soon.",
        business_phone="+919800011223",
        primary_color="#C45C26",
        secondary_color="#1F3D2B",
        font_choice="plus-jakarta",
        timezone="Asia/Kolkata",
        high_spender_threshold=5000,
    )
    db.add(restaurant)
    db.flush()
    db.add(
        User(
            restaurant_id=restaurant.id,
            email=settings.seed_email,
            hashed_password=hash_password(settings.seed_password),
            role="owner",
        )
    )
    seed_default_campaigns(db, restaurant.id)

    today = date.today()
    people = [
        ("Asha Rao", "9845011111", today.replace(year=1992), "Masala dosa", True, "qr"),
        ("Vikram Shah", "9845011112", date(1988, 3, 12), "Butter chicken", True, "csv"),
        ("Meera Iyer", "9845011113", date(1995, 7, 4), "Filter coffee", True, "csv"),
        ("Arun Patel", "9845011114", date(1980, 11, 22), "Biryani", True, "csv"),
        ("Nina Kapoor", "9845011115", date(1999, 1, 8), "Paneer tikka", True, "qr"),
        ("Rohit Das", "9845011116", date(1991, 5, 19), "Mutton keema", True, "csv"),
        ("Sana Ali", "9845011117", date(1996, 9, 30), "Hyderabadi haleem", True, "csv"),
        ("Dev Krishnan", "9845011118", date(1985, 2, 14), "Appam stew", False, "csv"),
        ("Priya Nair", "9845011119", date(1993, 12, 1), "Puttu kadala", True, "qr"),
        ("Imran Khan", "9845011120", date(1978, 6, 18), "Seekh kebab", True, "csv"),
        ("Leela Menon", "9845011121", date(2000, 4, 3), "Idli sambar", True, "csv"),
        ("Farah Qureshi", "9845011122", date(1989, 8, 27), "Nalli nihari", True, "csv"),
        ("Joseph Dsouza", "9845011123", date(1982, 10, 9), "Pork vindaloo", True, "csv"),
        ("Kavya Reddy", "9845011124", date(1997, 3, 21), "Gongura chicken", True, "qr"),
        ("Sameer Joshi", "9845011125", date(1990, 7, 11), "Misal pav", True, "csv"),
        ("Ananya Bose", "9845011126", date(1994, 2, 2), "Kosha mangsho", True, "csv"),
        ("Hari Subramanian", "9845011127", date(1975, 5, 5), "Chettinad chicken", True, "csv"),
        ("Tara Gill", "9845011128", date(1998, 11, 16), "Sarson da saag", False, "csv"),
        ("Omar Sheikh", "9845011129", date(1986, 1, 29), "Galouti kebab", True, "csv"),
        ("Diya Banerjee", "9845011130", today, "Rasgulla", True, "qr"),
    ]

    customers: list[Customer] = []
    for name, phone, birthday, dish, consent, source in people:
        customer = Customer(
            restaurant_id=restaurant.id,
            name=name,
            phone=phone,
            birthday=birthday,
            favorite_dish=dish,
            source=source,
            consent=consent,
        )
        db.add(customer)
        db.flush()
        customers.append(customer)

    # High spender + frequent + recent
    for days_ago, amount in ((2, 1800), (8, 2200), (15, 1600), (21, 900)):
        db.add(Visit(customer_id=customers[0].id, visit_date=today - timedelta(days=days_ago), amount=amount, items=["Masala dosa"]))
    # Lapsed 30+ days
    db.add(Visit(customer_id=customers[1].id, visit_date=today - timedelta(days=45), amount=750, items=["Butter chicken"]))
    db.add(Visit(customer_id=customers[2].id, visit_date=today - timedelta(days=62), amount=430, items=["Filter coffee"]))
    # Frequent
    for days_ago in (1, 6, 12, 18, 24):
        db.add(Visit(customer_id=customers[3].id, visit_date=today - timedelta(days=days_ago), amount=640, items=["Biryani"]))
    # Weekend regular
    friday = today
    while friday.weekday() != 4:
        friday -= timedelta(days=1)
    db.add(Visit(customer_id=customers[4].id, visit_date=friday - timedelta(days=7), amount=890, items=["Paneer tikka"]))
    db.add(Visit(customer_id=customers[4].id, visit_date=friday - timedelta(days=14), amount=910, items=["Paneer tikka"]))
    db.add(Visit(customer_id=customers[4].id, visit_date=friday, amount=1020, items=["Paneer tikka"]))
    # Mix of recent one-offs
    for idx, days_ago, amount in (
        (5, 4, 560),
        (6, 11, 780),
        (9, 3, 2100),
        (10, 9, 340),
        (11, 40, 1500),
        (12, 7, 670),
        (14, 2, 540),
        (15, 16, 880),
        (16, 5, 4300),
        (18, 33, 1200),
        (19, 1, 250),
    ):
        db.add(
            Visit(
                customer_id=customers[idx].id,
                visit_date=today - timedelta(days=days_ago),
                amount=amount,
                items=[customers[idx].favorite_dish],
            )
        )
    db.commit()
    print("seeded demo restaurant owner@demo.local")


def main() -> None:
    db = SessionLocal()
    try:
        seed_if_empty(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
