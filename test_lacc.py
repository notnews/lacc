"""Synthetic fixtures exercise boundaries without including protected captions."""

import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

import pyarrow.parquet as pq

import coverage_tables as coverage
import lacc


class TestCaptions(unittest.TestCase):
    def test_ties_preserve_payload(self):
        body = (
            b"TOP|20100102030000|Different_title\r\n"
            b"LBT|2010-01-01 19:00 PST\r\n"
            b"CCO|20100102030000.125| First|line  \r\n"
            b"CC1|20100102030000.125|Next\nCC2|20100102030001|   "
        )
        row, events = lacc.parse("2010-01-01_1900_TEST_Title.txt", body)
        self.assertEqual(row["raw_file"], body)
        self.assertEqual(row["filename_date"].day, 1)
        self.assertEqual(row["program"], "Title")
        self.assertEqual(row["nonempty_cues"], 2)
        self.assertEqual(events[0]["source_time"], events[1]["source_time"])
        self.assertEqual(events[0]["source_time"].microsecond, 125000)
        self.assertEqual(events[0]["text"], " First|line  ")
        self.assertEqual([c["line_no"] for c in events], [3, 4, 5])

    def test_control_characters_stay_in_payload(self):
        body = (
            b"CC1|20100101000000|a\x0cb\r\n"
            b"CCO|20100101000001|c\x0bd\r"
            b"CC2|20100101000002|end\n"
        )
        row, cues = lacc.parse("test.txt", body)
        self.assertEqual(row["nonempty_cues"], 3)
        self.assertEqual([c["line_no"] for c in cues], [1, 2, 3])
        self.assertEqual([c["text"] for c in cues], ["a\x0cb", "c\x0bd", "end"])

    def test_unparsed(self):
        row, events = lacc.parse(
            "bad.txt", b"CCO|invalid|\xff\nCC3|20100101000000|other"
        )
        self.assertEqual(row["unparsed_cues"], 2)
        self.assertTrue(row["decode_error"])
        self.assertIsNone(row["filename_date"])
        self.assertEqual(events, [])

    def test_zero_and_duplicate_uid(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            uid = b"00000000-0000-4000-8000-000000000001"
            (root / "a.txt").write_bytes(b"% " + uid + b"\nOTS|20100101000000")
            (root / "b.txt").write_bytes(b"UID|" + uid + b"\nCC1|20100101000001|test")
            out = root / "result"
            lacc.build(root, out)
            rows = pq.read_table(out / "recordings.parquet").to_pylist()
            self.assertEqual([r["cue_rows"] for r in rows], [0, 1])
            self.assertEqual(rows[0]["uid"], uid.decode())
            self.assertEqual(rows[0]["uid"], rows[1]["uid"])
            with self.assertRaises(FileExistsError):
                lacc.build(root, out)
            path = out / "cues.parquet"
            cues = pq.read_table(path).to_pylist()
            cues[0]["text"] = "corrupted"
            pq.write_table(lacc.pa.Table.from_pylist(cues), path)
            with self.assertRaisesRegex(ValueError, "Cue mismatch"):
                lacc.verify(out)

    def test_no_dialogue(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_bytes(b"")
            lacc.build(root, root / "out")
            self.assertEqual(pq.read_table(root / "out/cues.parquet").num_rows, 0)

    def test_coverage(self):
        self.assertIn(coverage.report(), (coverage.ROOT / "README.md").read_text())
        rows = pq.read_table(coverage.OUT / "channel_day.parquet").to_pylist()
        dated = [r for r in rows if r["day"]]
        self.assertEqual(len({(r["channel"], r["day"]) for r in dated}), 2617 * 24)
        shows = pq.read_table(coverage.OUT / "show_day.parquet").to_pylist()
        for col in ["with_text", "empty"]:
            by_day = Counter()
            for r in shows:
                by_day[r["day"], r["channel"]] += r[col]
            self.assertTrue(
                all(by_day[r["day"], r["channel"]] == r[col] for r in dated)
            )
        self.assertEqual(sum(r["bracketed"] for r in shows), 114523)
        self.assertEqual(sum(not (r["with_text"] or r["empty"]) for r in shows), 1397)
