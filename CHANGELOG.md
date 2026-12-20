# Changelog

## 0.1.0

First preview of SaudiSMS Parser for Python 3.11+.

- Parse Arabic and English labeled alerts for purchases, withdrawals, deposits, transfers, and refunds.
- Extract exact monetary values, optional date and time, balance, merchant, bank label, and masked card tail.
- Identify aliases for Alinma, Al Rajhi, SNB, Riyad Bank, and Bank Albilad. Bank-specific templates remain pending verification.
- Read UTF-8 input locally through the Python API or CLI. Report malformed, unsupported, and ambiguous inputs with distinct error codes.
- Include English and Arabic documentation, synthetic examples, and a SmartBudget import preview.
