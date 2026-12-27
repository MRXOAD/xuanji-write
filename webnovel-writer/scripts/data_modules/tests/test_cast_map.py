"""Exercise the same scanner, template and CLI used by the offline demo."""

import json
from pathlib import Path

import pytest

from cast_map import main, read_names, render, scan


@pytest.fixture
def book(tmp_path):
    folder = tmp_path / "正文"
    volume = folder / "第1卷"
    volume.mkdir(parents=True)
    (folder / "第10章.md").write_text("小夏问候小夏。", encoding="utf-8")
    (volume / "第002章-电话.md").write_text(
        "# 电话\n\n“是小夏吗？”\n小夏点头。", encoding="utf-8-sig"
    )
    (folder / "笔记.md").write_text("小冬", encoding="utf-8")
    return tmp_path


def test_whitelist_and_explicit_names(book):
    folder = book / "设定集"
    folder.mkdir()
    (folder / "角色语料白名单.md").write_text(
        "# 人物\n> 说明\n\n- 小夏\n小冬\n* 小夏\n", encoding="utf-8-sig"
    )
    assert read_names(book, None) == ["小夏", "小冬"]
    assert read_names(book, " 阿青，小冬, 阿青,") == ["阿青", "小冬"]


def test_scan_counts_first_line_and_missing_names(book):
    data = scan(book, ["小夏", "小冬"])
    assert data["chapters"] == [
        {"number": 2, "path": "正文/第1卷/第002章-电话.md"},
        {"number": 10, "path": "正文/第10章.md"},
    ]
    hits = data["rows"][0]["hits"]
    assert hits[2] == {"count": 2, "line": 3, "before": "“是", "after": "吗？”"}
    assert hits[10] == {"count": 2, "line": 1, "before": "", "after": "问候小夏。"}
    assert data["rows"][1] == {"name": "小冬", "hits": {}}


def test_script_like_text_round_trips_without_absolute_paths(book):
    text = "小夏</script><img> & <b>"
    (book / "正文" / "第3章.md").write_text(text, encoding="utf-8")
    page = render(scan(book, ["小夏"]))
    assert "</script><img>" not in page
    assert str(book) not in page
    payload = page.split('id="data">', 1)[1].split("</script>", 1)[0]
    hit = json.loads(payload)["rows"][0]["hits"]["3"]
    assert "小夏" + hit["after"] == text


def test_duplicate_chapter_in_another_folder(book):
    (book / "正文" / "第2章.md").write_text("小冬", encoding="utf-8")
    with pytest.raises(ValueError, match="章号重复"):
        scan(book, ["小冬"])


def test_missing_inputs(tmp_path):
    with pytest.raises(ValueError, match="缺少"):
        read_names(tmp_path, None)
    with pytest.raises(ValueError, match="名单为空"):
        read_names(tmp_path, "， ,")
    with pytest.raises(ValueError, match="没有可识别的章节"):
        scan(tmp_path, ["小夏"])


def test_demo_from_other_working_directory(tmp_path, monkeypatch, capsys):
    demo = Path(__file__).resolve().parents[4] / "examples" / "demo-都市悬疑"
    monkeypatch.chdir(tmp_path)
    args = ["--project-root", str(demo)]
    main(args)
    report = tmp_path / "cast-map.html"
    page = report.read_text(encoding="utf-8")
    assert "角色提及图" in page and "__CAST_DATA__" not in page
    assert "3 章、7 人" in capsys.readouterr().out
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2 and "已存在" in capsys.readouterr().err
    assert report.read_text(encoding="utf-8") == page
    with pytest.raises(SystemExit) as exc:
        main(args + ["--output", "book.md"])
    assert exc.value.code == 2 and ".html" in capsys.readouterr().err
    assert not (tmp_path / "book.md").exists()
