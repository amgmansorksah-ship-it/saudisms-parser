# SaudiSMS Parser

[العربية](README.ar.md)

SaudiSMS Parser is a Python 3.11+ library and command-line tool for extracting structured transaction data from Arabic and English banking SMS. After installation, it runs offline with the Python standard library.

## Coverage

The preview parses one message at a time using a [generic labeled format](docs/message-format.md). It recognizes purchase, withdrawal, deposit, transfer, and refund. Use the [synthetic examples](examples/README.md) to try the API before connecting it to your application.

| Priority bank | Explicit name or sender aliases | Bank-specific layouts in 0.1.1 |
| --- | --- | --- |
| Alinma | Recognized | Two Arabic SAR Apple Pay purchase layouts, [locally checked](docs/alinma-validation.md#validation-results) |
| Al Rajhi | Recognized | Pending |
| Saudi National Bank (SNB) | Recognized | Pending |
| Riyad Bank | Recognized | Pending |
| Bank Albilad | Recognized | Pending |

An alias identifies a supplied label. SMS origin and whether the underlying transaction occurred require independent verification.

The Alinma layouts cover online and point-of-sale purchases. Pass an explicit Alinma sender hint through **sender="Alinma"** in Python or **--sender Alinma** in the CLI. The local pilot covered eight cases from one participant.

## Install from the project folder

**Windows PowerShell**

    python -m venv .venv
    .\.venv\Scripts\python.exe -m pip install .
    .\.venv\Scripts\saudisms.exe --file examples/synthetic_purchase_ar.txt --pretty

**macOS or Linux**

    python3 -m venv .venv
    .venv/bin/python -m pip install .
    .venv/bin/saudisms --file examples/synthetic_purchase_ar.txt --pretty

With the environment activated, use **saudisms --help** for options or **python -m saudisms_parser** to invoke the same CLI. Provide one UTF-8 file with **--file** or pipe one message into standard input. The CLI accepts **--sender** for an optional bank label.

## Python API

    from decimal import Decimal
    from saudisms_parser import ParseError, parse_sms

    # Synthetic message for the generic grammar.
    synthetic_sms = "شراء: ٤٥٫٥٠ ريال سعودي؛ لدى: مقهى تجريبي؛ البطاقة: **٠٠٠٠"

    try:
        transaction = parse_sms(synthetic_sms, sender="Alinma")
    except ParseError as error:
        print(error.code)
    else:
        assert transaction.amount == Decimal("45.50")
        print(transaction.to_json(indent=2))

### Synthetic JSON result

    {
      "transaction_type": "purchase",
      "amount": "45.50",
      "currency": "SAR",
      "bank": "Alinma Bank",
      "merchant": "مقهى تجريبي",
      "transaction_date": null,
      "transaction_time": null,
      "remaining_balance": null,
      "balance_currency": null,
      "masked_card": "****0000"
    }

The API returns an immutable **Transaction** with **Decimal** balances and amounts, a **TransactionType** enum, and optional standard-library date and time values. **to_dict()** returns the same JSON-compatible values as **to_json()**. Use **Decimal(value)** if you do your arithmetic after decoding JSON. An explicitly provided balance currency may differ from the transaction currency.

| Failure | Python exception | CLI exit |
| --- | --- | --- |
| Malformed input or field | InvalidMessageError | 1 |
| Unrecognized grammar or incomplete transaction status | UnsupportedMessageError | 1 |
| Competing fields or interpretations | AmbiguousMessageError | 1 |
| Unreadable UTF-8 input or invalid arguments | CLI only | 2 |

Exit **0** writes the transaction JSON to standard output. A failure writes JSON with **error** and **message** to standard error. Treat extracted records as import candidates and keep unsupported or ambiguous inputs in a local review flow.

## Privacy

The parser does no logging, network access, or storage. It excludes raw message text, reference IDs, and account fields and emits only a normalized mask plus four digits for the card. Extracted fields may still be sensitive. Keep production messages and parsed records in your own access-controlled environment. Share only independently authored synthetic examples in issues and pull requests.

## Project links

- [Input formats and limitations](docs/message-format.md)
- [Research, architecture, and roadmap](docs/roadmap.md)
- [SmartBudget preview](examples/smartbudget_preview.py)
- [Contributing and running tests](CONTRIBUTING.md)
- [Changelog](CHANGELOG.md)
- [MIT license](LICENSE)
