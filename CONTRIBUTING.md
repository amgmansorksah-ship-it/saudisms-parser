# Contributing

Bug fixes, Arabic wording improvements, and new synthetic regression cases are welcome. Read the [roadmap](docs/roadmap.md) and [format guide](docs/message-format.md) to choose a focused change.

## Develop locally

Create and activate a Python 3.11+ virtual environment in the project root. Then install the project in editable mode and run the standard-library test suite.

    python -m pip install -e .
    python -m unittest discover -s tests -v

Add a regression for each parser behavior you change. Keep rules anchored to the full label or field value. Include nearby negative cases that exercise competing fields, malformed numbers, and messages the rule should reject.

## Propose or verify a bank format

1. Open a format request with the bank, language, transaction type, and a synthetic reconstruction written from scratch. Preserve only structural features such as labels, field order, line breaks, and separators. Replace every value with invented data, including card tails, timestamps, amounts, merchant names, and reference values.
2. If you have access to messages for that format, test the current parser on your own device. For Alinma, use the [local validation guide](docs/alinma-validation.md). Report the expected fields and pass or fail results without raw input, extracted values, screenshots, sample dumps, or user details.
3. A format can be listed as verified only after a maintainer can review the supported scope and evidence of local comparisons against representative notifications from independent sources. Record the bank, type, language, format distinctions, and validation limitations in the coverage table. Commit only synthetic fixtures and expected results. Leave unverified formats marked pending.

## Protect input data

Share synthetic text only, including in bug reports and test failures. Keep actual notifications, exports, credentials, and parsed results outside the checkout. Review staged changes with **git diff --cached** before opening a pull request.
