"""Review Alinma SMS on a local desktop and copy only aggregated results."""

import tkinter as tk
from importlib.metadata import version
from tkinter import messagebox, ttk

from alinma_report import (
    FIELDS,
    FORMAT_GROUPS,
    LANGUAGES,
    TRANSACTION_TYPES,
    FormatGroup,
    Inspection,
    ReviewSession,
    inspect_sms,
)

_PRESENT_CHOICES = {"Matches SMS": "match", "Different or absent in SMS": "mismatch"}
_MISSING_CHOICES = {"Absent in SMS": "absent", "Present in SMS but missed": "missed"}
_TYPE_CHOICES = {kind.capitalize(): kind for kind in TRANSACTION_TYPES if "_" not in kind}
_TYPE_CHOICES["Non-transaction"] = "non_transaction"
_OUTCOMES = {
    "matched": "Matched",
    "field_issues": "Field issues found",
    "expected_rejection": "Non-transaction rejected",
    "unexpected_acceptance": "Non-transaction accepted",
    "unsupported_message": "Unsupported message",
    "invalid_message": "Invalid message",
    "ambiguous_message": "Ambiguous message",
    "parse_error": "Parser rejected the message",
}


class ValidationWindow:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.session = ReviewSession()
        self.group: FormatGroup | None = None
        self.inspection: Inspection | None = None

        root.title(f"SaudiSMS Parser {version('saudisms-parser')} | Alinma validation")
        root.geometry("850x665")
        root.minsize(770, 635)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        panel = ttk.Frame(root, padding=16)
        panel.grid(sticky="nsew")
        panel.columnconfigure(0, weight=1)
        panel.rowconfigure(2, weight=1)

        ttk.Label(panel, text="Alinma SMS validation", font=("Segoe UI", 17, "bold")).grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            panel,
            text="Enter one Alinma SMS per case. The shareable report contains only categories and counts.",
        ).grid(row=1, column=0, sticky="w", pady=(3, 10))

        self.sms = tk.Text(panel, height=5, wrap="word", undo=False, font=("Segoe UI", 11))
        self.sms.grid(row=2, column=0, sticky="nsew")
        self.sms.focus_set()

        selections = ttk.Frame(panel)
        selections.grid(row=3, column=0, sticky="ew", pady=(9, 12))
        self.selectors = []
        for column, (label, options, width) in enumerate(
            (
                ("Language", LANGUAGES, 9),
                ("Expected type", tuple(_TYPE_CHOICES), 17),
                ("Format group", FORMAT_GROUPS, 5),
            )
        ):
            ttk.Label(selections, text=label).grid(row=0, column=column * 2, padx=(0, 4))
            menu = ttk.Combobox(selections, values=options, width=width, state="readonly")
            menu.grid(row=0, column=column * 2 + 1, padx=(0, 9))
            self.selectors.append(menu)
        self.selectors[2].set("A")
        self.inspect_button = ttk.Button(selections, text="Check message", command=self.inspect)
        self.inspect_button.grid(row=0, column=6)

        table = ttk.Frame(panel)
        table.grid(row=4, column=0, sticky="ew")
        table.columnconfigure(1, weight=1)
        self.value_labels = {}
        self.review_boxes = {}
        for column, title in enumerate(("Field", "Local parser result", "Your comparison")):
            ttk.Label(table, text=title, font=("Segoe UI", 10, "bold")).grid(
                row=0, column=column, sticky="w"
            )
        for row, (key, label) in enumerate(FIELDS.items(), 1):
            ttk.Label(table, text=label, padding=(0, 2, 12, 2)).grid(row=row, column=0, sticky="w")
            value_label = ttk.Label(table, text="", padding=(0, 2, 12, 2), wraplength=300)
            value_label.grid(row=row, column=1, sticky="w")
            self.value_labels[key] = value_label
            review = ttk.Combobox(table, width=27, state="disabled")
            review.grid(row=row, column=2, sticky="w")
            self.review_boxes[key] = review

        controls = ttk.Frame(panel)
        controls.grid(row=5, column=0, sticky="ew", pady=(12, 4))
        self.record_button = ttk.Button(controls, text="Record case", command=self.record)
        self.record_button.grid(row=0, column=0, padx=(0, 6))
        self.record_button.state(["disabled"])
        ttk.Button(controls, text="Clear case", command=self.clear).grid(row=0, column=1)
        self.report_button = ttk.Button(
            controls, text="Copy shareable report", command=self.copy_report
        )
        self.report_button.grid(row=0, column=2, padx=(6, 0))
        self.report_button.state(["disabled"])

        self.status = ttk.Label(panel, text="Cases recorded: 0", wraplength=710)
        self.status.grid(row=6, column=0, sticky="w")

    def inspect(self) -> None:
        language, expected_type, format_group = (menu.get() for menu in self.selectors)
        try:
            group = FormatGroup(language, _TYPE_CHOICES.get(expected_type, ""), format_group)
        except ValueError:
            self.status.configure(text="Choose a language, expected type, and format group.")
            return

        message = self.sms.get("1.0", "end-1c")
        if not message.strip():
            self.status.configure(text="Enter one message to review.")
            return
        inspection = inspect_sms(message)
        self.group, self.inspection = group, inspection
        for menu in self.selectors:
            menu.state(["disabled"])
        self.sms.configure(state="disabled")
        self.inspect_button.state(["disabled"])
        self.record_button.state(["!disabled"])
        values = inspection.values
        if values is None:
            detail = f" ({inspection.invalid_field})" if inspection.invalid_field else ""
            self.status.configure(
                text=f"Parser result: {inspection.error}{detail}. Record or clear the case."
            )
            return
        if group.transaction_type == "non_transaction":
            self.status.configure(
                text="The parser accepted a non-transaction. Record or clear the case."
            )
            return
        for key, value_label in self.value_labels.items():
            value = values[key]
            value_label.configure(text="(not extracted)" if value is None else value)
            review = self.review_boxes[key]
            if key == "transaction_type":
                review.set(
                    "Matches expected type" if value == group.transaction_type else "Different type"
                )
                continue
            choices = _MISSING_CHOICES if value is None else _PRESENT_CHOICES
            review.configure(values=tuple(choices), state="readonly")
        self.status.configure(text="Compare every field with the SMS before recording the case.")

    def record(self) -> None:
        if self.group is None or self.inspection is None:
            return
        choices = _PRESENT_CHOICES | _MISSING_CHOICES
        reviews = {key: choices.get(box.get(), "") for key, box in self.review_boxes.items()}
        try:
            outcome = self.session.record(self.group, self.inspection, reviews)
        except ValueError as error:
            self.status.configure(text=str(error))
            return
        self.clear()
        self.report_button.state(["!disabled"])
        self.status.configure(text=f"Recorded: {_OUTCOMES[outcome]}. Cases: {self.session.count}.")

    def clear(self) -> None:
        self.group, self.inspection = None, None
        self.sms.configure(state="normal")
        self.sms.delete("1.0", "end")
        for menu in self.selectors:
            menu.configure(state="readonly")
        for key, review in self.review_boxes.items():
            review.set("")
            review.configure(state="disabled", values=())
            self.value_labels[key].configure(text="")
        self.inspect_button.state(["!disabled"])
        self.record_button.state(["disabled"])
        self.sms.focus_set()
        self.status.configure(text=f"Cases recorded: {self.session.count}")

    def copy_report(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.session.report())
        self.status.configure(text="Shareable JSON copied. Review it before sending.")


def main() -> None:
    root = tk.Tk()
    root.report_callback_exception = lambda *_: messagebox.showerror(
        "Alinma validation", "The action could not finish. Clear the case and try again."
    )
    ValidationWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
