# Labeled message format

Each input describes one completed transaction. Separate fields with a newline, ASCII semicolon, Arabic semicolon, or vertical bar. Write each field as **label: value**. Start a transaction with a standalone heading such as **Card purchase** or **إيداع نقدي**, a heading with an inline amount such as **Refund: SAR 5.00**, or a supported label such as **Type: purchase**. Fields may appear in any order.

The API accepts up to 4,096 characters per message and 128 characters for the optional sender label.

## Fields

| Field | Example English labels | Example Arabic labels |
| --- | --- | --- |
| Transaction type | Type, Transaction type | نوع العملية، العملية |
| Amount | Amount, Transaction amount | المبلغ، مبلغ العملية، بمبلغ |
| Bank | Bank | البنك، المصرف |
| Merchant | Merchant, Store | لدى، التاجر، المتجر |
| Date | Date, Transaction date | التاريخ، تاريخ العملية |
| Time | Time, Transaction time | الوقت، وقت العملية |
| Date and time | Date/time, Datetime | التاريخ والوقت، في |
| Balance | Balance, Available balance | الرصيد، الرصيد المتاح |
| Card | Card, Card ending | البطاقة، بطاقة، بطاقة تنتهي بـ |
| Status | Status, Transaction status | الحالة، حالة العملية |

Include a transaction type and a positive amount with a recognized currency on the same field. Sample headings include **Purchase / شراء**, **Cash withdrawal / سحب نقدي**, **Deposit / إيداع**, **Transfer / حوالة**, and **Refund / استرداد**. Transfer direction is not part of the result schema. Status is optional. A supplied status must indicate completion, for example **completed**, **approved**, **ناجحة**, or **تم بنجاح**.

- Western Arabic, Arabic-Indic, and Eastern Arabic-Indic digits are accepted. Monetary values support **.** or **٫** as the decimal separator and **,** or **٬** as the thousands separator. Each thousands group uses three digits. Decimals support one to three fractional digits without rounding.
- Supported currency codes are SAR, USD, EUR, GBP, AED, BHD, KWD, OMR, QAR, JOD, and EGP. Riyal aliases include **ريال سعودي**, **ريال**, **ر.س**, the legacy rial character **﷼**, and the Saudi riyal sign U+20C1. The generic grammar interprets bare **ريال** as SAR. Use explicit currency codes for other riyal currencies. A balance accepts a signed number and may carry a different currency. A bare balance has **balance_currency: null**.
- Use a four-digit Gregorian year. The preferred date format is **YYYY-MM-DD**. Slash-separated year-first dates and year-last dates with an unambiguous day and month are also accepted. The parser rejects an input such as **01/02/2026**.
- A time can use the 24-hour clock from **00:00** through **23:59**, or the 12-hour clock with **AM/PM** or **ص/م**. It can include seconds. A 24-hour time can include **Z** or an explicit offset such as **+03:00**. A combined field uses a space or **T** between the date and time. Missing timezone information stays missing.
- Explicit bank names and sender labels match whole aliases. Both hints can be supplied if they agree. A recognized bank name may also appear on its own line.
- Only the last four digits of a card are returned. The card field accepts those four digits or a partially masked value ending in four digits. A full card number is rejected. Account and reference labels are recognized and discarded. Contact-like merchant values are rejected.

Unknown headings or fields, duplicate fields, missing required fields, pending or failed statuses, and unclear values reject the generic message. Version 0.1.1 enables two Arabic SAR Apple Pay purchase layouts for callers who supply an explicit Alinma sender hint. See the [Alinma validation results](alinma-validation.md#validation-results) and [synthetic examples](../examples/README.md).
