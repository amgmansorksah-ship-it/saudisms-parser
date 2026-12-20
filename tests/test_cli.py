"""Subprocess tests for the installed CLI contract. Inputs are synthetic."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

_EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def run_cli(*arguments: str, message: bytes = b"") -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        [sys.executable, "-m", "saudisms_parser", *arguments],
        input=message,
        capture_output=True,
        check=False,
        timeout=10,
    )


class CLITests(unittest.TestCase):
    def test_reads_utf8_standard_input(self):
        message = "شراء: ٢٢٫٠٥ ريال؛ لدى: متجر تجريبي".encode()
        result = run_cli("--sender", "SNB", message=message)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, b"")
        payload = json.loads(result.stdout)
        self.assertEqual(payload["bank"], "Saudi National Bank")
        self.assertEqual(payload["merchant"], "متجر تجريبي")
        self.assertEqual(payload["amount"], "22.05")

    def test_reads_file_with_bom_and_indents(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic.txt"
            text = (_EXAMPLES / "synthetic_purchase_ar.txt").read_text(encoding="utf-8")
            path.write_text(text, encoding="utf-8-sig")
            result = run_cli("--file", str(path), "--pretty")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b'\n  "transaction_type"', result.stdout)
        self.assertEqual(json.loads(result.stdout)["amount"], "45.50")

    def test_rejected_messages_only_write_an_error(self):
        for message, code in (
            (b"DEMO-PRIVATE-TEXT", "unsupported_message"),
            (b"Purchase: SAR 10; Deposit", "ambiguous_message"),
            (b"Purchase: SAR 12,34", "invalid_message"),
            (b"x" * 20000, "invalid_message"),
        ):
            with self.subTest(code=code):
                result = run_cli(message=message)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(b"", result.stdout)
                self.assertEqual(json.loads(result.stderr)["error"], code)
                self.assertNotIn(b"DEMO-PRIVATE-TEXT", result.stderr)

    def test_io_and_argument_errors_do_not_expose_input(self):
        for args, message, code in (
            (("--file", "DEMO-PRIVATE-PATH/missing.txt"), b"", "input_error"),
            ((), b"\xff", "input_error"),
            (("DEMO-PRIVATE-TEXT",), b"", "invalid_arguments"),
        ):
            with self.subTest(code=code):
                result = run_cli(*args, message=message)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
                self.assertEqual(json.loads(result.stderr)["error"], code)
                self.assertNotIn(b"DEMO-PRIVATE", result.stderr)

    def test_help(self):
        result = run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn(b"--file", result.stdout)
