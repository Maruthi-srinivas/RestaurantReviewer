from uuid import UUID

from app.db.session import SessionLocal
from app.providers.whatsapp import MetaRetryableError
from app.services.campaign_engine import evaluate_all
from app.services.importer import process_import
from app.workers.celery_app import celery


@celery.task(name="app.workers.tasks.process_import_job")
def process_import_job(job_id: str) -> None:
    db = SessionLocal()
    try:
        process_import(db, UUID(job_id))
    finally:
        db.close()


@celery.task(
    bind=True,
    name="app.workers.tasks.evaluate_all_campaigns",
    autoretry_for=(MetaRetryableError,),
    retry_backoff=True,
    retry_kwargs={"max_retries": 5},
)
def evaluate_all_campaigns(_self) -> int:
    db = SessionLocal()
    try:
        return evaluate_all(db, trigger="beat")
    finally:
        db.close()
