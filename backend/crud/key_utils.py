"""
Centralized UUID Key validation and resolution utilities.

All public-facing entity keys (UUIDs) are validated and resolved through this module.
"""

import uuid
from typing import Type, TypeVar

from fastapi import HTTPException
from sqlalchemy.orm import Session

T = TypeVar("T")


def validate_key(key: str) -> uuid.UUID:
    """Validate that a string is a valid UUID format.

    Raises HTTPException 422 if the format is invalid.
    """
    try:
        return uuid.UUID(key)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=422, detail="無効なキー形式です")


def resolve_key(
    db: Session, model_class: Type[T], key_column, key: str, for_update: bool = False
) -> T:
    """Validate UUID format and look up the entity by its key column.

    Returns the model instance or raises HTTPException 404.
    Pass for_update=True to issue SELECT ... FOR UPDATE (pessimistic lock).
    """
    validate_key(key)
    query = db.query(model_class).filter(key_column == key)
    if for_update:
        query = query.with_for_update()
    instance = query.first()
    if not instance:
        raise HTTPException(status_code=404, detail="リソースが見つかりません")
    return instance


def resolve_keys_batch(
    db: Session, model_class: Type[T], key_column, id_column, internal_ids: list[int]
) -> dict[int, str]:
    """Batch resolve internal IDs to UUID key strings.

    Returns a dict mapping internal_id -> key_string.
    Used for list responses that need to convert FK int arrays to UUID arrays.
    """
    if not internal_ids:
        return {}
    rows = db.query(id_column, key_column).filter(id_column.in_(internal_ids)).all()
    return {row[0]: row[1] for row in rows}
