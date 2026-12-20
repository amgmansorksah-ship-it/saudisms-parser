"""Unicode normalization for fields and Arabic/English label matching."""

import re
import unicodedata

_TEXT_TRANSLATION = str.maketrans(
    {
        **dict(zip("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789", strict=True)),
        **dict.fromkeys(
            "\u061c\u200b\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\ufeff"
        ),
    }
)
_LABEL_TRANSLATION = str.maketrans("أإآٱىیكک", "ااااييكك", "ـ")
_ARABIC_MARKS = re.compile(r"[\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed]")


def normalize_text(value: str) -> str:
    """Normalize presentation forms, digits, and directional controls."""
    return unicodedata.normalize("NFKC", value).translate(_TEXT_TRANSLATION)


def label_key(value: str) -> str:
    """Fold label spelling variants without changing extracted merchant names."""
    folded = _ARABIC_MARKS.sub("", value.translate(_LABEL_TRANSLATION))
    return " ".join(folded.casefold().split())
