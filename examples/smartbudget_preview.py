"""Turn a synthetic fixture into a preview of a SmartBudget import."""

from pathlib import Path

from saudisms_parser import ParseError, parse_sms


def main() -> None:
    fixture = Path(__file__).with_name("synthetic_purchase_en.txt")
    try:
        transaction = parse_sms(fixture.read_text(encoding="utf-8"))
    except ParseError as error:
        print(f"Import requires review ({error.code})")
        return

    # Use Decimal for calculations and keep currency with the amount.
    print(f"Preview: {transaction.currency} {transaction.amount}")
    print(transaction.to_json(indent=2))


if __name__ == "__main__":
    main()
