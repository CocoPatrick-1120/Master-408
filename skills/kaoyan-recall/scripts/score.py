"""Score single-choice practice from a UTF-8 JSON array. Python 3.9+.

Run: python score.py round.json  (or pipe JSON to standard input).
Each item has a unique positive integer id, a verified key A-D, and an
optional answer A-D, A?, ?, 不会 or null (pending). A bare ? means unsure
without a choice and is pending. Use void:true to exclude an invalid item.
Optional tags: section (常规/推理/延伸), subject, review (新/旧), combo (bool).
Tags other than section are grouped within 常规. Percentages are unweighted
accuracy, two points per correct by default. No data is written to disk.
"""
import argparse
import json
from pathlib import Path
import sys


def choice(value):
    return value.strip().upper() if isinstance(value, str) else ""


def score(rows, points=2):
    if not isinstance(rows, list) or not rows:
        raise ValueError("需要非空题目数组")
    if type(points) is not int or points < 1:
        raise ValueError("每题分值须为正整数")
    seen = set()
    groups = {}
    result = {"统计": groups, "错题": [], "不会": [], "存疑": [], "待交": [], "作废": []}
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("每项须为对象")
        i = row.get("id")
        if type(i) is not int or i < 1 or i in seen:
            raise ValueError(f"题号无效或重复 {i}")
        seen.add(i)
        for flag in ("void", "combo"):
            if type(row.get(flag, False)) is not bool:
                raise ValueError(f"第{i}题 {flag} 须为布尔值")
        if row.get("void"):
            result["作废"].append(i)
            continue
        section = row.get("section", "常规")
        if section not in ("常规", "推理", "延伸"):
            raise ValueError(f"第{i}题分组无效")
        names = ["合计", section]
        if section == "常规":
            if "subject" in row:
                subject = row["subject"]
                if not isinstance(subject, str) or not subject.strip():
                    raise ValueError(f"第{i}题科目无效")
                names.append("常规/" + subject.strip())
            if "review" in row:
                if row["review"] not in ("新", "旧"):
                    raise ValueError(f"第{i}题新旧标签无效")
                names.append("常规/" + row["review"] + "题")
            if row.get("combo"):
                names.append("常规/组合判断")
        key = choice(row.get("key"))
        if key not in ("A", "B", "C", "D"):
            raise ValueError(f"第{i}题缺少有效答案键")
        raw = row.get("answer")
        if raw is not None and not isinstance(raw, str):
            raise ValueError(f"第{i}题作答格式无效")
        answer = choice(raw).replace("？", "?")
        pending = answer in ("", "?")
        if pending:
            result["待交"].append(i)
        else:
            if answer.endswith("?"):
                answer = answer[:-1].strip()
                result["存疑"].append(i)
            if answer == "不会":
                result["不会"].append(i)
            elif answer not in ("A", "B", "C", "D"):
                raise ValueError(f"第{i}题作答格式无效")
            if answer != key:
                result["错题"].append(i)
        for name in dict.fromkeys(names):
            g = groups.setdefault(name, {"正确": 0, "已判": 0, "有效": 0})
            g["有效"] += 1
            g["已判"] += int(not pending)
            g["正确"] += int(answer == key)
    for g in groups.values():
        g["得分"] = g["正确"] * points
        g["已判满分"] = g["已判"] * points
        g["有效满分"] = g["有效"] * points
        g["已判正确率"] = f'{g["正确"]/g["已判"]:.1%}' if g["已判"] else None
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path)
    parser.add_argument("--points", type=int, default=2)
    args = parser.parse_args()
    try:
        data = args.file.read_bytes() if args.file else sys.stdin.buffer.read()
        report = score(json.loads(data.decode("utf-8-sig")), args.points)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    sys.stdout.buffer.write((json.dumps(report, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
