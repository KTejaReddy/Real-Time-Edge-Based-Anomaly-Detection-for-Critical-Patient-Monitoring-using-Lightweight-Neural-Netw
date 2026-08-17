from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.deps import CurrentUser, DbDep
from app.core.rbac import permissions_for_role
from app.core.security import create_access_token, create_refresh_token, decode_token, hash_password, verify_password
from app.repositories.domain import UserRepository
from app.schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse, UserOut
from app.schemas.common import Message

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbDep):
    repo = UserRepository(db)
    user = repo.get_by(username=payload.username)
    if not user or not verify_password(payload.password, user.password_hash):
        # also allow login by email
        user = repo.get_by(email=payload.username)
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid username or password")
    if not user.is_active:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Account disabled")
    user.last_login_at = datetime.utcnow().replace(tzinfo=None)
    db.commit()
    out = UserOut.model_validate(user).model_dump()
    out["permissions"] = permissions_for_role(user.role)
    return TokenResponse(
        access_token=create_access_token(str(user.id), {"role": user.role}),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserOut(**out),
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: dict, db: DbDep):
    from app.schemas.auth import RefreshRequest

    req = RefreshRequest(**payload)
    try:
        data = decode_token(req.refresh_token)
    except Exception:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    repo = UserRepository(db)
    user = repo.get(int(data["sub"]))
    if not user or not user.is_active:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid refresh token")
    return TokenResponse(
        access_token=create_access_token(str(user.id), {"role": user.role}),
        refresh_token=create_refresh_token(str(user.id)),
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    out = UserOut.model_validate(user).model_dump()
    out["permissions"] = permissions_for_role(user.role)
    return UserOut(**out)


@router.post("/change-password", response_model=Message)
def change_password(payload: ChangePasswordRequest, user: CurrentUser, db: DbDep):
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect")
    user.password_hash = hash_password(payload.new_password)
    db.commit()
    return Message(message="Password updated")


@router.get("/permissions", response_model=dict)
def permission_matrix():
    from app.core.rbac import PERMISSIONS, Role, ROLE_LABELS

    return {
        "roles": [{"key": r.value, "label": ROLE_LABELS[r]} for r in Role],
        "permissions": {k: sorted([r.value for r in v]) for k, v in PERMISSIONS.items()},
    }
