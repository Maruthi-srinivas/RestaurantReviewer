from fastapi import APIRouter

from app.api.v1 import analytics, auth, campaigns, coupons, customers, imports, public, restaurants, webhooks

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(restaurants.router)
api_router.include_router(customers.router)
api_router.include_router(imports.router)
api_router.include_router(public.router)
api_router.include_router(campaigns.router)
api_router.include_router(coupons.router)
api_router.include_router(analytics.router)
api_router.include_router(webhooks.router)
