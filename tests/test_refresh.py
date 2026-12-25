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
