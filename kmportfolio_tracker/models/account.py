from decimal import Decimal

from sqlalchemy import Numeric
from sqlalchemy.orm import Mapped, mapped_column

from kmportfolio_tracker.database import Base


# Account table
class Account(Base):
    __tablename__ = "account"
    # DB id for others to also reference
    id: Mapped[int] = mapped_column(primary_key=True)
    # store cash balance in account, 14 digits, 2 decimal places
    cash_balance: Mapped[Decimal] = mapped_column(Numeric(14, 2))
