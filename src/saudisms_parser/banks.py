"""Recognize explicit bank labels independently of format coverage."""

from .errors import AmbiguousMessageError
from .normalization import label_key

_NAMES = {
    "Alinma Bank": ("Alinma", "Alinma Bank", "بنك الإنماء", "مصرف الإنماء", "الإنماء"),
    "Al Rajhi Bank": (
        "Al Rajhi",
        "Al-Rajhi",
        "Alrajhi",
        "Al Rajhi Bank",
        "Alrajhibank",
        "مصرف الراجحي",
        "بنك الراجحي",
        "الراجحي",
    ),
    "Saudi National Bank": (
        "SNB",
        "Saudi National Bank",
        "Al Ahli",
        "البنك الأهلي السعودي",
        "الأهلي السعودي",
    ),
    "Riyad Bank": ("Riyad Bank", "RIYADBANK", "بنك الرياض"),
    "Bank Albilad": (
        "Albilad",
        "Bank Albilad",
        "Albilad Bank",
        "Albiladbank",
        "بنك البلاد",
    ),
}
_ALIASES = {label_key(alias): name for name, aliases in _NAMES.items() for alias in aliases}


def bank_name(value: str | None) -> str | None:
    """Look up a complete alias without searching the body for names."""
    return _ALIASES.get(label_key(value)) if value else None


def resolve_bank(body_label: str | None, sender: str | None) -> str | None:
    """Resolve explicit identity hints without authenticating the sender."""
    body_bank = bank_name(body_label)
    sender_bank = bank_name(sender)
    if sender_bank and body_label and sender_bank != body_bank:
        raise AmbiguousMessageError("The bank label disagrees with the sender hint.")
    return body_bank or sender_bank
