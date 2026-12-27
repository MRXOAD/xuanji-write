"""Build a self-contained, offline name-mention map for a novel."""

import argparse
import json
import re
from pathlib import Path

from chapter_paths import extract_chapter_num_from_filename


def read_names(root: Path, override: str | None) -> list[str]:
    if override is None:
        path = root / "设定集" / "角色语料白名单.md"
        if not path.is_file():
            raise ValueError("缺少设定集/角色语料白名单.md，请用 --names 指定人名")
        lines = path.read_text(encoding="utf-8-sig").splitlines()
        names = [
            re.sub(r"^[-*+]\s+", "", line.strip())
            for line in lines
            if not line.strip().startswith(("#", ">"))
        ]
    else:
        names = [name.strip() for name in re.split("[,，]", override)]
    unique = list(dict.fromkeys(filter(None, names)))
    if not unique:
        raise ValueError("角色名单为空，请用 --names 指定人名")
    return unique


def chapter_files(root: Path) -> dict[int, Path]:
    files = {}
    for path in sorted((root / "正文").rglob("*.md")):
        number = extract_chapter_num_from_filename(path.name)
        if number is None or not path.is_file():
            continue
        if number in files:
            raise ValueError(f"章号重复，请核对 {files[number]} 和 {path}")
        files[number] = path
    if not files:
        raise ValueError("正文目录下没有可识别的章节，例如 正文/第0001章.md")
    return dict(sorted(files.items()))


def scan(root: Path, names: list[str]) -> dict:
    chapters = []
    rows = [{"name": name, "hits": {}} for name in names]
    for number, path in chapter_files(root).items():
        chapters.append({"number": number, "path": path.relative_to(root).as_posix()})
        text = path.read_text(encoding="utf-8-sig")
        for row in rows:
            name = row["name"]
            start = text.find(name)
            if start == -1:
                continue
            end = start + len(name)
            # Limit each excerpt to the first matching line.
            left = text.rfind("\n", 0, start) + 1
            right = text.find("\n", end)
            if right < 0:
                right = len(text)
            row["hits"][number] = {
                "count": text.count(name),
                "line": text.count("\n", 0, start) + 1,
                "before": ("…" if start - left > 42 else "") + text[max(left, start - 42):start],
                "after": text[end:min(right, end + 80)] + ("…" if end + 80 < right else ""),
            }
    return {"book": root.name, "chapters": chapters, "rows": rows}


def render(data: dict) -> str:
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
    # Keep manuscript text inside the JSON element, even if it contains closing tags.
    payload = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return template.replace("__CAST_DATA__", payload)


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description="离线生成角色提及图，无需模型或 API 密钥")
    parser.add_argument("--project-root", type=Path, required=True, help="包含正文目录的书稿根目录")
    parser.add_argument("--names", help="逗号分隔的人名，覆盖角色语料白名单")
    parser.add_argument("--output", type=Path, default=Path("cast-map.html"), help="新的 HTML 文件")
    args = parser.parse_args(argv)
    root = args.project_root.expanduser().resolve()
    output = args.output.expanduser()
    if output.suffix.lower() != ".html":
        parser.error("输出文件名应以 .html 结尾")
    try:
        data = scan(root, read_names(root, args.names))
        page = render(data)
        with output.open("x", encoding="utf-8") as stream:
            stream.write(page)
    except FileExistsError:
        parser.error(f"{output} 已存在，请用 --output 换一个文件名")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(f"已生成 {output}，共 {len(data['chapters'])} 章、{len(data['rows'])} 人。报告包含正文摘录，请妥善保管。")


if __name__ == "__main__":
    main()
