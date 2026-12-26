import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from count_errors import count_errors, count_file


class ErrorCounterTests(unittest.TestCase):
    def test_bundled_sample(self):
        sample = Path(__file__).with_name("events.csv")
        self.assertEqual(count_file(sample), {"payment": 2, "checkout": 1})

    def test_empty_input(self):
        self.assertEqual(count_errors([]), {})

    def test_info_only(self):
        self.assertEqual(count_errors([{"service": "frontend", "level": "INFO"}]), {})

    def test_missing_column(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.csv"
            path.write_text("service\npayment\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "columns service and level"):
                count_file(path)

    def test_utf8_bom(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            path.write_text("service,level\npayment,ERROR\n", encoding="utf-8-sig")
            self.assertEqual(count_file(path), {"payment": 1})

    def test_incomplete_row_reports_line_number(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            path.write_text("service,level\npayment,INFO\ncheckout\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing service or level on line 3"):
                count_file(path)

    def test_duplicate_required_header(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            path.write_text("service,level,level\npayment,ERROR,INFO\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate service or level"):
                count_file(path)

    def test_json_cli(self):
        script = Path(__file__).with_name("count_errors.py")
        result = subprocess.run(
            [sys.executable, str(script), "--json"], capture_output=True, text=True, check=True
        )
        self.assertEqual(json.loads(result.stdout), {"payment": 2, "checkout": 1})

    def test_surplus_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            path.write_text("service,level\npayment,ERROR,unexpected\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "unexpected extra fields on line 2"):
                count_file(path)

    def test_missing_file_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(__file__).with_name("count_errors.py")
            path = Path(folder) / "absent.csv"
            result = subprocess.run(
                [sys.executable, str(script), str(path), "--json"],
                capture_output=True, text=True
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, "")
            self.assertIn("Error:", result.stderr)

    def test_minimum_count_cli(self):
        script = Path(__file__).with_name("count_errors.py")
        result = subprocess.run(
            [sys.executable, str(script), "--json", "--min-count", "2"],
            capture_output=True, text=True, check=True
        )
        self.assertEqual(json.loads(result.stdout), {"payment": 2})
        invalid = subprocess.run(
            [sys.executable, str(script), "--min-count", "0"],
            capture_output=True, text=True
        )
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("--min-count must be at least 1", invalid.stderr)

    def test_malformed_csv_reports_physical_line(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.csv"
            path.write_text('service,level,note\npayment,ERROR,"first\nsecond"\n\ncheckout,ERROR,"open', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid CSV on line 5"):
                count_file(path)

    def test_whitespace_only_required_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.csv"
            for row in ("  ,ERROR", "payment, \t"):
                with self.subTest(row=row):
                    path.write_text(f"service,level\n{row}\n", encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "missing service or level on line 2"):
                        count_file(path)

    def test_stdin_cli_accepts_utf8_bom(self):
        script = Path(__file__).with_name("count_errors.py")
        result = subprocess.run(
            [sys.executable, str(script), "-", "--json"],
            input='service,level,note\ncaf\u00e9,ERROR,"first\nsecond"\n'.encode("utf-8-sig"),
            capture_output=True, check=True
        )
        self.assertEqual(json.loads(result.stdout), {"caf\u00e9": 1})

    def test_sort_cli(self):
        script = Path(__file__).with_name("count_errors.py")
        rows = "service,level\nzeta,ERROR\nbeta,ERROR\nalpha,ERROR\nbeta,ERROR\n"
        for order, expected in (
            ("count", [("beta", 2), ("alpha", 1), ("zeta", 1)]),
            ("service", [("alpha", 1), ("beta", 2), ("zeta", 1)]),
        ):
            with self.subTest(order=order):
                result = subprocess.run(
                    [sys.executable, str(script), "-", "--json", "--sort", order],
                    input=rows, capture_output=True, text=True, check=True
                )
                self.assertEqual(list(json.loads(result.stdout).items()), expected)

    def test_top_cli(self):
        script = Path(__file__).with_name("count_errors.py")
        rows = "service,level\nzeta,ERROR\nalpha,ERROR\nbeta,ERROR\nbeta,ERROR\n"
        for options, expected in (
            (["--top", "1"], [("beta", 2)]),
            (["--top", str(sys.maxsize + 1)], [("beta", 2), ("alpha", 1), ("zeta", 1)]),
            (["--top", "1", "--sort", "service"], [("alpha", 1)]),
            (["--top", "3", "--min-count", "2"], [("beta", 2)]),
        ):
            with self.subTest(options=options):
                result = subprocess.run(
                    [sys.executable, str(script), "-", "--json", *options],
                    input=rows, capture_output=True, text=True, check=True
                )
                self.assertEqual(list(json.loads(result.stdout).items()), expected)
        invalid = subprocess.run(
            [sys.executable, str(script), "--top", "0"],
            capture_output=True, text=True
        )
        self.assertEqual(invalid.returncode, 2)
        self.assertIn("--top must be at least 1", invalid.stderr)
