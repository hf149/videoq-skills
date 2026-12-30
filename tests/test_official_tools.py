"""手順書に出てくるツール名が、VideoQ公式MCP(2026-12-30時点の25ツール)にあるかを確かめる。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
READ = set("""list_courses get_course get_course_info search_scenes overview_video skim_video read_video_window
inspect_clip focus_clip get_chat_history get_chat_analytics list_videos get_video list_tags""".split())
WRITE = set("""request_video_upload confirm_video_upload create_youtube_video create_course add_video_to_course
remove_video_from_course create_tag update_tag delete_tag add_tags_to_video remove_tag_from_video""".split())
VERBS = r"(?:list|get|search|overview|skim|read|inspect|focus|play|request|confirm|create|add|remove|update|delete)"
MANUALS = sorted(p for p in (ROOT / "skills").rglob("*.md"))


class OfficialToolsTest(unittest.TestCase):
    def test_count(self):
        self.assertEqual(len(READ | WRITE), 25)

    def test_only_official_read_tools(self):
        self.assertTrue(MANUALS)
        for path in MANUALS:
            names = set(re.findall(rf"\b{VERBS}_[a-z_]+\b", path.read_text(encoding="utf-8")))
            self.assertLessEqual(names, READ, path.relative_to(ROOT))

    def test_manuals_do_not_name_the_lab_server(self):
        for path in MANUALS:
            self.assertNotIn("ts.net", path.read_text(encoding="utf-8"), path.relative_to(ROOT))


if __name__ == "__main__":
    unittest.main()
