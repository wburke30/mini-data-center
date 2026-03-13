from pydantic import BaseModel

from app.models.account import AccountStatus
from app.schemas.common import TimestampedResponse


class AccountCreate(BaseModel):
    name: str
    contact_email: str
    status: AccountStatus = AccountStatus.PENDING


class AccountUpdate(BaseModel):
    name: str | None = None
    contact_email: str | None = None
    status: AccountStatus | None = None


class AccountRead(TimestampedResponse):
    name: str
    contact_email: str
    status: AccountStatus
