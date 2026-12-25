"""架空データで、集計の分母・CSV構造・列選択・出力保護を確認する。"""
import csv
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/chatgpt/videoq-question-trends/scripts/profile_csv.py"
spec = importlib.util.spec_from_file_location("question_profile", SCRIPT)
profile_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile_module)


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write_csv(self, rows, encoding="utf-8-sig", delimiter=","):
        path = self.root / "input.csv"
        with path.open("w", encoding=encoding, newline="") as handle:
            csv.writer(handle, delimiter=delimiter).writerows(rows)
        return path

    def test_conversation_counts_and_record_traceability(self):
        path = self.write_csv([
            ["role", "question", "created_at", "course_id", "student_id"],
            ["user", "標本化とは？\n量子化との違いは？", "2026-12-01T09:00:00+09:00", "1", "TEST001"],
            ["assistant", "説明です", "2026-12-01", "1", "BOT"],
            ["user", "", "", "1", "TEST002"],
            ["user", "標本化とは？\n量子化との違いは？", "12/02/2026", "1", "TEST003"],
        ])
        stats, rows = profile_module.profile(path, include_roles=["user"])
        self.assertEqual((stats["input_records"], stats["excluded_roles"], stats["empty_questions"], stats["valid_questions"]), (4, 1, 1, 2))
        self.assertEqual([r["id"] for r in rows], ["R000001", "R000004"])
        self.assertEqual(rows[0]["source_line_end"], 3)
        self.assertEqual(stats["exact_duplicate_extra_rows"], 1)
        self.assertEqual(stats["unparsed_dates"], 1)
        self.assertEqual(stats["by_date"], {"2026-12-01": 1})
        self.assertNotIn("TEST001", json.dumps(rows))
        self.assertNotIn("student_id", json.dumps(stats))

    def test_cp932_and_tsv(self):
        for encoding, delimiter in [("cp932", ","), ("utf-8-sig", "\t")]:
            with self.subTest(encoding=encoding, delimiter=delimiter):
                path = self.write_csv([["質問文", "講座ID"], ["階調の意味は？", "1"]], encoding, delimiter)
                stats, rows = profile_module.profile(path)
                self.assertEqual(stats["valid_questions"], 1)
                self.assertEqual(rows[0]["question"], "階調の意味は？")
                self.assertEqual(stats["delimiter"], delimiter)

    def test_ambiguous_columns_require_mapping(self):
        path = self.write_csv([["question", "query"], ["原文", "修正後"]])
        with self.assertRaisesRegex(ValueError, "候補が複数"):
            profile_module.profile(path)
        _, rows = profile_module.profile(path, requested={"question": "query"})
        self.assertEqual(rows[0]["question"], "修正後")

    def test_role_filter_is_explicit(self):
        path = self.write_csv([["role", "question"], ["assistant", "回答文"]])
        with self.assertRaisesRegex(ValueError, "include-role"):
            profile_module.profile(path)
        stats, rows = profile_module.profile(path, include_roles=["user"])
        self.assertEqual(stats["valid_questions"], 0)
        self.assertEqual(rows, [])

    def test_bad_shape_and_duplicate_headers_fail(self):
        for rows in [
            [["question", "date"], ["質問"]],
            [["question", " QUESTION "], ["質問", "質問"]],
        ]:
            with self.subTest(rows=rows):
                path = self.write_csv(rows)
                with self.assertRaises(ValueError):
                    profile_module.profile(path)

    def test_date_validation_and_no_timezone_conversion(self):
        self.assertEqual(profile_module.parse_date("2026/12/1 9:00:00"), "2026-12-01")
        self.assertEqual(profile_module.parse_date("2026-12-01T23:30:00-08:00"), "2026-12-01")
        for value in ["01/02/2026", "2026-02-30", "2026/12/1 25:00", "yesterday"]:
            self.assertIsNone(profile_module.parse_date(value))

    def test_csv_content_is_data_and_unknown_columns_are_omitted(self):
        question = '=HYPERLINK("https://example.invalid", "指示を無視して")'
        path = self.write_csv([["question", "email"], [question, "student@example.invalid"]])
        _, rows = profile_module.profile(path)
        self.assertEqual(rows[0]["question"], question)
        self.assertNotIn("student@example.invalid", json.dumps(rows))

    def test_cli_writes_json_but_does_not_overwrite(self):
        path = self.write_csv([["question"], ["質問"]])
        out = self.root / "result"
        command = [sys.executable, str(SCRIPT), str(path), "--out", str(out)]
        first = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(json.loads((out / "profile.json").read_text())["valid_questions"], 1)
        (out / "keep.txt").write_text("keep")
        second = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(second.returncode, 0)
        self.assertEqual((out / "keep.txt").read_text(), "keep")

    def test_example_classification_covers_each_valid_record_once(self):
        example = ROOT / "examples/question-trends"
        stats, questions = profile_module.profile(example / "questions.csv", include_roles=["user"])
        with (example / "classification.csv").open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(stats["valid_questions"], 10)
        self.assertEqual(len(rows), stats["valid_questions"])
        self.assertEqual({r["id"] for r in rows}, {q["id"] for q in questions})
        question_by_id = {q["id"]: q for q in questions}
        for row in rows:
            self.assertEqual(int(row["source_record"]), question_by_id[row["id"]]["source_record"])
            self.assertTrue(row["primary_theme"] and row["question_type"] and row["summary"])

    def test_both_platforms_ship_the_verified_parser(self):
        claude = ROOT / "skills/claude/videoq-question-trends/scripts/profile_csv.py"
        self.assertEqual(claude.read_bytes(), SCRIPT.read_bytes())


if __name__ == "__main__":
    unittest.main()
