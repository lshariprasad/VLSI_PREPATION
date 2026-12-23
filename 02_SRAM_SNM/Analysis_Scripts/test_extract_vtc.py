#!/usr/bin/env python3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from extract_vtc import read_table, read_ascii_raw


class ParserTests(unittest.TestCase):
    def test_duplicate_labels_stop_export(self):
        for delimiter, duplicate in [(",", "V(qb)"), ("\t", ' " V(qb) " ')]:
            with self.subTest(delimiter=delimiter), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "export.txt"
                output = path.with_suffix(".csv")
                path.write_text(
                    delimiter.join(["VSW", "V(qb)", duplicate]) + "\n"
                    + delimiter.join(["0", "1.8", "1.7"]) + "\n"
                    + delimiter.join(["0.9", "0.8", "0.7"]) + "\n",
                    encoding="utf-8",
                )
                result = subprocess.run(
                    [sys.executable, Path(__file__).with_name("extract_vtc.py"), path, "--output", output],
                    capture_output=True, text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertIn("Duplicate signal label 'V(qb)'", result.stderr)
                self.assertFalse(output.exists())

    def test_repeated_selection_leaves_output_untouched(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.csv"
            output = path.with_name("output.csv")
            path.write_text("VSW,V(qb),V(q)\n0,1.8,1.7\n0.9,0.8,0.7\n", encoding="utf-8")
            output.write_bytes(b"previous export")
            command = [
                sys.executable, Path(__file__).with_name("extract_vtc.py"),
                path, "--output", output, "--columns",
            ]
            result = subprocess.run(
                [*command, "VSW", "V(qb)", "V(qb)"], capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("V(qb)", result.stderr)
            self.assertEqual(output.read_bytes(), b"previous export")

            subprocess.run([*command, "V(q)", "VSW", "V(qb)"], check=True, capture_output=True)
            values = read_table(output)
            self.assertEqual(list(values), ["V(q)", "VSW", "V(qb)"])
            self.assertEqual(values["V(qb)"].tolist(), [1.8, 0.8])

    def test_distinct_csv_signals_keep_their_samples(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.csv"
            path.write_text("VSW,V(qb),V(q)\n0,1.8,1.7\n0.9,0.8,0.7\n", encoding="utf-8")
            values = read_table(path)
            self.assertEqual(values["V(qb)"].tolist(), [1.8, 0.8])
            self.assertEqual(values["V(q)"].tolist(), [1.7, 0.7])

    def test_tab_export(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "export.txt"
            path.write_text(
                "VSW\tV(qb)\tV(qin)\n0\t1.8\t0\n0.001\t1.7\t0.001\n",
                encoding="utf-8",
            )
            values = read_table(path)
            self.assertEqual(values["VSW"].tolist(), [0.0, 0.001])
            self.assertEqual(values["V(qb)"].tolist(), [1.8, 1.7])

    def test_ascii_raw_continuation_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "test.raw"
            path.write_text(
                "Title: test\nFlags: real\nNo. Variables: 3\nNo. Points: 2\n"
                "Variables:\n 0 VSW voltage\n 1 V(qb) voltage\n 2 V(qin) voltage\n"
                "Values:\n0 0.0\n 1.8\n 0.0\n1 0.001\n 1.7\n 0.001\n",
                encoding="ascii",
            )
            values = read_ascii_raw(path)
            self.assertEqual(values["VSW"].tolist(), [0.0, 0.001])
            self.assertEqual(values["V(qb)"].tolist(), [1.8, 1.7])


if __name__ == "__main__":
    unittest.main()
