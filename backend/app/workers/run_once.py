from app.db.session import SessionLocal
from app.services.campaign_engine import evaluate_all


def main() -> None:
    db = SessionLocal()
    try:
        created = evaluate_all(db, ignore_weekday=True, trigger="manual")
        print(f"created {created} offers")
    finally:
        db.close()


if __name__ == "__main__":
    main()
