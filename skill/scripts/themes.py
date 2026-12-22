#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""可轮换配色主题库（红底 / 藏蓝 / 墨绿 / 深紫 / 石墨）。

用法：各模板脚本生成 HTML 后调用 apply_theme(doc, theme_name)，
把主题变量写进 :root（或第一个 <style> 块），从而覆盖模板默认红色。
模板 CSS 中的颜色必须全部走 var(--xxx)，否则主题切换不会生效。
"""
import re

# 每套主题都提供同名变量，值不同；变量名刻意保留 --red/--gold 等旧名，
# 这样老模板只需把颜色字面量替换成 var()，无需改结构。
THEMES = {
    "crimson": {  # 原版红金（警示感最强，适合高危预警）
        "--red": "#a11212", "--red-dark": "#6d0b0b",
        "--gold": "#f0c96a", "--gold-2": "#e8b84b", "--cream": "#fff6e6",
        "--cream-rgb": "255,246,230", "--gold-rgb": "240,201,106",
        "--red-rgb": "161,18,18", "--sys-red": "#9e1414", "--sys-rgb": "158,20,20",
        "--hit": "#c62828", "--hit-rgb": "198,40,40", "--hit-soft": "#fdecec",
        "--hit-soft-2": "#fff4f4", "--hit-line": "#f7d9d9", "--hit-ink": "#c62828",
        "--ok": "#1f7a4d", "--ok-soft": "#e7f4ec", "--ok-line": "#c4d6cb", "--ok-ink": "#7fa98d",
    },
    "navy": {  # 藏蓝 + 暖金（克制、专业，适合真实案例/查账追踪）
        "--red": "#0d2b4d", "--red-dark": "#061729",
        "--gold": "#f5cf82", "--gold-2": "#e6b95c", "--cream": "#edf5ff",
        "--cream-rgb": "237,245,255", "--gold-rgb": "245,207,130",
        "--red-rgb": "13,43,77", "--sys-red": "#1c6096", "--sys-rgb": "28,96,150",
        "--hit": "#ff7a59", "--hit-rgb": "255,122,89", "--hit-soft": "#fff0e9",
        "--hit-soft-2": "#fff7f2", "--hit-line": "#ffd9c7", "--hit-ink": "#d95636",
        "--ok": "#2ab189", "--ok-soft": "#e6f7f1", "--ok-line": "#bfe9da", "--ok-ink": "#4e9e83",
    },
    "jade": {  # 墨绿 + 金（沉稳、不刺激，适合解读/清单类）
        "--red": "#103d34", "--red-dark": "#07231e",
        "--gold": "#f2d68d", "--gold-2": "#dfbd69", "--cream": "#eefcf4",
        "--cream-rgb": "238,252,244", "--gold-rgb": "242,214,141",
        "--red-rgb": "16,61,52", "--sys-red": "#1a7a63", "--sys-rgb": "26,122,99",
        "--hit": "#ff8a5c", "--hit-rgb": "255,138,92", "--hit-soft": "#fff2ea",
        "--hit-soft-2": "#fff8f3", "--hit-line": "#ffdcc6", "--hit-ink": "#d2653b",
        "--ok": "#4fd1a1", "--ok-soft": "#e4f7ef", "--ok-line": "#b9e8d5", "--ok-ink": "#4a9c7d",
    },
    "violet": {  # 深紫 + 香槟金（差异化强，适合新系列首期）
        "--red": "#2d1648", "--red-dark": "#180a29",
        "--gold": "#f3d59a", "--gold-2": "#e3bb74", "--cream": "#f7f0ff",
        "--cream-rgb": "247,240,255", "--gold-rgb": "243,213,154",
        "--red-rgb": "45,22,72", "--sys-red": "#6b46a8", "--sys-rgb": "107,70,168",
        "--hit": "#ff7b8a", "--hit-rgb": "255,123,138", "--hit-soft": "#fff0f2",
        "--hit-soft-2": "#fff7f8", "--hit-line": "#ffd3da", "--hit-ink": "#d94f61",
        "--ok": "#45c8a0", "--ok-soft": "#e8f8f2", "--ok-line": "#c2ead9", "--ok-ink": "#4f9d83",
    },
    "slate": {  # 石墨蓝灰 + 琥珀（最接近"新闻调查"质感）
        "--red": "#202b3a", "--red-dark": "#0e151f",
        "--gold": "#ffc861", "--gold-2": "#edae43", "--cream": "#f1f5fa",
        "--cream-rgb": "241,245,250", "--gold-rgb": "255,200,97",
        "--red-rgb": "32,43,58", "--sys-red": "#4a6c91", "--sys-rgb": "74,108,145",
        "--hit": "#ff7a6e", "--hit-rgb": "255,122,110", "--hit-soft": "#fff1ef",
        "--hit-soft-2": "#fff8f7", "--hit-line": "#ffd6d1", "--hit-ink": "#d35448",
        "--ok": "#43b98f", "--ok-soft": "#e8f6f1", "--ok-line": "#bde5d6", "--ok-ink": "#549c82",
    },
}

ORDER = ["crimson", "navy", "jade", "violet", "slate"]


def vars_css(name):
    v = THEMES.get(name, THEMES["crimson"])
    return ":root{" + "".join("%s:%s;" % (k, val) for k, val in v.items()) + "}"


def apply_theme(doc, name="crimson"):
    """把主题变量覆盖写进 HTML：优先追加到现有 :root，否则注入第一个 style 块。"""
    if name not in THEMES:
        raise ValueError("unknown theme %r, choose from %s" % (name, ", ".join(ORDER)))
    extra = "".join("%s:%s;" % (k, val) for k, val in THEMES[name].items())

    def repl(m):
        return m.group(0)[:-1] + extra + "}"

    new, n = re.subn(r":root\s*\{[^}]*\}", repl, doc, count=1)
    if n:
        return new
    new, n = re.subn(r"<style>", "<style>" + vars_css(name), doc, count=1)
    if n:
        return new
    raise ValueError("no :root or <style> block found in HTML")


def add_theme_arg(parser, default="crimson"):
    parser.add_argument("--theme", default=default, choices=ORDER,
                        help="配色主题：%s（默认 %s）" % ("/".join(ORDER), default))
