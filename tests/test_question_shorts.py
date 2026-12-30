"""質問ショート動画の確認。質問は架空。"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "skills/claude/videoq-question-shorts/scripts/build.py"


def short(**extra):
    return {"question": "架空の質問ですか？</script>", "point": "架空の要点です。", "lecture": "1-2", "start": "0:05",
            "end": "0:15.5", "questionIds": ["SECRET_ID_1"], "reason": "SECRET_REASON", **extra}


BASE = {"subject": "架空の科目", "playbackBase": "https://example.invalid/play/", "lectures": {"1-2": {"title": "架空の講義", "lastSubtitleSeconds": 39}},
        "shorts": [short(), short(start="0:20", end="0:30", questionIds=["SECRET_ID_2"])],
        "skipped": [{"question": "SECRET_SKIP", "questionIds": ["SECRET_ID_3"], "reason": "扱わない"}]}


class ShortsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def run_build(self, data, *options):
        (self.root / "shorts.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return subprocess.run([sys.executable, str(BUILD), str(self.root), *options], capture_output=True, text=True)

    def test_build(self):
        r = self.run_build(BASE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual({p.name for p in self.root.iterdir()}, {"shorts.json", "question-shorts.html", "teacher-check.md"})
        html = (self.root / "question-shorts.html").read_text(encoding="utf-8")
        self.assertNotIn("SECRET", html)
        self.assertEqual(html.count("</script>"), 1)
        for x in ('"v": "1/2", "a": 5.0, "b": 15.5', 'BASE="https://example.invalid/play/"'):
            self.assertIn(x, html)
        table = (self.root / "teacher-check.md").read_text(encoding="utf-8")
        for x in ("SECRET_ID_1", "SECRET_REASON", "SECRET_SKIP"):
            self.assertIn(x, table)

    def test_bad_input_stops(self):
        def lec(**x):
            d = copy.deepcopy(BASE)
            d["lectures"]["1-2"].update(x)
            return d
        cases = {"lectures 1-2": [lec(title="")], "playbackBase": [{**BASE, "playbackBase": "http://example.invalid/"}]}
        for word, s in (("長さは", short(end="0:07")), ("超えている", short(start="0:25", end="0:50")),
                        ("時刻は", short(start="5秒")), ("長すぎて", short(point="長い要点。" * 60)),
                        ("講義 9-9", short(lecture="9-9")), ("空の項目", short(point=" ")),
                        ("両方", short(questionIds=["SECRET_ID_3"]))):
            cases[word] = [{**BASE, "shorts": [s]}]
        cases["でも使っている"] = [{**BASE, "shorts": [short(), short()]}]
        for word, (data,) in cases.items():
            with self.subTest(word):
                r = self.run_build(data, "--check")
                self.assertEqual(r.returncode, 1)
                self.assertIn(word, r.stderr)


if __name__ == "__main__":
    unittest.main()
