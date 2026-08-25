import pytest

from app.db.session import SessionLocal
from app.main import app


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
