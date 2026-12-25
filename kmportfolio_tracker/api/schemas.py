from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
)


# Money and quantities must be sent as strings in JSON.
def must_be_text(value):
    if not isinstance(value, str):
        # pydantic only turns ValueError into a 400; TypeError would become a 500
        raise ValueError('must be sent as text, for example "10.50"')  # noqa: TRY004
    return value


Money = Annotated[
    Decimal,
    BeforeValidator(must_be_text),
    Field(gt=0, decimal_places=2),
]

Quantity = Annotated[
    Decimal,
    BeforeValidator(must_be_text),
    Field(gt=0, decimal_places=4),
]


class NewPortfolio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    strategy: str = Field(min_length=1, max_length=255)


class NewAsset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str = Field(min_length=1, max_length=10)
    name: str = Field(min_length=1, max_length=100)


class Deposit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    amount: Money


class TradeOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ticker: str = Field(min_length=1, max_length=10)
    quantity: Quantity
