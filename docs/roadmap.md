# Architecture and roadmap

## Research

| Project | Relevant approach |
| --- | --- |
| [PennyWise](https://github.com/sarim2000/pennywiseai-tracker) | Offline expense tracker with [Saudi bank coverage](https://pennywise.zynth.dev/banks/country/saudi-arabia). |
| [Athar](https://github.com/wa1939/athar) | Local-first Android personal finance app designed for Saudi users. |
| [SMSLedger](https://github.com/safwanpp/smsledger) | Offline TypeScript library and CLI for Indian bank, card, and UPI messages. |
| [txn-msg-parser](https://github.com/VandanRogheliya/txn_msg_parser) | Python package that uses Ollama for transaction extraction. |

SaudiSMS Parser targets Python developers who need an embedded Saudi-focused parser. Its initial scope is Arabic and English labeled messages, exact decimal values, explicit rejection of ambiguous data, and an audited synthetic regression corpus. The implementation uses independently authored rules.

## Architecture

1. `parser.py` limits and normalizes input, calls the format parser, resolves bank aliases, and returns a typed transaction.
2. `formats/labeled.py` defines the bilingual grammar. It splits bounded input into fields and validates transaction type, status, and duplicate or conflicting values.
3. `money.py` and `dates.py` parse whole values. `banks.py` maps explicit names or sender labels to bank names. `models.py` and `errors.py` define the public contract.
4. `cli.py` reads one UTF-8 message from a file or standard input and serializes the public API result or an error. Both entry points share the same validation.

Missing dates, times, currencies for bare balances, and other optional data are represented explicitly. SmartBudget can queue rejected messages for local review and handle currency conversion, user confirmation, and deduplication at its import boundary.

## Milestones

1. Ship the labeled-format MVP with five transaction types, the Python API, CLI, synthetic tests, bilingual guides, and Python packaging.
2. Prioritize Alinma, Al Rajhi, SNB, Riyad Bank, and Albilad. Validate one bank, transaction type, and language combination at a time using the process in [CONTRIBUTING.md](../CONTRIBUTING.md).
3. Write focused format modules when verified syntax requires them. Use a narrow signature to select each format and raise an ambiguity error if two plausible parsers disagree. Add synthetic positive and negative regression cases before marking a specific format verified.
4. Pilot an adapter in SmartBudget with an explicit review step. Verify imports across two currencies and test duplicate handling in SmartBudget.
5. Publish the preview on GitHub with owner approval. Consider PyPI after the first verified format and feedback on the public API.
