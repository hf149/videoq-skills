import copy
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE = ROOT / "skills/claude/videoq-term-index"
CHATGPT = ROOT / "skills/chatgpt/videoq-term-index"


class TermIndexTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "index-data").mkdir()
        self.config = {"subject": "A & B", "playbackBase": "https://example.com/p/"}
        text = (CLAUDE / "references/formats.md").read_text(encoding="utf-8")
        self.sample = json.loads(re.findall(r"```json\n(.*?)```", text, re.S)[1])

    def build(self, *lectures, args=()):
        (self.root / "config.json").write_text(json.dumps(self.config), encoding="utf-8")
        for d in lectures:
            p = self.root / "index-data" / f"{d['courseId']}-{d['videoId']}.json"
            p.write_text(json.dumps(d), encoding="utf-8")
        return subprocess.run([sys.executable, str(CLAUDE / "scripts/build.py"), str(self.root), *args],
                              capture_output=True, text=True, encoding="utf-8")

    def out(self):
        return self.root / "term-index.html"

    def test_documented_example_builds(self):
        r = self.build(self.sample)
        self.assertEqual(r.returncode, 0, r.stderr)
        page = self.out().read_text(encoding="utf-8")
        self.assertIn("A &amp; B 用語さくいん", page)
        self.assertNotIn("/*DATA*/", page)
        self.assertNotIn("/*CONFIG*/", page)

    def test_script_text_is_escaped(self):
        self.sample["terms"][0]["desc"] = "</script><b>/*CONFIG*/{}"
        self.assertEqual(self.build(self.sample).returncode, 0)
        page = self.out().read_text(encoding="utf-8")
        self.assertEqual(page.count("</script>"), 1)
        self.assertIn("/*CONFIG*/{}", page)

    def test_check_does_not_write(self):
        self.assertEqual(self.build(self.sample, args=("--check", "9-9")).returncode, 0)
        self.assertFalse(self.out().exists())

    def test_broken_data_is_rejected(self):
        for key, value in {"kana": "ニチカ", "desc": "この講義で使う処理。", "related": ["ない用語"], "alias": "別名",
                           "scenes": [["2:00", "1:00", "逆順", 1]]}.items():
            with self.subTest(key=key):
                d = copy.deepcopy(self.sample)
                d["terms"][0][key] = value
                r = self.build(d)
                self.assertNotEqual(r.returncode, 0)
                self.assertNotIn("Traceback", r.stderr)
                self.assertFalse(self.out().exists())

    def test_shared_term_must_match(self):
        other = copy.deepcopy(self.sample)
        other["videoId"] = 10
        self.assertEqual(self.build(self.sample, other).returncode, 0)
        other["terms"][0]["desc"] = "別の説明。"
        self.assertIn("説明が講義によって違う", self.build(self.sample, other).stderr)

    def test_versions_share_files(self):
        for name in ("scripts/build.py", "assets/index-template.html", "references/formats.md"):
            self.assertEqual((CLAUDE / name).read_bytes(), (CHATGPT / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
