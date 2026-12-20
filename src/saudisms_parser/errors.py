"""Parser errors with static messages that never include user input."""


class ParseError(ValueError):
    """Base class for expected parsing failures."""

    code = "parse_error"


class InvalidMessageError(ParseError):
    """Input or a recognized field value is malformed."""

    code = "invalid_message"


class UnsupportedMessageError(ParseError):
    """The message, field, or transaction status is outside the supported grammar."""

    code = "unsupported_message"


class AmbiguousMessageError(ParseError):
    """The message contains competing interpretations."""

    code = "ambiguous_message"
