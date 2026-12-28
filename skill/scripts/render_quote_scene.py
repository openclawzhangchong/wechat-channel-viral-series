#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Template H (政策金句逐行出字款): config JSON -> standalone 9:16 HTML.

默认 mode=quote_only（合规发布版）：首帧即「权威来源 + 第一行大字」可直接作封面；
随后正文一行一行蹦出，补出处落款，满屏停留便于截图收藏，最后一屏为「收藏＋温和分享引导」。
**不放产品后台、不放首帧品牌角标、片尾不放品牌名**，避免权威政策与商业推广同框。
旧 mode=with_backend 仅供非官方原文的纯功能演示，不得与政策/机关题材同框。
全部为纯 CSS 动画，供 render_video.py 冻结逐帧截图。
"""
import argparse
import html
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from themes import apply_theme, add_theme_arg  # noqa: E402

CYAN_BY_THEME = {
    "crimson": "#24e4d2",
    "navy": "#35e0d0",
    "jade": "#39e0a8",
    "violet": "#55d9f0",
    "slate": "#4bd8e6",
}
STROKE_BY_THEME = {
    "crimson": "#3a0908",
    "navy": "#061729",
    "jade": "#07231e",
    "violet": "#180a29",
    "slate": "#0e151f",
}

TONE_CLASS = {
    "white": "t-white",
    "gold": "t-gold",
    "hit-outline": "t-hit",
    "cyan": "t-cyan",
    "gold-hit-outline": "t-gold-hit",
}

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--red-dark);
  font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif}
body{position:relative}
.stage{position:absolute;inset:0;overflow:hidden}
.bg{position:absolute;inset:0;
  background:
    linear-gradient(rgba(0,0,0,.3),rgba(0,0,0,.3)),
    repeating-linear-gradient(45deg, rgba(255,255,255,.025) 0 2px, transparent 2px 7px),
    repeating-linear-gradient(-45deg, rgba(0,0,0,.22) 0 2px, transparent 2px 7px),
    radial-gradient(ellipse at 50% 40%, var(--red) 0%, var(--red-dark) 100%);}
.frame{position:absolute;inset:24px;border:3px solid var(--gold);border-radius:8px;opacity:.42;pointer-events:none}
.frame::before,.frame::after{content:"";position:absolute;left:38px;right:38px;height:2px;background:var(--gold);opacity:.9}
.frame::before{top:26px}.frame::after{bottom:26px}

.line-tone{font-weight:900;line-height:1.16;letter-spacing:1px;white-space:nowrap;
  transform-origin:50% 50%}
.t-white{color:var(--cream);-webkit-text-stroke:2px var(--quote-stroke);
  text-shadow:0 8px 0 rgba(0,0,0,.45)}
.t-gold{color:var(--gold);-webkit-text-stroke:3px var(--quote-stroke);
  text-shadow:0 9px 0 rgba(0,0,0,.42)}
.t-hit{color:var(--hit);-webkit-text-stroke:6px var(--cream);
  text-shadow:0 10px 0 rgba(0,0,0,.45)}
.t-cyan{color:var(--cyan);-webkit-text-stroke:3px var(--quote-stroke);
  text-shadow:0 10px 0 rgba(0,0,0,.42)}
.t-gold-hit{color:var(--gold);-webkit-text-stroke:7px var(--hit);
  text-shadow:0 10px 0 rgba(0,0,0,.42)}
.line-gap{margin-top:12px}
.pop{opacity:0;animation:popIn .42s cubic-bezier(.18,.9,.32,1.35) both}
@keyframes popIn{0%{opacity:0;transform:scale(.74) translateY(26px)}
                 100%{opacity:1;transform:scale(1) translateY(0)}}
.brand{position:absolute;top:78px;right:66px;font-size:30px;font-weight:700;
  color:var(--gold);letter-spacing:2px;padding:10px 22px;
  border:2px solid var(--gold);border-radius:6px;
  animation:brandOut .4s linear 3.6s both}
@keyframes brandOut{0%{opacity:1}100%{opacity:0}}
.quote{position:absolute;top:214px;left:0;width:1080px;padding:0 46px;text-align:center}
.source{position:absolute;left:64px;right:64px;top:1440px;text-align:center;opacity:0;
  animation:popIn .5s ease-out both}
.source .rule{width:220px;height:4px;background:var(--gold);margin:0 auto 26px}
.source .date{font-size:40px;font-weight:700;color:var(--cream);letter-spacing:2px}
.source .title{font-size:34px;font-weight:400;color:var(--cream);opacity:.9;margin-top:12px;line-height:1.5}
.src-tag{position:absolute;left:64px;bottom:96px;font-size:26px;color:var(--gold);opacity:.78;letter-spacing:1px}

.card{position:absolute;left:54px;top:206px;width:972px;height:1360px;
  background:#fbfbfd;border:4px solid var(--gold);border-radius:16px;overflow:hidden}
.c-head{height:132px;background:var(--sys-red);display:flex;align-items:center;justify-content:space-between;
  padding:0 36px;border-bottom:6px solid var(--gold)}
.c-head .sys{font-size:44px;font-weight:900;color:var(--cream);letter-spacing:1px}
.c-head .pill{font-size:24px;color:var(--gold);border:2px solid var(--gold);
  padding:8px 16px;border-radius:6px}
.c-sub{height:74px;background:#f3efe9;padding:0 36px;display:flex;align-items:center;
  justify-content:space-between;font-size:28px;color:#5a5f6b;border-bottom:2px solid #e4e0da}
.c-sub b{color:var(--hit-ink)}
.rows{padding:28px 30px}
.row{height:256px;background:#fff;border:2px solid #e3e5ea;border-radius:10px;
  margin-bottom:22px;padding:24px 28px;position:relative;opacity:0;
  animation:popIn .38s ease-out both}
.row.hot{border:4px solid var(--hit);background:var(--hit-soft-2)}
.row .top{display:flex;align-items:baseline;justify-content:space-between}
.row .who{font-size:42px;font-weight:900;color:#1e232c}
.row .time{font-size:28px;color:#6b7280;font-weight:600}
.row .rule{font-size:33px;font-weight:700;color:#2c313c;margin-top:16px;line-height:1.4}
.row .rule em{font-style:normal;color:var(--hit)}
.row .foot{display:flex;justify-content:space-between;align-items:center;margin-top:18px}
.row .cnt{font-size:30px;font-weight:700;color:var(--hit-ink)}
.row .risk{font-size:30px;font-weight:900;color:#fff;background:var(--hit);
  padding:8px 18px;border-radius:6px}
.row .stamp{position:absolute;right:28px;top:78px;font-size:38px;font-weight:900;
  color:var(--gold);border:4px solid var(--gold);padding:6px 14px;border-radius:8px;
  letter-spacing:4px;opacity:0;animation:stampIn .3s ease-out both}
@keyframes stampIn{0%{opacity:0;transform:scale(1.7) rotate(-8deg)}
                   100%{opacity:1;transform:scale(1) rotate(-8deg)}}
.flow{margin:6px 30px 0;padding:22px 26px;background:var(--red-dark);border-radius:10px;
  display:flex;align-items:center;justify-content:space-between;opacity:0;
  animation:popIn .4s ease-out both}
.flow .steps{font-size:30px;font-weight:700;color:var(--cream);letter-spacing:1px}
.flow .steps span{color:var(--gold)}
.flow .score{font-size:32px;font-weight:900;color:var(--gold)}
.solid{position:absolute;left:64px;bottom:88px;font-size:24px;color:var(--cream);opacity:.85;line-height:1.6}
.solid b{color:var(--gold)}

.final{position:absolute;inset:0;display:flex;flex-direction:column;
  align-items:center;justify-content:center;text-align:center;padding:0 60px}
.final .badge{font-size:54px;font-weight:700;color:var(--gold);letter-spacing:5px;
  padding:14px 38px;border:3px solid var(--gold);border-radius:8px}
.final .name{font-size:98px;font-weight:900;color:var(--cream);margin-top:52px;
  -webkit-text-stroke:2px var(--red-dark);text-shadow:0 10px 0 rgba(0,0,0,.4)}
.final .line{font-size:52px;font-weight:700;color:var(--cyan);margin-top:34px}
.final .cta{font-size:38px;font-weight:400;color:var(--cream);opacity:.86;margin-top:26px}
.final .note{position:absolute;bottom:96px;font-size:25px;color:var(--gold);opacity:.8}
.share-badge{font-size:48px;font-weight:700;color:var(--gold);letter-spacing:4px;
  padding:12px 34px;border:3px solid var(--gold);border-radius:8px;opacity:0;
  animation:popIn .4s ease-out both}
.share-head{font-size:104px;font-weight:900;color:var(--gold);margin-top:60px;
  -webkit-text-stroke:3px var(--quote-stroke);text-shadow:0 9px 0 rgba(0,0,0,.4);
  opacity:0;animation:popIn .42s cubic-bezier(.18,.9,.32,1.3) .35s both}
.share-line{font-size:58px;font-weight:700;color:var(--cream);margin-top:24px;
  line-height:1.4;opacity:0;animation:popIn .42s ease-out both}
.share-rule{width:160px;height:4px;background:var(--gold);margin:54px auto 0;opacity:0;
  animation:popIn .4s ease-out 1.35s both}
.share-note{position:absolute;bottom:96px;font-size:25px;color:var(--gold);opacity:.8}
.hook{position:absolute;inset:0;display:flex;flex-direction:column;
  align-items:center;justify-content:center;text-align:center;padding:0 48px}
.hook-badge{font-size:56px;font-weight:900;color:var(--cream);background:var(--hit);
  padding:10px 40px;border-radius:8px;letter-spacing:6px;
  -webkit-text-stroke:1px var(--cream)}
.hook-lines{margin-top:64px;display:flex;flex-direction:column;gap:18px}
.hook-line{font-weight:900;line-height:1.16;white-space:nowrap;letter-spacing:1px}
.hook-sub{font-size:40px;font-weight:700;color:var(--cream);opacity:.9;margin-top:66px}
.hook-foot{position:absolute;bottom:96px;font-size:26px;color:var(--gold);opacity:.85}
"""


def pct(sec, total):
    return round(sec / total * 100.0, 3)


def render_line(item, idx):
    text = html.escape(item["text"])
    size = int(item.get("size", 120))
    tone = TONE_CLASS.get(item.get("tone", "gold"), "t-gold")
    delay = float(item.get("delay", 0))
    cls = "line-tone " + tone
    if idx > 0:
        cls += " line-gap"
    if delay > 0:
        cls += " pop"
        style = ' style="font-size:%dpx;animation-delay:%.2fs"' % (size, delay)
    else:
        style = ' style="font-size:%dpx"' % size
    return '<div class="%s"%s>%s</div>' % (cls, style, text)


def render_rows(backend):
    out = []
    for r in backend.get("rows", []):
        cls = "row hot" if r.get("hot") else "row"
        style = ' style="animation-delay:%.2fs"' % float(r.get("delay", 0))
        rule = html.escape(r.get("rule", ""))
        if r.get("hi"):
            rule += "<em>" + html.escape(r["hi"]) + "</em>"
        rule += html.escape(r.get("rule2", ""))
        stamp = ""
        if r.get("hot") and backend.get("stamp_delay") is not None:
            stamp = '<div class="stamp" style="animation-delay:%.2fs">命中</div>' % float(
                backend["stamp_delay"]
            )
        out.append(
            '<div class="%s"%s>'
            '<div class="top"><div class="who">%s</div><div class="time">%s</div></div>'
            '<div class="rule">%s</div>'
            '<div class="foot"><div class="cnt">%s</div><div class="risk">%s</div></div>'
            '%s</div>'
            % (
                cls, style, html.escape(r.get("who", "")),
                html.escape(r.get("time", "")), rule,
                html.escape(r.get("count", "")), html.escape(r.get("risk", "")),
                stamp,
            )
        )
    return "\n        ".join(out)


def build_html(cfg, theme):
    # quote_only（默认，合规发布版）：纯官方原文逐行出字，不放产品后台、不放品牌角标/品牌名。
    # with_backend（旧版，仅限非官方原文的纯功能演示）：不得与机关/政策原文同框。
    mode = cfg.get("mode", "quote_only")
    quote_only = mode == "quote_only"
    total = float(cfg.get("total", 30.0))
    q_out = float(cfg.get("quote_out", 21.5 if quote_only else 14.55))
    q_gone = q_out + 0.30
    b_in = float(cfg.get("backend_in", 14.4))
    b_full = b_in + 0.45
    b_out = float(cfg.get("backend_out", 25.3))
    b_gone = b_out + 0.50
    f_in = float(cfg.get("final_in", 21.8 if quote_only else 25.6))
    hook = cfg.get("hook") if quote_only else None
    quote_in = float(hook.get("quote_in", 4.8)) if hook else 0.0

    # 单条百分比关键帧控制场景显隐；绝不在同一元素叠两条带 both 的动画
    if hook:
        hook_out = float(hook.get("out", 4.5))
        hook_gone = hook_out + 0.30
        life = "\n".join([
            "#s0{animation:s0life %.2fs linear both}" % total,
            "@keyframes s0life{0%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}"
            % (pct(hook_out, total), pct(hook_gone, total)),
            "#s1{opacity:0;animation:s1life %.2fs linear both}" % total,
            "@keyframes s1life{0%%,%.3f%%{opacity:0}%.3f%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}"
            % (pct(quote_in, total), pct(quote_in + 0.30, total),
               pct(q_out, total), pct(q_gone, total)),
        ])
    else:
        life = "\n".join([
            "#s1{animation:s1life %.2fs linear both}" % total,
            "@keyframes s1life{0%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}"
            % (pct(q_out, total), pct(q_gone, total)),
        ])
    backend = None if quote_only else cfg.get("backend")
    if backend:
        life += "\n" + "\n".join([
            "#s2{opacity:0;animation:s2life %.2fs linear both}" % total,
            "@keyframes s2life{0%%,%.3f%%{opacity:0}%.3f%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}"
            % (pct(b_in, total), pct(b_full, total),
               pct(b_out, total), pct(b_gone, total)),
        ])
    life += "\n" + "\n".join([
        "#s3{opacity:0;animation:s3in .5s linear %.2fs both}" % f_in,
        "@keyframes s3in{0%{opacity:0}100%{opacity:1}}",
    ])

    if hook:
        offset_lines = []
        for x in cfg.get("lines", []):
            d = dict(x)
            d["delay"] = float(d.get("delay", 0)) + quote_in
            offset_lines.append(d)
    else:
        offset_lines = cfg.get("lines", [])
    lines_html = "\n".join(render_line(x, i) for i, x in enumerate(offset_lines))
    source_delay = float(cfg.get("source_delay", 9.1)) + quote_in
    src = ""
    if cfg.get("source_date") or cfg.get("source_title"):
        src = (
            '<div class="source" style="animation-delay:%.2fs">'
            '<div class="rule"></div>'
            '<div class="date">%s</div>'
            '<div class="title">%s</div></div>'
            % (source_delay, html.escape(cfg.get("source_date", "")),
               html.escape(cfg.get("source_title", "")))
        )

    s2 = ""
    if backend:
        steps = backend.get("flow", [])
        steps_html = " <span>›</span> ".join(html.escape(s) for s in steps)
        note_lines = str(backend.get("note", "模拟演示 · 非真实案例")).split("|")
        note_html = "<br>".join(html.escape(x) for x in note_lines)
        s2 = """
  <div id="s2" class="stage">
    <div class="card">
      <div class="c-head"><div class="sys">%s</div><div class="pill">%s</div></div>
      <div class="c-sub"><div>%s</div><div><b>%s</b></div></div>
      <div class="rows">
        %s
      </div>
      <div class="flow" style="animation-delay:%.2fs"><div class="steps">%s</div><div class="score">%s</div></div>
    </div>
    <div class="solid">%s</div>
  </div>
""" % (
            html.escape(backend.get("title", "智策Ai纪检系统 · 预警命中")),
            html.escape(backend.get("pill", "模拟演示")),
            html.escape(backend.get("sub", "")),
            html.escape(backend.get("count", "")),
            render_rows(backend),
            float(backend.get("flow_delay", 21.6)),
            steps_html,
            html.escape(backend.get("score", "")),
            note_html,
        )

    fin = cfg.get("final", {})
    brand_html = "" if quote_only else (
        ('<div class="brand">%s</div>' % html.escape(cfg["brand"])) if cfg.get("brand") else ""
    )
    fin_name = "" if quote_only else html.escape(fin.get("name", cfg.get("brand", "")))
    name_html = ('<div class="name">%s</div>' % fin_name) if fin_name else ""
    fin_badge = html.escape(fin.get("badge", "政策原文 · 收藏对照" if quote_only else "AI监督系列 · 政策金句"))
    fin_line = html.escape(fin.get("line", ""))
    fin_cta = html.escape(fin.get("cta", ""))
    fin_note = html.escape(fin.get("note", cfg.get("source_foot", "官方公开原文摘录")))
    share = cfg.get("share") if quote_only else None
    if share:
        s_lines = []
        for i, text in enumerate(share.get("lines", [])):
            s_lines.append(
                '<div class="share-line" style="animation-delay:%.2fs">%s</div>'
                % (0.75 + i * 0.35, html.escape(text))
            )
        s3 = (
            '  <div id="s3" class="stage">\n'
            '    <div class="final">\n'
            '      <div class="share-badge">%s</div>\n'
            '      <div class="share-head">%s</div>\n'
            '      %s\n'
            '      <div class="share-rule"></div>\n'
            '      <div class="share-note">%s</div>\n'
            '    </div>\n'
            '  </div>'
            % (
                html.escape(share.get("badge", "政策原文 · 收藏对照")),
                html.escape(share.get("headline", "收藏对照")),
                "\n      ".join(s_lines),
                html.escape(share.get("foot", cfg.get("source_foot", ""))),
            )
        )
    else:
        s3 = (
            '  <div id="s3" class="stage">\n'
            '    <div class="final">\n'
            '      <div class="badge">%s</div>\n'
            '      %s\n'
            '      <div class="line">%s</div>\n'
            '      <div class="cta">%s</div>\n'
            '      <div class="note">%s</div>\n'
            '    </div>\n'
            '  </div>'
            % (fin_badge, name_html, fin_line, fin_cta, fin_note)
        )
    s0 = ""
    if hook:
        h_lines = "\n".join(
            '<div class="hook-line %s" style="font-size:%dpx">%s</div>'
            % (TONE_CLASS.get(x.get("tone", "gold"), "t-gold"),
               int(x.get("size", 118)), html.escape(x["text"]))
            for x in hook.get("lines", [])
        )
        s0 = (
            '  <div id="s0" class="stage">\n'
            '    <div class="hook">\n'
            '      %s\n'
            '      <div class="hook-lines">%s</div>\n'
            '      %s\n'
            '      <div class="hook-foot">%s</div>\n'
            '    </div>\n'
            '  </div>'
            % (
                ('<div class="hook-badge">%s</div>' % html.escape(hook["badge"]))
                if hook.get("badge") else "",
                h_lines,
                ('<div class="hook-sub">%s</div>' % html.escape(hook["sub"]))
                if hook.get("sub") else "",
                html.escape(hook.get("foot", cfg.get("source_foot", ""))),
            )
        )
    doc = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=1080, initial-scale=1">
<title>%s</title>
<style>
:root{--cyan:%s;--quote-stroke:%s;--ink:#1e232c;--hit-soft-2:#fff8f5}
%s
%s
</style>
</head>
<body data-total="%.2f">
<div class="stage">
  <div class="bg"></div><div class="frame"></div>
%s
  <div id="s1" class="stage">
    %s
    <div class="quote">
      <div class="line-tone t-white" style="font-size:%dpx">%s</div>
      %s
    </div>
    %s
    <div class="src-tag">%s</div>
  </div>
%s
%s
</div>
</body>
</html>
""" % (
        html.escape(cfg.get("page_title", "政策金句")),
        CYAN_BY_THEME.get(theme, CYAN_BY_THEME["crimson"]),
        STROKE_BY_THEME.get(theme, STROKE_BY_THEME["crimson"]),
        CSS, life, total,
        s0,
        brand_html,
        int(cfg.get("source_size", 94)),
        html.escape(cfg.get("source_line", "中纪委网站：")),
        lines_html,
        src,
        html.escape(cfg.get("source_foot", "")),
        s2,
        s3,
    )
    return apply_theme(doc, theme)


def write_caption(cfg, html_path):
    post = cfg.get("post")
    if not post:
        return None
    out = html_path.with_name(html_path.stem + "-发布文案.md")
    parts = ["# %s｜发布文案\n" % cfg.get("page_title", "政策金句")]
    parts.append("## 主推标题\n%s\n" % post.get("title", ""))
    alts = post.get("alt_titles", [])
    if alts:
        parts.append("## 备选标题\n" + "\n".join("%d. %s" % (i + 1, a) for i, a in enumerate(alts)) + "\n")
    tags = " ".join(post.get("hashtags", []))
    parts.append("## 话题标签\n%s\n" % tags)
    parts.append("## 可直接粘贴正文\n%s\n%s\n" % (post.get("title", ""), tags))
    if cfg.get("source_title"):
        quote_only = cfg.get("mode", "quote_only") == "quote_only"
        share = cfg.get("share") if quote_only else None
        share_tip = ("- 末尾分享引导为泛化职业群体、非利诱非胁迫，勿改成点名特定个人或「火速转发」式措辞。\n"
                     if share else "")
        note = ("## 合规备注\n- 大字逐字摘录自官方公开原文，画面已标注来源、日期与原文标题。\n"
                "- 合规发布版：不放产品后台、不放品牌角标，避免权威政策与商业推广同框；产品演示请另发独立视频。\n"
                + share_tip +
                "- 不用于商业合作/互选/直播时政内容。\n") if quote_only else (
                "## 合规备注\n- 末屏后台为功能示意，数据均为模拟，常驻「模拟演示 · 非真实案例」标注。\n"
                "- 仅限非官方原文/非机关题材的功能演示，不得与政策原文同框。\n")
        parts.append(note)
    out.write_text("\n".join(parts), encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--output", required=True)
    add_theme_arg(ap, "crimson")
    args = ap.parse_args()
    cfg = json.loads(pathlib.Path(args.config).read_text(encoding="utf-8"))
    out = pathlib.Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build_html(cfg, args.theme), encoding="utf-8")
    print(out)
    cap = write_caption(cfg, out)
    if cap:
        print(cap)


if __name__ == "__main__":
    raise SystemExit(main())
