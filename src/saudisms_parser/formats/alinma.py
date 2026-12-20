"""Alinma Arabic Apple Pay purchase layouts checked in the local pilot.

These rules require an Alinma sender hint at the parser entry point.
"""

import re

from ..errors import InvalidMessageError, UnsupportedMessageError
from ..models import TransactionType
from ..normalization import label_key
from .labeled import LabeledFields

_MASK = r"(?:\*+[0-9]{4}|[0-9]{4}\*+)"
_ONLINE_WALLET = r"(?:مدي[ -]+apple *pay|apple *pay[ -]+مدي)"
_ONLINE_CARD = re.compile(
    rf"بطاقة (?:(?P<card_first>{_MASK}) {_ONLINE_WALLET}|"
    rf"{_ONLINE_WALLET} (?P<card_last>{_MASK}))"
)
_POS_HEADING = re.compile(r"شراء .+ مدي pos(?: |$)")
_POS_PURCHASE = re.compile(
    rf"شراء (?P<amount>.+?) مدي pos (?:ابل[ -]*باي|apple[ -]*pay) (?P<card>{_MASK})"
)
_ONLINE_YEAR_FIRST = re.compile(r"([0-9]{4})([-/])([0-9]{1,2})\2([0-9]{1,2})")
_ONLINE_DATE_DASHES = str.maketrans(dict.fromkeys("\u2010\u2011\u2012\u2013\u2014\u2212", "-"))
_POS_DATE = re.compile(r"[0-9]{1,2}-[0-9]{1,2}-[0-9]{4}")
_CLOCK = re.compile(r"[0-9]{1,2}:[0-9]{2}")
_ACCOUNT = re.compile(rf"حساب {_MASK}")


def _date_time(value: str, *, online: bool) -> str:
    parts = value.split()
    if len(parts) != 2:
        raise InvalidMessageError(
            "An Alinma purchase requires one date and one time.", field="date_time"
        )
    first, second = parts
    clock, day = (first, second) if ":" in first else (second, first)
    if not _CLOCK.fullmatch(clock):
        raise InvalidMessageError("The Alinma purchase time is invalid.", field="transaction_time")
    if online:
        day = day.translate(_ONLINE_DATE_DASHES)
        if match := _ONLINE_YEAR_FIRST.fullmatch(day):
            year, separator, first_part, second_part = match.groups()
            # Use the same ambiguity check for either position of the year.
            day = separator.join((first_part, second_part, year))
    elif not _POS_DATE.fullmatch(day):
        raise InvalidMessageError(
            "The Alinma POS purchase date is invalid.",
            field="transaction_date",
            reason="date_layout",
        )
    return f"{day} {clock}"


def _purchase(amount: str, card: str, merchant_line: str, date_time: str) -> LabeledFields:
    merchant = re.fullmatch(r"من[ \t]+(.+)", merchant_line)
    if merchant is None or not (name := merchant[1].strip(" *\t")):
        raise InvalidMessageError("The Alinma purchase requires a merchant line.", field="merchant")
    return LabeledFields(
        TransactionType.PURCHASE,
        {
            "amount": amount,
            "card": f"****{card.strip('*')}",
            "merchant": name,
            "date_time": date_time,
        },
    )


def read_purchase(message: str) -> LabeledFields | None:
    """Extract fields from a complete Alinma layout."""
    lines = [line.strip() for line in message.splitlines() if line.strip()]
    if not lines:
        return None
    heading = label_key(lines[0])
    if heading == "شراء انترنت":
        if len(lines) != 6:
            raise UnsupportedMessageError("The Alinma online purchase layout is unsupported.")
        amount = re.fullmatch(r"مبلغ (.+)", label_key(lines[1]))
        card = _ONLINE_CARD.fullmatch(label_key(lines[2]))
        date_time = re.fullmatch(r"في (.+)", label_key(lines[5]))
        if not (amount and card and _ACCOUNT.fullmatch(label_key(lines[3])) and date_time):
            raise UnsupportedMessageError("The Alinma online purchase layout is unsupported.")
        return _purchase(
            amount[1],
            card["card_first"] or card["card_last"],
            lines[4],
            _date_time(date_time[1], online=True),
        )
    if _POS_HEADING.match(heading):
        purchase = _POS_PURCHASE.fullmatch(heading)
        if len(lines) != 3 or purchase is None:
            raise UnsupportedMessageError("The Alinma POS purchase layout is unsupported.")
        return _purchase(
            purchase["amount"],
            purchase["card"],
            lines[1],
            _date_time(lines[2], online=False),
        )
    return None
