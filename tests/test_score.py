"""Run from the repository root with python -m unittest discover -s tests."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "skills" / "kaoyan-recall" / "scripts"
sys.path.insert(0, str(SCRIPTS))
from score import score


class ScoreTests(unittest.TestCase):
    def test_full_round(self):
        subjects = ["数据结构", "计组", "操作系统", "计网"]
        rows = [
            dict(id=i, key="A", answer="B" if i in (3, 4, 15) else "A",
                 section="常规" if i <= 12 else ("推理" if i <= 14 else "延伸"),
                 subject=subjects[((i - 1) // 3) % 4], review="旧" if i % 3 == 0 else "新",
                 combo=i <= 5)
            for i in range(1, 17)
        ]
        g = score(rows)["统计"]
        for name, pair in {
            "常规": (20, 24), "推理": (4, 4), "延伸": (2, 4), "合计": (26, 32),
            "常规/组合判断": (6, 10), "常规/旧题": (6, 8), "常规/新题": (14, 16),
            "常规/数据结构": (4, 6), "常规/计网": (6, 6)
        }.items():
            self.assertEqual((g[name]["得分"], g[name]["有效满分"]), pair)

    def test_partial_and_void(self):
        rows = [dict(id=1, answer=" c？", key="C"), dict(id=2, void=True),
                dict(id=3, answer="不会", key="B"), dict(id=4, key="D")]
        r = score(rows)
        g = r["统计"]["合计"]
        self.assertEqual((g["得分"], g["已判满分"], g["有效满分"]), (2, 4, 6))
        self.assertEqual([r[k] for k in ("存疑", "作废", "不会", "待交")], [[1], [2], [3], [4]])
        self.assertEqual(r["错题"], [3])

    def test_invalid(self):
        for rows in ([], [dict(id=1, key="X")], [dict(id=2, key="A")] * 2,
                     [dict(id=2, answer="AB", key="A")], [dict(id=1, key="C", void="false")]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                score(rows)

    def test_no_submissions(self):
        self.assertIsNone(score([dict(id=1, key="A")])["统计"]["合计"]["已判正确率"])
        self.assertEqual(score([dict(id=1, void=True)])["统计"], {})

    def test_cli(self):
        payload = json.dumps([dict(id=1, key="D", answer="d", review="旧")], ensure_ascii=False)
        run = subprocess.run([sys.executable, str(SCRIPTS / "score.py"), "--points", "1"],
                             input=payload.encode("utf-8-sig"), capture_output=True, check=True)
        self.assertEqual(json.loads(run.stdout)["统计"]["常规/旧题"]["得分"], 1)


if __name__ == "__main__":
    unittest.main()
