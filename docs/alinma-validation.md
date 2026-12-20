# Local Alinma format validation

## Validation results

Version 0.1.1 supports two Arabic Alinma Apple Pay purchase layouts in SAR. Both require an explicit Alinma sender hint. The pilot consisted of one participant comparing parser output with Alinma notifications on their own device.

| Group | Layout | Build used for the local comparison | Result |
| --- | --- | --- | --- |
| A | Online purchase | 0.1.1.dev2 | 2 matched out of 2. The amount, date, time, and other reported fields agreed with manual review. |
| B | Point-of-sale purchase | 0.1.1.dev0 | 6 matched out of 6. All reported fields agreed with manual review. |

In group A, both cases initially returned **invalid_message** on 0.1.1.dev0. A diagnostic run on 0.1.1.dev1 reported **transaction_date** for both failures. The 0.1.1.dev2 retest recorded two matches and zero field discrepancies. Eight cases had recorded outcomes in the split A/B reports. The ninth case mentioned in the initial review had no recorded split outcome.

The 0.1.1 release tests use synthetic notifications to exercise the online date variants and to check that the POS layout still uses a hyphenated, year-last date. The POS tests cover matched values, ambiguous date rejection, and rejection of separators and year placement accepted only in the online layout. Independent local validation is still pending. Coverage claims are limited to the two listed layouts.

## Open the validator

On the PC where the project was built, double-click **Open Alinma Validation.cmd** in the surrounding **outputs** folder. On another checkout, install the project into a Python 3.11+ environment that includes Tkinter. From the project root, run the following command.

    python tools/validate_alinma.py

The window processes every message in memory on your computer. It makes no network requests, reads no SMS files, and creates no message or report files. It displays parsed values for private review. Close the window before screen sharing and keep screenshots of that window private. If your clipboard is shared or synchronized, enter the text directly. Keep real messages and their parsed values outside the repository and out of conversations, issues, screenshots, and recordings.

## Test a layout

1. In your inbox, choose an existing Alinma notification and check its sender there. Enter one message with the original line breaks and punctuation. Leave chat timestamps and other interface labels outside the message text. The validator supplies an Alinma sender hint to enable the candidate layouts. Compare the Bank field with the sender you checked in your inbox.
2. Choose the language and expected transaction type from the message. Choose **Non-transaction** for a non-financial notification you use as a negative control, such as an informational notice. Keep verification codes and login messages out of the exercise.
3. For the current retest, use **A** for online purchases and **B** for POS purchases. For other tests, reuse a group for messages with the same headings, order, and separators. Different merchants, dates, or amounts alone belong to the same layout.
4. Click **Check message**. Compare every result privately against the message. If a value is shown, choose **Matches SMS** or **Different or absent in SMS**. If a value was not extracted, choose **Absent in SMS** or **Present in SMS but missed**. The tool compares the parsed transaction type with your selection automatically. If parsing fails, record the failure as shown.
5. Click **Record case** once. The window clears the SMS and parsed preview. Repeat with two or three different messages per layout if you already have them. Include both Arabic and English if your inbox contains both. Try existing purchases first, then any withdrawals, deposits, transfers, or refunds you have.
6. Click **Copy shareable report** before closing the app. The clipboard receives JSON with the parser version and counts grouped by language, expected type, and format group. Only fixed outcome labels and field names are reported. Review that JSON before sharing it. Closing the window clears the session totals.

The layouts return the transaction amount and currency, merchant, masked card, and local date and time. They obtain the bank name from the explicit sender hint and discard the masked account line. Online dates can use a four-digit year first or last with a slash or dash. POS dates retain a four-digit year at the end with ASCII hyphens. The parser returns **ambiguous_message** when different day and month readings remain plausible.

## Interpret the report

| Outcome | Meaning |
| --- | --- |
| matched | The parser accepted the message and all present or absent fields agreed with the manual review. |
| field_issues | The parser returned a result with one or more incorrect or missed fields. |
| unsupported_message, ambiguous_message, invalid_message, parse_error | The parser did not produce a transaction. |
| expected_rejection | The parser rejected a non-transaction used as a negative control. |
| unexpected_acceptance | The parser returned a transaction for a negative control. |

Report version 3 includes **invalid_fields** for cases rejected as **invalid_message** and **date_failures** for recognized date errors. **date_layout** indicates an unrecognized date structure, while **calendar_date** indicates an impossible date after identifying its components. **field_issues** counts missing or incorrect fields in a transaction the parser did return. Retest the online purchases with **invalid_message** to see whether the expanded formats resolve the failure.

An unsupported or mismatched group can guide a parser change. To illustrate a gap, write a separate synthetic message from scratch with the same generic labels, order, and separators. Invent all values, including the amount, balance, timestamp, merchant, and card tail. Omit references, account numbers, links, and any names or identifiers taken from a real message. Share the synthetic reconstruction separately from the summary. The aggregate report alone distinguishes the scope of failures without carrying the text needed to reproduce a layout.
