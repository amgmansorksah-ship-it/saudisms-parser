"""Bilingual notifications made of short transaction headings and labeled fields."""

import re
from dataclasses import dataclass

from ..banks import bank_name
from ..errors import AmbiguousMessageError, InvalidMessageError, UnsupportedMessageError
from ..models import TransactionType
from ..normalization import label_key

_TYPES = {
    TransactionType.PURCHASE: (
        "purchase",
        "card purchase",
        "pos purchase",
        "online purchase",
        "شراء",
        "عملية شراء",
        "شراء عبر الإنترنت",
        "شراء نقاط بيع",
        "شراء عبر نقاط البيع",
    ),
    TransactionType.WITHDRAWAL: (
        "withdrawal",
        "cash withdrawal",
        "atm withdrawal",
        "سحب",
        "سحب نقدي",
        "سحب صراف آلي",
    ),
    TransactionType.DEPOSIT: ("deposit", "cash deposit", "إيداع", "إيداع نقدي"),
    TransactionType.TRANSFER: (
        "transfer",
        "incoming transfer",
        "outgoing transfer",
        "bank transfer",
        "حوالة",
        "حوالة واردة",
        "حوالة صادرة",
        "تحويل",
        "تحويل وارد",
        "تحويل صادر",
    ),
    TransactionType.REFUND: (
        "refund",
        "purchase refund",
        "استرداد",
        "استرداد مبلغ",
        "استرجاع",
        "استرجاع مبلغ",
    ),
}
_LABELS = {
    "type": ("transaction", "transaction type", "type", "العملية", "نوع العملية"),
    "amount": ("amount", "transaction amount", "المبلغ", "مبلغ العملية", "بمبلغ"),
    "bank": ("bank", "البنك", "المصرف"),
    "merchant": ("merchant", "store", "التاجر", "المتجر", "لدى", "عند"),
    "date": ("date", "transaction date", "التاريخ", "تاريخ العملية"),
    "time": ("time", "transaction time", "الوقت", "وقت العملية"),
    "date_time": ("date/time", "datetime", "التاريخ والوقت", "في"),
    "balance": (
        "balance",
        "available balance",
        "remaining balance",
        "الرصيد",
        "الرصيد المتاح",
        "الرصيد المتبقي",
    ),
    "card": ("card", "card ending", "masked card", "بطاقة", "البطاقة", "بطاقة تنتهي بـ"),
    "status": ("status", "transaction status", "الحالة", "حالة العملية"),
    "account": ("account", "الحساب", "حساب"),
    "reference": ("reference", "reference number", "المرجع", "رقم المرجع"),
}
_TYPE_BY_LABEL = {label_key(alias): kind for kind, aliases in _TYPES.items() for alias in aliases}
_FIELD_BY_LABEL = {
    label_key(alias): field for field, aliases in _LABELS.items() for alias in aliases
}
_COMPLETED = {"completed", "successful", "approved", "مكتملة", "ناجحة", "تمت", "تم بنجاح"}
_DELIMITERS = re.compile(r"[\r\n;؛|]")


@dataclass(slots=True)
class LabeledFields:
    transaction_type: TransactionType
    values: dict[str, str]


def _set_field(fields: dict[str, str], field: str, value: str) -> None:
    if field in fields:
        raise AmbiguousMessageError("A transaction field appears more than once.")
    if not value:
        raise InvalidMessageError("A transaction field is empty.", field=field)
    fields[field] = value


def read_fields(message: str) -> LabeledFields:
    """Recognize exactly one completed transaction written in the labeled grammar."""
    fields: dict[str, str] = {}
    for segment in _DELIMITERS.split(message):
        segment = segment.strip()
        if not segment:
            continue
        label, colon, value = segment.partition(":")
        key = label_key(label)
        if key in _TYPE_BY_LABEL:
            _set_field(fields, "type", key)
            if colon:
                _set_field(fields, "amount", value.strip())
        elif colon and key in _FIELD_BY_LABEL:
            _set_field(fields, _FIELD_BY_LABEL[key], value.strip())
        elif not colon and bank_name(segment):
            _set_field(fields, "bank", segment)
        else:
            raise UnsupportedMessageError("The message contains an unsupported heading or field.")

    transaction_type = _TYPE_BY_LABEL.get(label_key(fields.get("type", "")))
    if transaction_type is None:
        raise UnsupportedMessageError("The message has no supported transaction type.")
    if label_key(fields.get("status", "completed")) not in _COMPLETED:
        raise UnsupportedMessageError("The message does not describe a completed transaction.")
    if "amount" not in fields:
        raise InvalidMessageError("The message is missing the transaction amount.", field="amount")
    if "date_time" in fields and ("date" in fields or "time" in fields):
        raise AmbiguousMessageError("The message contains overlapping date or time fields.")

    return LabeledFields(transaction_type, fields)
