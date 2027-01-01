"""Build the paste prompt, self-contained guide and portable skill from source."""
import argparse
from io import BytesIO
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "kaoyan-recall"
OUTPUT = ROOT / "downloads"
REFERENCE = re.compile(r"\[([^\]]+)\]\((references/[a-z0-9-]+\.md)\)")
SOURCES = (
    "SKILL.md", "agents/openai.yaml", "scripts/score.py",
    "references/408.md", "references/math.md", "references/english.md",
    "references/rounds.md", "references/analysis.md", "references/recall.md",
)


def read(path):
    return path.read_text(encoding="utf-8").rstrip() + "\n"


def paste_prompt():
    block = re.findall(r"<!-- lite:start -->\s*~~~text\n(.*?)\n~~~\s*<!-- lite:end -->",
                       read(ROOT / "README.md"), re.S)
    if len(block) != 1:
        raise ValueError("Expected exactly one lite prompt in README.md")
    return (block[0].strip() + "\n").encode("utf-8")


def guide():
    entry = read(SKILL / "SKILL.md")
    if not entry.startswith("---\n") or "\n---\n" not in entry:
        raise ValueError("Missing SKILL.md metadata")
    body = entry.split("\n---\n", 1)[1].strip()
    references = list(dict.fromkeys(path for _, path in REFERENCE.findall(body)))
    if set(references) != {p for p in SOURCES if p.startswith("references/")}:
        raise ValueError("Check the reference links and release file list")
    sections = []
    titles = {}
    for index, path in enumerate(references, start=1):
        text = read(SKILL / path)
        title, rest = text.split("\n", 1)
        if not title.startswith("# "):
            raise ValueError(f"Missing title in {path}")
        titles[path] = f"第{index}章"
        # The single-file guide must work without the optional score script.
        rest = re.sub(r"(?m)^- .*?\]\(\.\./scripts/score\.py\).*$",
                      "- 按上述口径逐题计分并独立复核。分组小计应与总分一致，交叉标签不能重复加分。", rest)
        sections.append(f"# 第{index}章  {title[2:]}\n{rest.rstrip()}")
    body = REFERENCE.sub(lambda m: f"「{m[1]}」（{titles[m[2]]}）", body)
    result = "\n\n".join([body, *sections, "---", read(ROOT / "LICENSE")])
    if re.search(r"references/|scripts/|score\.py|\]\([^)]+\)", result):
        raise ValueError("Unexpected external dependency in the universal guide")
    return result.encode("utf-8")


def skill_zip():
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        for name in (*SOURCES, "LICENSE"):
            source = ROOT / name if name == "LICENSE" else SKILL / name
            info = ZipInfo(f"{SKILL.name}/{name}")
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, read(source).encode("utf-8"))
    return stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify without modifying files")
    args = parser.parse_args()
    outputs = {"kaoyan-recall-lite.txt": paste_prompt(),
               "kaoyan-recall-universal.txt": guide(),
               "kaoyan-recall-skill.zip": skill_zip()}
    if not args.check:
        OUTPUT.mkdir(exist_ok=True)
    for name, data in outputs.items():
        path = OUTPUT / name
        if args.check:
            if not path.is_file() or path.read_bytes() != data:
                raise SystemExit(f"Out of date: {name}. Run python tools/build.py")
        else:
            path.write_bytes(data)
        print(f"{name} ({len(data)} bytes)")


if __name__ == "__main__":
    main()
