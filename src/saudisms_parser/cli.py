"""Command-line interface for one UTF-8 message at a time."""

import argparse
import json
import sys
from pathlib import Path

from .errors import InvalidMessageError, ParseError
from .parser import MAX_MESSAGE_LENGTH, parse_sms

_MAX_UTF8_BYTES = MAX_MESSAGE_LENGTH * 4 + 3


def _write_error(code: str, message: str) -> None:
    print(json.dumps({"error": code, "message": message}), file=sys.stderr)


class _ArgumentParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        _write_error("invalid_arguments", "Invalid command arguments. See --help for usage.")
        raise SystemExit(2)


def _read_input(path: Path | None) -> str:
    if path is None:
        payload = sys.stdin.buffer.read(_MAX_UTF8_BYTES + 1)
    else:
        with path.open("rb") as stream:
            payload = stream.read(_MAX_UTF8_BYTES + 1)
    if len(payload) > _MAX_UTF8_BYTES:
        raise InvalidMessageError("The input exceeds the allowed length.")
    return payload.decode("utf-8-sig")


def main(argv: list[str] | None = None) -> int:
    """Read one message and write JSON to standard output or a diagnostic to standard error."""
    parser = _ArgumentParser(description=__doc__, prog="saudisms", allow_abbrev=False)
    parser.add_argument("--file", type=Path, help="Read a UTF-8 file instead of standard input.")
    parser.add_argument("--sender", help="Optional bank sender label.")
    parser.add_argument("--pretty", action="store_true", help="Indent the JSON output.")
    args = parser.parse_args(argv)

    try:
        transaction = parse_sms(_read_input(args.file), sender=args.sender)
    except (OSError, UnicodeError):
        _write_error("input_error", "Unable to read a UTF-8 message from the selected input.")
        return 2
    except ParseError as error:
        _write_error(error.code, str(error))
        return 1

    indent = 2 if args.pretty else None
    sys.stdout.buffer.write((transaction.to_json(indent=indent) + "\n").encode("utf-8"))
    return 0
