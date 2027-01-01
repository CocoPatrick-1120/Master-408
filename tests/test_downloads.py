"""Offline checks for the files linked from the project homepage."""
from pathlib import Path
import re
import subprocess
import sys
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
DOWNLOADS = ROOT / "downloads"


class DownloadTests(unittest.TestCase):
    def test_build_is_current(self):
        subprocess.run([sys.executable, str(ROOT / "tools/build.py"), "--check"],
                       check=True, stdout=subprocess.PIPE)

    def test_readme_links(self):
        page = (ROOT / "README.md").read_text(encoding="utf-8")
        for target in re.findall(r"\]\(([^)]+)\)", page):
            if not target.startswith("https://"):
                self.assertTrue((ROOT / target).exists(), target)
        lite = (DOWNLOADS / "kaoyan-recall-lite.txt").read_text(encoding="utf-8")
        self.assertIn(lite, page)
        self.assertLess(len(lite), 1000)

    def test_guide_is_self_contained(self):
        guide = (DOWNLOADS / "kaoyan-recall-universal.txt").read_text(encoding="utf-8")
        chapters = re.findall(r"^# (第\d+章) ", guide, re.M)
        self.assertEqual(len(chapters), 6)
        self.assertCountEqual(chapters, re.findall(r"（(第\d+章)）", guide))
        self.assertNotRegex(guide, r"(?i)score\.py|references/|scripts/|\.codex/|\$kaoyan-recall")

    def test_zip_is_portable(self):
        with ZipFile(DOWNLOADS / "kaoyan-recall-skill.zip") as archive:
            self.assertIsNone(archive.testzip())
            expected = {"kaoyan-recall/SKILL.md", "kaoyan-recall/LICENSE",
                        "kaoyan-recall/agents/openai.yaml", "kaoyan-recall/scripts/score.py"}
            expected.update("kaoyan-recall/references/" + name + ".md" for name in
                            ("408", "analysis", "english", "math", "recall", "rounds"))
            self.assertCountEqual(archive.namelist(), expected)
            for name in expected:
                src = ROOT / "LICENSE" if name.endswith("/LICENSE") else ROOT / "skills" / name
                self.assertEqual(archive.read(name).decode("utf-8").strip(),
                                 src.read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    unittest.main()
