from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Annotated

from anyface import Input, Limits, anyface


@dataclass
class Address:
    city: str
    country: Annotated[str, "Two letters, such as IN.", Limits(pattern="^[A-Z]{2}$")] = "IN"


@dataclass
class Customer:
    name: str
    address: Address


@dataclass
class Line:
    item: str
    price: Annotated[Decimal, Limits(ge=0)]
    quantity: Annotated[int, Limits(ge=1)] = 1


@dataclass
class Invoice:
    customer: str
    city: str
    due: date
    net: Decimal
    tax: Decimal
    total: Decimal
    note: str


@anyface(read_only=True)
def invoice(
    customer: Annotated[Customer, "Who pays."],
    lines: Annotated[list[Line], "What they bought."],
    tax_percent: Annotated[Decimal, Limits(ge=0, le=100)] = Decimal("18"),
    issued: date | None = None,
    pay_within: timedelta = timedelta(days=30),
    note: Annotated[str, Input(multiline=True, placeholder="Thank you for your order.")] = "",
) -> Invoice:
    net = sum((line.price * line.quantity for line in lines), Decimal(0))
    tax = (net * tax_percent / 100).quantize(Decimal("0.01"))
    due = (issued or date.today()) + pay_within
    return Invoice(customer.name, customer.address.city, due, net, tax, net + tax, note)


if __name__ == "__main__":
    anyface.run()
