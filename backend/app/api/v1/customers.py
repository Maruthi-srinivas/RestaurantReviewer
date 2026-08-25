from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, DbDep
from app.models.customer import Customer
from app.models.visit import Visit
from app.schemas import CustomerDetailOut, CustomerOut, VisitOut
from app.services.phones import normalize_phone

router = APIRouter(prefix="/api/v1/customers", tags=["customers"])


def _stats(db: Session, customer: Customer) -> dict:
    visit_count = db.scalar(select(func.count()).select_from(Visit).where(Visit.customer_id == customer.id)) or 0
    total = db.scalar(select(func.coalesce(func.sum(Visit.amount), 0)).where(Visit.customer_id == customer.id)) or 0
    last = db.scalar(select(func.max(Visit.visit_date)).where(Visit.customer_id == customer.id))
    return {
        "visit_count": int(visit_count),
        "total_spend": float(total),
        "last_visit": last,
    }


def _to_out(db: Session, customer: Customer) -> CustomerOut:
    return CustomerOut(
        id=customer.id,
        name=customer.name,
        phone=customer.phone,
        birthday=customer.birthday,
        favorite_dish=customer.favorite_dish,
        source=customer.source,
        consent=customer.consent,
        created_at=customer.created_at,
        **_stats(db, customer),
    )


@router.get("")
def list_customers(
    user: CurrentUser,
    db: DbDep,
    q: str | None = None,
    consent: bool | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(40, ge=1, le=100),
) -> dict:
    stmt = select(Customer).where(Customer.restaurant_id == user.restaurant_id)
    if q:
        like = f"%{q.strip()}%"
        phone = normalize_phone(q) or q.strip()
        stmt = stmt.where((Customer.name.ilike(like)) | (Customer.phone.ilike(f"%{phone}%")))
    if consent is not None:
        stmt = stmt.where(Customer.consent.is_(consent))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Customer.created_at.desc()).offset(offset).limit(limit)).all()
    return {"total": int(total), "items": [_to_out(db, c) for c in rows]}


@router.get("/{customer_id}")
def get_customer(customer_id: UUID, user: CurrentUser, db: DbDep) -> CustomerDetailOut:
    customer = db.get(Customer, customer_id)
    if not customer or customer.restaurant_id != user.restaurant_id:
        raise HTTPException(status_code=404, detail="Customer not found")
    visits = db.scalars(
        select(Visit).where(Visit.customer_id == customer.id).order_by(Visit.visit_date.desc())
    ).all()
    base = _to_out(db, customer)
    return CustomerDetailOut(
        **base.model_dump(),
        visits=[VisitOut.model_validate(v) for v in visits],
    )
