"""Parse explicit money fields without rounding or currency conversion."""

import re
from decimal import Decimal

from .errors import AmbiguousMessageError, InvalidMessageError
from .normalization import label_key

_CURRENCIES = {
    code.lower(): code
    for code in ("SAR", "USD", "EUR", "GBP", "AED", "BHD", "KWD", "OMR", "QAR", "JOD", "EGP")
}
_CURRENCIES.update(dict.fromkeys(("ريال سعودي", "ريال", "ر.س.", "ر.س", "sr", "\u20c1"), "SAR"))
_CURRENCIES.update({"€": "EUR", "£": "GBP", "us$": "USD"})
_CURRENCY = "|".join(map(re.escape, sorted(_CURRENCIES, key=len, reverse=True)))
_NUMBER = (
    r"-?(?:[0-9]{1,3}(?P<group>[,٬])[0-9]{3}(?:(?P=group)[0-9]{3})*|[0-9]+)"
    r"(?:[.٫][0-9]{1,3})?"
)
_MONEY = re.compile(
    rf"(?:(?P<prefix>{_CURRENCY}) *)?(?P<number>{_NUMBER})(?: *(?P<suffix>{_CURRENCY}))?"
)
_SEPARATORS = str.maketrans("٫−", ".-", ",٬")


def parse_money(value: str, *, balance: bool = False) -> tuple[Decimal, str | None]:
    """Parse a transaction amount or a balance with an optional currency."""
    match = _MONEY.fullmatch(label_key(value).replace("−", "-"))
    if match is None:
        raise InvalidMessageError(
            "A money field has an invalid amount or currency.",
            field="remaining_balance" if balance else "amount",
        )

    prefix, suffix = match.group("prefix", "suffix")
    if prefix and suffix:
        raise AmbiguousMessageError("A money field contains two currency labels.")
    currency = _CURRENCIES.get(prefix or suffix or "")
    amount = Decimal(match["number"].translate(_SEPARATORS))
    if not balance and (currency is None or amount <= 0):
        raise InvalidMessageError(
            "The transaction amount requires a positive value and a currency.", field="amount"
        )
    return amount, currency
