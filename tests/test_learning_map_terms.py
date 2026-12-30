"""架空データで、学習マップへの用語の追加と、用語なしのデータの互換性を確認する。"""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAUDE = ROOT / "skills/claude/videoq-learning-map"
CHATGPT = ROOT / "skills/chatgpt/videoq-learning-map"
BASE = "https://example.com/api/materials-playback/1/2?t="


def node(i, label, seconds, url=BASE):
    return {"id": i, "label": label, "summary": "説明", "seconds": seconds, "url": f"{url}{seconds}"}


def term(name, *scenes):
    return {"name": name, "kana": "よみ", "en": "", "alias": ["別名"], "desc": "用語の説明。", "related": [],
            "scenes": [[a, b, "見出し", main] for a, b, main in scenes]}


class LearningMapTermsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "index-data").mkdir()
        self.graph = {"title": "科目", "intro": "流れ", "source": "架空", "edges": [], "lectures": [
            {"title": "第1回", "nodes": [node("a", "甲", 10), node("b", "乙", 100)]}]}
        self.terms = [term("甲", ("0:10", "0:30", 1)), term("前", ("0:05", "0:08", 1)),
                      term("丙", ("0:20", "0:30", 0), ("2:00", "2:30", 1))]

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(CLAUDE / "scripts" / name), *map(str, args)],
                              capture_output=True, text=True, encoding="utf-8")

    def attach(self):
        (self.root / "graph.json").write_text(json.dumps(self.graph), encoding="utf-8")
        (self.root / "index-data/1-2.json").write_text(
            json.dumps({"courseId": 1, "videoId": 2, "terms": self.terms}), encoding="utf-8")
        out = self.root / "out.json"
        r = self.run_script("attach_terms.py", self.root / "graph.json", self.root / "index-data", out)
        return r, json.loads(out.read_text(encoding="utf-8")) if r.returncode == 0 else None

    def labels(self, data):
        return [[t["label"] for t in n["terms"]] for n in data["lectures"][0]["nodes"]]

    def test_terms_follow_main_scene(self):
        r, data = self.attach()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.labels(data), [["前"], ["丙"]])
        self.assertEqual(data["lectures"][0]["nodes"][0]["words"], ["よみ", "別名"])
        self.assertEqual(data["lectures"][0]["nodes"][1]["terms"][0]["url"], BASE + "120")

    def test_place_can_be_chosen(self):
        self.graph["lectures"][0]["termPlaces"] = {"丙": "a"}
        _, data = self.attach()
        self.assertEqual(self.labels(data), [["前", "丙"], []])
        self.assertEqual(data["lectures"][0]["nodes"][0]["terms"][1]["seconds"], 20)
        self.graph["lectures"][0]["termPlaces"] = {"ない": "a"}
        r, _ = self.attach()
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)

    def test_course_page_links(self):
        base = "https://example.com/videos/courses/1?video=2&t="
        self.graph["lectures"][0]["nodes"] = [node("a", "甲", 10, base), node("b", "乙", 100, base)]
        _, data = self.attach()
        self.assertEqual(data["lectures"][0]["nodes"][1]["terms"][0]["url"], base + "120")

    def test_page_with_and_without_terms(self):
        plain = copy.deepcopy(self.graph)
        _, data = self.attach()
        for source, level in ((plain, False), (data, True)):
            (self.root / "g.json").write_text(json.dumps(source), encoding="utf-8")
            r = self.run_script("build.py", self.root / "g.json", self.root / "map.html")
            self.assertEqual(r.returncode, 0, r.stderr)
            page = (self.root / "map.html").read_text(encoding="utf-8")
            self.assertEqual('<svg data-level="term"' in page, level)
            self.assertNotIn("@@", page)

    def test_versions_share_files(self):
        for name in ("scripts/build.py", "scripts/attach_terms.py", "assets/map.html"):
            self.assertEqual((CLAUDE / name).read_bytes(), (CHATGPT / name).read_bytes(), name)


if __name__ == "__main__":
    unittest.main()
