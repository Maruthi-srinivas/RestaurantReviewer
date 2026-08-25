from uuid import UUID

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.core.deps import CurrentUser, DbDep
from app.models.import_job import ImportJob
from app.schemas import ImportJobOut
from app.services.importer import process_import
from app.services.storage import put_bytes, unique_key
from app.workers.tasks import process_import_job

router = APIRouter(prefix="/api/v1/imports", tags=["imports"])


@router.post("", status_code=202)
async def create_import(user: CurrentUser, db: DbDep, file: UploadFile = File(...)) -> ImportJobOut:
    name = file.filename or "upload.csv"
    if not name.lower().endswith((".csv", ".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Upload a CSV or Excel file")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="File is empty")
    key = unique_key(f"imports/{user.restaurant_id}", name)
    put_bytes(key, data, file.content_type or "application/octet-stream")
    job = ImportJob(
        restaurant_id=user.restaurant_id,
        filename=name,
        object_key=key,
        status="queued",
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        process_import_job.delay(str(job.id))
    except Exception:
        process_import(db, job.id)
        db.refresh(job)
    return ImportJobOut.model_validate(job)


@router.get("")
def list_imports(user: CurrentUser, db: DbDep) -> list[ImportJobOut]:
    from sqlalchemy import select

    rows = db.scalars(
        select(ImportJob)
        .where(ImportJob.restaurant_id == user.restaurant_id)
        .order_by(ImportJob.created_at.desc())
        .limit(20)
    ).all()
    return [ImportJobOut.model_validate(r) for r in rows]


@router.get("/{job_id}")
def get_import(job_id: UUID, user: CurrentUser, db: DbDep) -> ImportJobOut:
    job = db.get(ImportJob, job_id)
    if not job or job.restaurant_id != user.restaurant_id:
        raise HTTPException(status_code=404, detail="Import not found")
    return ImportJobOut.model_validate(job)
