#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一期产物归档到 GitHub 技能仓库的 examples/ 目录，并更新期数索引。

只复制文件 + 更新 INDEX.md，不执行 git commit/push（外部动作由用户确认后手动执行）。

用法：
  python scripts/archive_episode.py \
    --output-dir "C:/Users/Administrator/WorkBuddy/2026-12-19-08-04-15/output" \
    --repo-dir "C:/Users/Administrator/WorkBuddy/2026-12-19-08-04-15/wechat-channel-viral-series" \
    --episode 11 --slug "查账追踪" --title "标题" --template D --theme navy

输出文件统一命名：epNN-成片.mp4 / epNN-封面.png / epNN-录制页.html /
epNN-配置.json / epNN-发布文案.md。源文件名匹配 epNN-<slug>-<关键词>.<ext>
或 epNN-<关键词>.<ext>，找不到则跳过并提示。
"""
import argparse
import pathlib
import re
import shutil

KINDS = [
    ("成片", ".mp4", "成片"),
    ("封面", ".png", "封面"),
    ("录制页", ".html", "录制页"),
    ("配置", ".json", "配置"),
    ("发布文案", ".md", "发布文案"),
]
IDX_HEADER = ("# 期数索引\n\n"
              "每期交付后由 `scripts/archive_episode.py` 归档到这里，"
              "其他电脑 clone 本仓库即可知道生产到第几期并复用参考。\n\n"
              "| 期数 | 标题 | 模板 | 主题 | 成片 | 封面 | 配置 | 文案 |\n"
              "| --- | --- | --- | --- | --- | --- | --- | --- |\n")


def find_source(out, ep, label, ext):
    pats = [
        "ep%02d-*-%s%s" % (ep, label, ext),
        "ep%02d-%s%s" % (ep, label, ext),
    ]
    for pat in pats:
        hits = sorted(out.glob(pat))
        if hits:
            return hits[0]
    return None


def update_index(repo, ep, title, template, theme):
    idx = repo / "examples" / "INDEX.md"
    text = idx.read_text(encoding="utf-8") if idx.exists() else IDX_HEADER
    lines = text.splitlines()
    row = "| %02d | %s | %s | %s | [成片](ep%02d-成片.mp4) | [封面](ep%02d-封面.png) | [配置](ep%02d-配置.json) | [文案](ep%02d-发布文案.md) |" % (
        ep, title.replace("|", "\\|"), template, theme, ep, ep, ep, ep)
    for i, line in enumerate(lines):
        if re.match(r"^\|\s*%02d\s*\|" % ep, line):
            lines[i] = row
            break
    else:
        lines.append(row)
    with open(idx, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines).rstrip() + "\n")
    return idx


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--repo-dir", required=True)
    ap.add_argument("--episode", type=int, required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--template", default="A")
    ap.add_argument("--theme", default="crimson")
    a = ap.parse_args()

    out = pathlib.Path(a.output_dir)
    repo = pathlib.Path(a.repo_dir)
    ex = repo / "examples"
    ex.mkdir(parents=True, exist_ok=True)
    if not out.is_dir():
        raise SystemExit("output dir not found: %s" % out)

    copied, missing = [], []
    for label, ext, _ in KINDS:
        src = find_source(out, a.episode, label, ext)
        if src is None:
            missing.append("%s%s" % (label, ext))
            continue
        dst = ex / ("ep%02d-%s%s" % (a.episode, label, ext))
        if ext in (".html", ".json", ".md"):
            dst.write_bytes(src.read_bytes().replace(b"\r\n", b"\n"))
        else:
            shutil.copy2(src, dst)
        copied.append("%s -> %s (%.1f MB)" % (src.name, dst.name, dst.stat().st_size / 1048576))

    idx = update_index(repo, a.episode, a.title or "（待补标题）", a.template, a.theme)
    for line in copied:
        print("copied", line)
    if missing:
        print("MISSING:", ", ".join(missing))
    print("index updated:", idx)
    print("next: cd %s && git add . && git commit -m 'ep%02d archive' && git push" % (repo, a.episode))


if __name__ == "__main__":
    main()
