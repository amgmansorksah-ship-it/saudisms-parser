# Changelog

## 0.1.1

- Support two Arabic Alinma Apple Pay purchase layouts in SAR, for online and point-of-sale purchases, with an explicit Alinma sender hint.
- Accept unambiguous online dates with the year first or last, slashes, and common Unicode dashes. Use a hyphenated, year-last date for POS purchases.
- Add a local Alinma validator with manual field review and aggregate error counts. Its summary uses fixed labels and includes no message text or extracted values.
- Document [local pilot results](docs/alinma-validation.md#validation-results) and add synthetic regression tests for online and point-of-sale dates.

## 0.1.0

First preview of SaudiSMS Parser for Python 3.11+.

- Parse Arabic and English labeled alerts for purchases, withdrawals, deposits, transfers, and refunds.
- Extract exact monetary values, optional date and time, balance, merchant, bank label, and masked card tail.
- Identify aliases for Alinma, Al Rajhi, SNB, Riyad Bank, and Bank Albilad. Bank-specific templates remain pending verification.
- Read UTF-8 input locally through the Python API or CLI. Report malformed, unsupported, and ambiguous inputs with distinct error codes.
- Include English and Arabic documentation, synthetic examples, and a SmartBudget import preview.
