"""get_chat_historyの読み込みの確認。すべて架空データ。"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = [ROOT / "skills" / v / "videoq-question-trends/scripts/profile_history.py" for v in ("claude", "chatgpt")]


def item(i, question="標本化とは何ですか。", **extra):
    return {"id": i, "course": 7, "question": question, "answer": "SECRET_ANSWER",
            "asked_by": {"user_id": "U_SECRET", "username": "NAME_SECRET", "email": "secret@example.invalid"},
            "citations": [{"id": 1, "video_id": 3, "title": "架空の講義", "start_time": "00:01:00", "end_time": None}],
            "is_shared_origin": False, "feedback": None, "created_at": "2026-12-01T20:00:00.000Z", **extra}


def page(items, total):
    return {"meta": {"total": total}, "history": items}


class HistoryTest(unittest.TestCase):
    def run_script(self, pages, *options):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            files = []
            for n, p in enumerate(pages):
                files.append(d / f"p{n}.json")
                files[-1].write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPTS[0]), *map(str, files), "--out", str(d / "out"), *options],
                               capture_output=True, text=True)
            if r.returncode:
                return r, None, None
            return r, *(json.loads((d / "out" / f).read_text(encoding="utf-8")) for f in ("profile.json", "questions.json"))

    def test_same_program_in_both_versions(self):
        self.assertEqual(SCRIPTS[0].read_bytes(), SCRIPTS[1].read_bytes())

    def test_pages_merge_and_overlap_is_not_double_counted(self):
        ids = list(range(60, 0, -1))
        pages = [page([item(i) for i in ids[a:b]], 60) for a, b in ((0, 25), (24, 49), (49, 60))]
        _, stats, questions = self.run_script(pages)
        self.assertEqual((stats["valid_questions"], stats["repeated_across_pages"], stats["complete"]), (60, 1, True))
        self.assertEqual([q["id"] for q in questions], [f"Q{i}" for i in range(1, 61)])

    def test_identity_and_answer_are_not_copied(self):
        r, stats, questions = self.run_script([page([item(1)], 1)])
        text = json.dumps([stats, questions], ensure_ascii=False) + r.stdout
        for secret in ("SECRET", "secret@", "asked_by", "answer"):
            self.assertNotIn(secret, text)

    def test_partial_fetch_is_reported(self):
        r, stats, _ = self.run_script([page([item(i) for i in range(25)], 40)])
        self.assertFalse(stats["complete"])
        self.assertIn("全件を読めていません", r.stdout)

    def test_total_changed_while_fetching(self):
        r, _, _ = self.run_script([page([item(2)], 2), page([item(1)], 3)])
        self.assertIn("件数が変わりました", r.stdout)

    def test_day_uses_given_offset(self):
        self.assertEqual(self.run_script([page([item(1)], 1)])[1]["by_date"], {"2026-12-01": 1})
        self.assertEqual(self.run_script([page([item(1)], 1)], "--utc-offset", "+09:00")[1]["by_date"], {"2026-12-02": 1})

    def test_feedback_empty_and_duplicates(self):
        items = [item(1, feedback="good"), item(2, feedback="bad"), item(3, " "), item(4, "量子化とは。")]
        _, stats, _ = self.run_script([page(items, 4)])
        self.assertEqual(stats["by_feedback"], {"good": 1, "bad": 1, "none": 1})
        self.assertEqual((stats["empty_questions"], stats["valid_questions"], stats["exact_duplicate_extra_rows"]), (1, 3, 1))

    def test_no_questions(self):
        _, stats, questions = self.run_script([page([], 0)])
        self.assertEqual((stats["valid_questions"], stats["complete"], questions), (0, True, []))
        self.assertFalse(self.run_script([page([], 5)])[1]["complete"])

    def lecture_pages(self):
        """60問：4の倍数は動画3を引用、4で割って1余れば動画9だけを引用、残りは引用なし。"""
        cite = lambda v: [{"id": 1, "video_id": v, "title": "架空", "start_time": "00:01:00", "end_time": None}]
        items = [item(i, f"質問{i}", citations=cite(3) if i % 4 == 0 else cite(9) if i % 4 == 1 else [])
                 for i in range(60, 0, -1)]
        return [page(items[a:a + 25], 60) for a in (0, 25, 50)]

    def run_lecture(self, pages, decisions, *options):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "decisions.json"
            f.write_text(json.dumps(decisions, ensure_ascii=False), encoding="utf-8")
            return self.run_script(pages, "--video", "3", "--decisions", str(f), *options)

    def test_lecture_lists_questions_to_judge(self):
        r, stats, questions = self.run_script(self.lecture_pages(), "--video", "3")
        self.assertEqual([stats["lecture"][k] for k in ("cited", "cited_other_only", "no_citation")], [15, 15, 30])
        self.assertEqual(len(stats["lecture"]["needs_decision"]), 45)
        self.assertEqual(len(questions), 60)
        self.assertIn("まだ選んでいません", r.stdout)

    def test_lecture_collects_cited_and_judged_questions(self):
        want = {2, 5, 59}
        decisions = {f"Q{i}": {"include": i in want, "reason": "架空の理由"} for i in range(1, 61) if i % 4}
        decisions["Q8"] = {"include": False, "reason": "別の回の内容"}
        _, stats, questions = self.run_lecture(self.lecture_pages(), decisions)
        expected = sorted(({i for i in range(1, 61) if i % 4 == 0} | want) - {8})
        self.assertEqual([q["source_record"] for q in questions], expected)
        self.assertEqual((stats["valid_questions"], stats["input_records"], stats["complete"]), (17, 60, True))
        self.assertEqual((stats["lecture"]["by_citation"], stats["lecture"]["by_content"]), (14, 3))
        self.assertEqual(sum(stats["by_feedback"].values()), 17)
        self.assertEqual(len(stats["lecture"]["excluded_ids"]) + 17, 60)

    def test_lecture_stops_on_missing_or_bad_decisions(self):
        full = {f"Q{i}": {"include": False, "reason": "別の回"} for i in range(1, 61) if i % 4}
        self.assertEqual(self.run_lecture(self.lecture_pages(), full)[0].returncode, 0)
        missing = {k: v for k, v in full.items() if k != "Q2"}
        r = self.run_lecture(self.lecture_pages(), missing)[0]
        self.assertEqual(r.returncode, 2)
        self.assertIn("Q2", r.stderr)
        for bad in ({**full, "Q999": full["Q1"]}, {**full, "Q1": {"include": True, "reason": " "}},
                    {**full, "Q1": {"include": "yes", "reason": "x"}}, []):
            self.assertEqual(self.run_lecture(self.lecture_pages(), bad)[0].returncode, 2, bad)

    def test_lecture_from_partial_history_is_not_called_all(self):
        decisions = {f"Q{i}": {"include": False, "reason": "別の回"} for i in range(36, 61) if i % 4}
        r, stats, _ = self.run_lecture(self.lecture_pages()[:1], decisions)
        self.assertFalse(stats["complete"])
        self.assertIn("すべて集めたとは言えません", r.stdout)

    def test_lecture_wrong_video_and_mixed_courses(self):
        self.assertIn("動画IDが正しいか", self.run_script(self.lecture_pages(), "--video", "77")[0].stdout)
        mixed = [page([item(1)], 1), page([item(2, course=8)], 1)]
        self.assertEqual(self.run_script(mixed, "--video", "3")[0].returncode, 2)

    def test_bad_input_stops(self):
        for bad in ({"history": [item(1)]}, page([item("1")], 1), page([item(1), item(2, course=8)], 2),
                    page([item(1, feedback="great")], 1), {"error": "x"}):
            r, _, _ = self.run_script([bad])
            self.assertEqual(r.returncode, 2, bad)
        self.assertEqual(self.run_script([page([item(1)], 1), page([item(1, "別の質問")], 1)])[0].returncode, 2)


if __name__ == "__main__":
    unittest.main()
