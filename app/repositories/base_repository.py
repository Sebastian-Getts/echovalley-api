"""
Base repository class
"""
from typing import Generic, TypeVar, Type, Optional, List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

ModelType = TypeVar("ModelType")


class BaseRepository(Generic[ModelType]):
    """Base repository with common CRUD operations"""

    def __init__(self, model: Type[ModelType], db: Session):
        self.model = model
        self.db = db

    def get(self, id: int) -> Optional[ModelType]:
        """Get a single record by ID"""
        return self.db.query(self.model).filter(self.model.id == id).first()

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None,
        order_by: Optional[List] = None
    ) -> List[ModelType]:
        """Get all records with optional filters and pagination"""
        query = self.db.query(self.model)

        if filters:
            conditions = []
            for key, value in filters.items():
                if value is not None:
                    if hasattr(self.model, key):
                        conditions.append(getattr(self.model, key) == value)
            if conditions:
                query = query.filter(and_(*conditions))

        if order_by:
            query = query.order_by(*order_by)

        return query.offset(skip).limit(limit).all()

    def count(self, filters: Optional[Dict[str, Any]] = None) -> int:
        """Count records with optional filters"""
        query = self.db.query(self.model)

        if filters:
            conditions = []
            for key, value in filters.items():
                if value is not None:
                    if hasattr(self.model, key):
                        conditions.append(getattr(self.model, key) == value)
            if conditions:
                query = query.filter(and_(*conditions))

        return query.count()

    def create(self, obj_data: Dict[str, Any]) -> ModelType:
        """Create a new record"""
        db_obj = self.model(**obj_data)
        self.db.add(db_obj)
        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def update(self, id: int, obj_data: Dict[str, Any]) -> Optional[ModelType]:
        """Update a record"""
        db_obj = self.get(id)
        if not db_obj:
            return None

        for key, value in obj_data.items():
            if hasattr(db_obj, key):
                setattr(db_obj, key, value)

        self.db.commit()
        self.db.refresh(db_obj)
        return db_obj

    def delete(self, id: int) -> bool:
        """Delete a record"""
        db_obj = self.get(id)
        if not db_obj:
            return False

        self.db.delete(db_obj)
        self.db.commit()
        return True
