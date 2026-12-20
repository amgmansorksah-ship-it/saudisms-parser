"""Public parsing entry point."""

import re
import unicodedata

from .banks import bank_name, resolve_bank
from .dates import parse_date_field, parse_date_time, parse_time
from .errors import AmbiguousMessageError, InvalidMessageError, UnsupportedMessageError
from .formats.alinma import read_purchase
from .formats.labeled import read_fields
from .models import Transaction
from .money import parse_money
from .normalization import normalize_text

MAX_MESSAGE_LENGTH = 4096
_MAX_SENDER_LENGTH = 128
_MASKED_CARD = re.compile(r"(?:(?:[0-9]{1,8}[ -]*)?(?:[*xX•][ -]*)+)?([0-9]{4})")
_SENSITIVE_MERCHANT = re.compile(r"(?:[0-9][ .()/+-]*){7}|@|https?://", re.IGNORECASE)


def _normalize(value: str, limit: int) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise InvalidMessageError("An input must be text within the allowed length.")
    value = normalize_text(value)
    if len(value) > limit or any(
        unicodedata.category(char) in {"Cc", "Cs"} and char not in "\t\r\n" for char in value
    ):
        raise InvalidMessageError("An input contains unsupported characters or exceeds the limit.")
    return value.strip()


def _read_card(value: str | None) -> str | None:
    if value is None:
        return None
    match = _MASKED_CARD.fullmatch(value)
    if match is None:
        raise InvalidMessageError(
            "The card field requires only the last four digits or a mask.", field="masked_card"
        )
    return f"****{match[1]}"


def _read_merchant(value: str | None) -> str | None:
    if value and (len(value) > 100 or _SENSITIVE_MERCHANT.search(value)):
        raise InvalidMessageError(
            "The merchant field contains an unsupported value.", field="merchant"
        )
    return value


def parse_sms(message: str, *, sender: str | None = None) -> Transaction:
    """Parse one SMS. Expected failures raise a ParseError subclass.

    The sender is caller-supplied metadata used to recognize a bank alias and
    enable candidate layouts for that bank. It does not authenticate the SMS.
    Parsing performs no I/O.
    """
    normalized = _normalize(message, MAX_MESSAGE_LENGTH)
    if not normalized:
        raise InvalidMessageError("The message is empty.")
    normalized_sender = _normalize(sender, _MAX_SENDER_LENGTH) if sender is not None else None

    alinma_purchase = (
        read_purchase(normalized) if bank_name(normalized_sender) == "Alinma Bank" else None
    )
    parsed = alinma_purchase or read_fields(normalized)
    fields = parsed.values
    amount, currency = parse_money(fields["amount"])
    assert currency is not None  # Transaction amounts require a currency.
    if alinma_purchase is not None and currency != "SAR":
        raise UnsupportedMessageError("The Alinma purchase layouts are supported for SAR only.")

    balance, balance_currency = None, None
    if "balance" in fields:
        balance, balance_currency = parse_money(fields["balance"], balance=True)

    if "date_time" in fields:
        transaction_date, transaction_time = parse_date_time(fields["date_time"])
    else:
        transaction_date, transaction_time = None, None
        if "date" in fields:
            transaction_date, transaction_time = parse_date_field(fields["date"])
        if "time" in fields:
            if transaction_time is not None:
                raise AmbiguousMessageError("The message contains overlapping date or time fields.")
            transaction_time = parse_time(fields["time"])

    return Transaction(
        transaction_type=parsed.transaction_type,
        amount=amount,
        currency=currency,
        bank=resolve_bank(fields.get("bank"), normalized_sender),
        merchant=_read_merchant(fields.get("merchant")),
        transaction_date=transaction_date,
        transaction_time=transaction_time,
        remaining_balance=balance,
        balance_currency=balance_currency,
        masked_card=_read_card(fields.get("card")),
    )
