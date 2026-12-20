"""Parse unambiguous Gregorian dates and explicit times."""

import re
from datetime import date, time

from .errors import AmbiguousMessageError, InvalidMessageError
from .normalization import label_key

_YEAR_FIRST = re.compile(r"([0-9]{4})([-/])([0-9]{1,2})\2([0-9]{1,2})")
_YEAR_LAST = re.compile(r"([0-9]{1,2})([-/])([0-9]{1,2})\2([0-9]{4})")
_TIME = re.compile(
    r"(?P<hour>[0-9]|[01][0-9]|2[0-3]):(?P<minute>[0-5][0-9])(?::(?P<second>[0-5][0-9]))?"
    r"(?: *(?P<period>am|pm|ص|م))?(?P<offset>z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])?"
)
_DATE_TIME = re.compile(r"([^ \tTt]+)(?:[Tt]|[ \t]+)(.+)")


def parse_date(value: str) -> date:
    """Parse year-first or a year-last date with an identifiable month."""
    if match := _YEAR_FIRST.fullmatch(value):
        year, _, month, day = match.groups()
    elif match := _YEAR_LAST.fullmatch(value):
        first, _, second, year = match.groups()
        if 1 <= int(first) <= 12 and 1 <= int(second) <= 12 and int(first) != int(second):
            raise AmbiguousMessageError("The transaction date could be day-first or month-first.")
        month, day = (first, second) if int(second) > 12 else (second, first)
    else:
        raise InvalidMessageError(
            "The transaction date layout is unsupported.",
            field="transaction_date",
            reason="date_layout",
        )

    try:
        return date(int(year), int(month), int(day))
    except ValueError:
        raise InvalidMessageError(
            "The transaction date is invalid.",
            field="transaction_date",
            reason="calendar_date",
        ) from None


def parse_time(value: str) -> time:
    """Parse a time with an optional Arabic or English period or an explicit offset."""
    match = _TIME.fullmatch(label_key(value))
    if match is None:
        raise InvalidMessageError("The transaction time is invalid.", field="transaction_time")

    hour = int(match["hour"])
    period = match["period"]
    if period:
        if not 1 <= hour <= 12 or match["offset"]:
            raise InvalidMessageError(
                "The clock period requires a 12-hour time without an offset.",
                field="transaction_time",
            )
        hour = hour % 12 + (12 if period in {"pm", "م"} else 0)

    offset = (match["offset"] or "").upper()
    iso_time = f"{hour:02}:{match['minute']}:{match['second'] or '00'}{offset}"
    try:
        return time.fromisoformat(iso_time)
    except ValueError:
        raise InvalidMessageError(
            "The transaction time is invalid.", field="transaction_time"
        ) from None


def parse_date_time(value: str) -> tuple[date, time]:
    """Read a date and a time separated by a space or T."""
    match = _DATE_TIME.fullmatch(value)
    if match is None:
        raise InvalidMessageError(
            "The date and time field requires both a date and a time.", field="date_time"
        )
    return parse_date(match[1]), parse_time(match[2])


def parse_date_field(value: str) -> tuple[date, time | None]:
    """A date label can also introduce an inline timestamp."""
    if match := _DATE_TIME.fullmatch(value):
        return parse_date(match[1]), parse_time(match[2])
    return parse_date(value), None
