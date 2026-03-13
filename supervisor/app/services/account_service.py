from app.models.account import Account
from app.schemas.account import AccountCreate, AccountUpdate
from app.services.crud_base import CRUDBase


class AccountService(CRUDBase[Account, AccountCreate, AccountUpdate]):
    pass


account_service = AccountService(Account)
