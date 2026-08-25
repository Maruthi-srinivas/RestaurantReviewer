from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, HTTPException, Response, status
from jwt import InvalidTokenError
from sqlalchemy import select

from app.core.config import settings
from app.core.deps import CurrentUser, DbDep
from app.core.security import (
    ACCESS_COOKIE,
    REFRESH_COOKIE,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.restaurant import Restaurant
from app.models.user import User
from app.schemas import LoginIn, MeOut, RegisterIn, RestaurantOut, UserOut
from app.services.restaurants import restaurant_out, seed_default_campaigns, unique_slug

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _set_auth_cookies(response: Response, user: User) -> None:
    access = create_access_token(user.id, user.restaurant_id)
    refresh = create_refresh_token(user.id, user.restaurant_id)
    response.set_cookie(
        ACCESS_COOKIE,
        access,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=settings.access_token_minutes * 60,
        path="/",
    )
    response.set_cookie(
        REFRESH_COOKIE,
        refresh,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=settings.refresh_token_days * 24 * 3600,
        path="/",
    )


def _me(db, user: User) -> MeOut:
    restaurant = db.get(Restaurant, user.restaurant_id)
    return MeOut(user=UserOut.model_validate(user), restaurant=RestaurantOut(**restaurant_out(restaurant)))


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(payload: RegisterIn, db: DbDep, response: Response) -> MeOut:
    existing = db.scalar(select(User).where(User.email == payload.email.lower()))
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    restaurant = Restaurant(
        name=payload.restaurant_name.strip(),
        slug=unique_slug(db, payload.restaurant_name),
        tagline=payload.tagline,
        business_phone=payload.business_phone.strip(),
    )
    db.add(restaurant)
    db.flush()
    user = User(
        restaurant_id=restaurant.id,
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
        role="owner",
    )
    db.add(user)
    seed_default_campaigns(db, restaurant.id)
    db.commit()
    db.refresh(user)
    db.refresh(restaurant)
    _set_auth_cookies(response, user)
    return _me(db, user)


@router.post("/login")
def login(payload: LoginIn, db: DbDep, response: Response) -> MeOut:
    user = db.scalar(select(User).where(User.email == payload.email.lower()))
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    _set_auth_cookies(response, user)
    return _me(db, user)


@router.post("/logout")
def logout(response: Response) -> dict:
    response.delete_cookie(ACCESS_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path="/")
    return {"ok": True}


@router.post("/refresh")
def refresh(
    db: DbDep,
    response: Response,
    refresh_token: Annotated[str | None, Cookie(alias=REFRESH_COOKIE)] = None,
) -> MeOut:
    if not refresh_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = decode_token(refresh_token)
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    if payload.get("typ") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid token")
    user = db.get(User, UUID(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    _set_auth_cookies(response, user)
    return _me(db, user)


@router.get("/me")
def me(user: CurrentUser, db: DbDep) -> MeOut:
    return _me(db, user)
