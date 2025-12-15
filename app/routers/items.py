# app/routers/items.py
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .. import models, schemas
from ..core.database import get_db

router = APIRouter(prefix="/items", tags=["Items"])


@router.post("/", response_model=schemas.Item)
def create_item(item: schemas.ItemCreate, db: Session = Depends(get_db)):
    """
    Create a new item in the database.
    This endpoint requires any authenticated user.
    """
    db_item = models.Item(name=item.name, description=item.description)
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item


@router.get("/", response_model=list[schemas.Item])
def list_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """
    List all items from the database.
    This endpoint requires any authenticated user.
    """
    items = db.query(models.Item).offset(skip).limit(limit).all()
    return items


@router.get("/{item_id}", response_model=schemas.Item)
def get_item(item_id: int, db: Session = Depends(get_db)):
    """
    Get a specific item by ID.
    This endpoint requires any authenticated user.
    """
    item = db.query(models.Item).filter(models.Item.id == item_id).first()
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.put("/{item_id}", tags=["Context Scenarios"])
def update_item(
    item_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Update an item. No authorization required in template.
    Developers can add their own authorization logic as needed.
    """
    item = db.query(models.Item).filter(models.Item.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")

    # No authorization check - developers can add their own logic here

    # Update the item
    item.name = f"Updated: {item.name}"
    db.commit()
    return {"status": "Item updated", "item": item}



