from datetime import date, datetime, timezone
from io import BytesIO
from uuid import UUID

import pandas as pd
from dateutil import parser as date_parser
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.import_job import ImportJob
from app.models.visit import Visit
from app.services.phones import normalize_phone
from app.services.storage import get_minio, put_bytes
from app.core.config import settings


HEADER_ALIASES = {
    "name": {"name", "customer", "customer_name", "full_name"},
    "phone": {"phone", "mobile", "phone_number", "whatsapp", "contact"},
    "birthday": {"birthday", "dob", "date_of_birth", "birthdate"},
    "favorite_dish": {"favorite_dish", "favourite_dish", "favorite_food", "favourite_food", "favorite"},
    "consent": {"consent", "whatsapp_consent", "opt_in", "optin"},
    "visit_date": {"visit_date", "date", "visited_on"},
    "amount": {"amount", "spend", "total", "bill"},
    "items": {"items", "dishes", "order"},
}


def _norm_header(value: str) -> str:
    return str(value).strip().lower().replace(" ", "_")


def _map_headers(columns: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for col in columns:
        key = _norm_header(col)
        for field, aliases in HEADER_ALIASES.items():
            if key in aliases:
                mapping[field] = col
    return mapping


def _parse_bool(value) -> bool | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "y", "opt-in", "optin"}:
        return True
    if text in {"0", "false", "no", "n"}:
        return False
    return None


def _parse_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date_parser.parse(str(value), dayfirst=True).date()
    except (ValueError, OverflowError, TypeError):
        return None


def _parse_amount(value) -> float | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    try:
        return float(str(value).replace(",", "").strip())
    except ValueError:
        return None


def _empty(value) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and pd.isna(value):
        return True
    return str(value).strip() == ""


def merge_customer(existing: Customer, *, name: str, birthday, favorite_dish, consent: bool | None) -> None:
    """CSV fills blanks. Existing true consent is never turned off."""
    if not existing.name and name:
        existing.name = name
    elif name and existing.source == "csv":
        existing.name = name
    if existing.birthday is None and birthday:
        existing.birthday = birthday
    if not existing.favorite_dish and favorite_dish:
        existing.favorite_dish = favorite_dish
    if consent is True:
        existing.consent = True
    elif consent is False and existing.consent is not True:
        existing.consent = False


def process_import(db: Session, job_id: UUID) -> None:
    job = db.get(ImportJob, job_id)
    if not job:
        return
    job.status = "processing"
    db.commit()

    client = get_minio()
    response = client.get_object(settings.minio_bucket, job.object_key)
    try:
        data = response.read()
    finally:
        response.close()
        response.release_conn()

    try:
        if job.filename.lower().endswith((".xlsx", ".xls")):
            frame = pd.read_excel(BytesIO(data))
        else:
            frame = pd.read_csv(BytesIO(data))
    except Exception as exc:
        job.status = "failed"
        job.stats = {"error": f"Could not parse file: {exc}"}
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        return

    mapping = _map_headers(list(frame.columns))
    if "name" not in mapping or "phone" not in mapping:
        job.status = "failed"
        job.stats = {"error": "File must include name and phone columns"}
        job.finished_at = datetime.now(timezone.utc)
        db.commit()
        return

    created = 0
    updated = 0
    visits_added = 0
    errors: list[dict] = []

    for index, row in frame.iterrows():
        row_num = int(index) + 2
        raw_name = row.get(mapping["name"])
        raw_phone = row.get(mapping["phone"])
        name = "" if _empty(raw_name) else str(raw_name).strip()
        phone = normalize_phone(None if _empty(raw_phone) else str(raw_phone))
        if not name or not phone:
            errors.append({"row": row_num, "error": "Name and a valid phone are required"})
            continue

        birthday = _parse_date(row.get(mapping["birthday"])) if "birthday" in mapping else None
        favorite = None
        if "favorite_dish" in mapping and not _empty(row.get(mapping["favorite_dish"])):
            favorite = str(row.get(mapping["favorite_dish"])).strip()
        consent = _parse_bool(row.get(mapping["consent"])) if "consent" in mapping else None

        existing = db.scalar(
            select(Customer).where(
                Customer.restaurant_id == job.restaurant_id,
                Customer.phone == phone,
            )
        )
        if existing:
            merge_customer(
                existing,
                name=name,
                birthday=birthday,
                favorite_dish=favorite,
                consent=consent,
            )
            customer = existing
            updated += 1
        else:
            customer = Customer(
                restaurant_id=job.restaurant_id,
                name=name,
                phone=phone,
                birthday=birthday,
                favorite_dish=favorite,
                source="csv",
                consent=bool(consent) if consent is not None else False,
            )
            db.add(customer)
            db.flush()
            created += 1

        visit_date = _parse_date(row.get(mapping["visit_date"])) if "visit_date" in mapping else None
        amount = _parse_amount(row.get(mapping["amount"])) if "amount" in mapping else None
        items = None
        if "items" in mapping and not _empty(row.get(mapping["items"])):
            items = [part.strip() for part in str(row.get(mapping["items"])).split(",") if part.strip()]
        if visit_date is not None:
            db.add(
                Visit(
                    customer_id=customer.id,
                    visit_date=visit_date,
                    amount=amount or 0,
                    items=items,
                )
            )
            visits_added += 1

    stats = {
        "created": created,
        "updated": updated,
        "visits_added": visits_added,
        "errors": len(errors),
        "error_rows": errors[:200],
    }
    if errors:
        report = "row,error\n" + "\n".join(f"{e['row']},{e['error']}" for e in errors)
        key = f"imports/{job.restaurant_id}/{job.id}-errors.csv"
        put_bytes(key, report.encode("utf-8"), "text/csv")
        job.error_report_key = key

    job.stats = stats
    job.status = "completed"
    job.finished_at = datetime.now(timezone.utc)
    db.commit()
