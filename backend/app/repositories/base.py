"""Generic repository base with CRUD primitives used by all domain repos."""
from typing import Any, Generic, Optional, Sequence, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class BaseRepository(Generic[ModelT]):
    model: type[ModelT]

    def __init__(self, db: Session):
        self.db = db

    def create(self, **kwargs) -> ModelT:
        obj = self.model(**kwargs)
        self.db.add(obj)
        self.db.flush()
        return obj

    def get(self, obj_id: int) -> Optional[ModelT]:
        return self.db.get(self.model, obj_id)

    def get_by(self, **kwargs) -> Optional[ModelT]:
        stmt = select(self.model).filter_by(**kwargs)
        return self.db.execute(stmt).scalars().first()

    def list(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
        order_by: Any = None,
        filters: Optional[dict] = None,
    ) -> Sequence[ModelT]:
        stmt: Select = select(self.model)
        if filters:
            stmt = stmt.filter_by(**filters)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        return self.db.execute(stmt.offset(offset).limit(limit)).scalars().all()

    def count(self, filters: Optional[dict] = None) -> int:
        stmt = select(func.count()).select_from(self.model)
        if filters:
            stmt = stmt.filter_by(**filters)
        return self.db.execute(stmt).scalar_one()

    def update(self, obj: ModelT, **fields) -> ModelT:
        for key, value in fields.items():
            if value is not None or key in ("status", "notes", "resolution_note"):
                setattr(obj, key, value)
        self.db.flush()
        return obj

    def delete(self, obj: ModelT) -> None:
        self.db.delete(obj)
        self.db.flush()
