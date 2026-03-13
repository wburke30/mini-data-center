from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.account import AccountCreate, AccountRead, AccountUpdate
from app.services.account_service import account_service

router = APIRouter()


@router.post("/", response_model=AccountRead, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: Session = Depends(get_db)) -> AccountRead:
    return account_service.create(db, obj_in=payload)


@router.get("/", response_model=list[AccountRead])
def list_accounts(db: Session = Depends(get_db)) -> list[AccountRead]:
    return account_service.get_multi(db)


@router.get("/{account_id}", response_model=AccountRead)
def get_account(account_id: int, db: Session = Depends(get_db)) -> AccountRead:
    obj = account_service.get(db, account_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    return obj


@router.patch("/{account_id}", response_model=AccountRead)
def update_account(
    account_id: int, payload: AccountUpdate, db: Session = Depends(get_db)
) -> AccountRead:
    obj = account_service.get(db, account_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
    return account_service.update(db, db_obj=obj, obj_in=payload)


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(account_id: int, db: Session = Depends(get_db)) -> None:
    obj = account_service.delete(db, obj_id=account_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Account not found")
