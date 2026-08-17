from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.deps import CurrentUser, DbDep, require_permission
from app.models.user import User
from app.core.security import hash_password
from app.repositories.domain import UserRepository
from app.schemas.auth import UserCreate, UserOut, UserUpdate
from app.schemas.common import Message, Page, paginate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=Page[UserOut])
def list_users(
    db: DbDep,
    _: User = Depends(require_permission("users.manage")),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    role: Optional[str] = None,
    q: Optional[str] = None,
):
    repo = UserRepository(db)
    total = repo.count({"role": role} if role else None)
    users = repo.list(offset=(page - 1) * page_size, limit=page_size, filters={"role": role} if role else None,
                      order_by=UserRepository.model.created_at.desc())
    if q:
        users = [u for u in users if q.lower() in (u.full_name + u.email + u.username).lower()]
    return paginate([UserOut.model_validate(u) for u in users], total, page, page_size)


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: DbDep, admin: User = Depends(require_permission("users.manage"))):
    repo = UserRepository(db)
    if repo.get_by(username=payload.username) or repo.get_by(email=payload.email):
        raise HTTPException(status.HTTP_409_CONFLICT, "Username or email already exists")
    user = repo.create(
        email=payload.email,
        username=payload.username,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role=payload.role,
        department=payload.department,
        title=payload.title,
        phone=payload.phone,
    )
    db.commit()
    return UserOut.model_validate(user)


@router.get("/{user_id}", response_model=UserOut)
def get_user(user_id: int, db: DbDep, _: User = Depends(require_permission("users.manage"))):
    user = UserRepository(db).get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    return UserOut.model_validate(user)


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int, payload: UserUpdate, db: DbDep, _: User = Depends(require_permission("users.manage"))
):
    repo = UserRepository(db)
    user = repo.get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    repo.update(user, **payload.model_dump(exclude_unset=True))
    db.commit()
    return UserOut.model_validate(user)


@router.delete("/{user_id}", response_model=Message)
def delete_user(user_id: int, db: DbDep, admin: User = Depends(require_permission("users.manage"))):
    if admin.id == user_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete your own account")
    repo = UserRepository(db)
    user = repo.get(user_id)
    if not user:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")
    repo.delete(user)
    db.commit()
    return Message(message="User deleted")
