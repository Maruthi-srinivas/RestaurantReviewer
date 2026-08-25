from fastapi import APIRouter

from app.core.deps import CurrentUser, DbDep
from app.schemas import AnalyticsOut
from app.services.analytics import analytics_for

router = APIRouter(prefix="/api/v1/analytics", tags=["analytics"])


@router.get("")
def get_analytics(user: CurrentUser, db: DbDep) -> AnalyticsOut:
    return AnalyticsOut(**analytics_for(db, user.restaurant_id))
