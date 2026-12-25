import sys
from pathlib import Path
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import refresh_profile as p

class RefreshTest(unittest.TestCase):
    def test_public_only(self):
        def mock(path):
            name = path.removeprefix("repos/")
            if "/commits/" in name:
                assert "subscription-converter" not in name
                return {"sha":"a"*40, "commit":{"committer":{"date":"2026-12-25T01:00:00Z"}}}
            return {"private":"subscription-converter" in name, "full_name":name,"default_branch":"main","stargazers_count":2,"forks_count":1}
        rendered=p.render(mock)
        self.assertIn("Vanyu Skill",rendered)
        self.assertNotIn("subscription-converter",rendered)
        self.assertIn("2026-12-25",rendered)
    def test_only_marked_section(self):
        text="keep\n"+p.START+"\nold\n"+p.END+"\nkeep"
        out=p.update(text,"new")
        self.assertEqual(out,"keep\n"+p.START+"\nnew\n"+p.END+"\nkeep")
        self.assertEqual(p.update(out,"new"),out)
        with self.assertRaises(ValueError):p.update("no markers","new")

    def test_bilingual_tables_from_same_data(self):
        rows = [("2026-12-25", "Blog", "博客", "vanyu-hk/vanyu-hk.github.io", "a"*40, 2, 1)]
        chinese, english = p.render_rows(rows, "zh"), p.render_rows(rows, "en")
        self.assertIn("[博客]", chinese)
        self.assertIn("[Blog]", english)
        self.assertIn("最新提交", chinese)
        self.assertIn("Last commit", english)
        for v in ("2026-12-25", "a"*40, "| 2 | 1 |"):
            self.assertIn(v, chinese)
            self.assertIn(v, english)
