#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板 F · 手机竖屏「AI 深度思考」慢速滚动推演（纯前端）。

整期是一条手机竖屏的思考流：不切页，而是慢速分段滚动一串弹窗卡片，
每张卡片按「检索 → 比对 → 命中 → 关联」逐行显现，模拟大模型深度思考
把一条公开通报里的多条线索一点点点出来，最后串成前后关联的证据链。

纯前端 HTML + CSS animation（不依赖 GSAP/后端/真实大模型），
render_video.py 通过 document.getAnimations() 冻结时间点逐帧渲染 MP4。
默认总长 48s（≤50s），静态 data-total 与动画时长一致。
"""
import argparse
import html
import json
import pathlib
import themes

E = lambda s: html.escape(str(s))

SLOT = 1100          # 每张卡片占用的滚动槽位高度
CARD_H = 980         # 卡片实际高度
SCROLL_BASE = -60    # 首张卡定位微调
MOVE = 3.0           # 每次滚动耗时（慢速，3秒滑过一卡）


def timeline(cfg):
    """生成 48s 时间轴：封面停留 + 每卡(滚动 2.5s + 停留)。"""
    total = float(cfg.get("total", 48.0))
    n = 1 + len(cfg["clues"]) + 1 + 1      # intro + clues + chain + verdict
    cover_hold = float(cfg.get("cover_hold", 2.5))
    # 剩余停留时间按权重分配
    weights = [1.0] + [1.8] * len(cfg["clues"]) + [1.6, 1.2]
    rest = total - cover_hold - n * MOVE
    if rest < 0:
        raise ValueError("total too short for %d cards" % n)
    wsum = sum(weights[:n])
    holds = [rest * w / wsum for w in weights[:n]]
    cards = []
    t = cover_hold
    for i in range(n):
        arrive = round(t + MOVE, 2)
        hold_end = round(t + MOVE + holds[i], 2)
        cards.append({
            "idx": i, "scroll": round(i * SLOT + SCROLL_BASE, 2),
            "move_start": round(t, 2), "arrive": arrive, "hold_end": hold_end,
        })
        t = hold_end
    return {"total": total, "cover_hold": cover_hold, "cards": cards}


def focus_keyframes(box):
    """当前聚焦卡高亮，其余卡压暗，形成逐条推理的视觉焦点。"""
    total = box["total"]; cards = box["cards"]; out = []
    dim = "opacity:.42;border-color:rgba(var(--gold-rgb),.12);box-shadow:0 10px 30px rgba(0,0,0,.35)"
    bri = "opacity:1;border-color:rgba(var(--gold-rgb),.62);box-shadow:0 18px 60px rgba(0,0,0,.55),0 0 0 3px rgba(var(--gold-rgb),.10)"
    for i, c in enumerate(cards):
        nxt = cards[i + 1]["move_start"] if i + 1 < len(cards) else total
        kf = ["0%%{%s}" % dim]
        if c["move_start"] > 0:
            kf.append("%.3f%%{%s}" % (100 * c["move_start"] / total, dim))
        kf.append("%.3f%%{%s}" % (100 * c["arrive"] / total, bri))
        kf.append("%.3f%%{%s}" % (100 * nxt / total, bri))
        if nxt < total:
            kf.append("%.3f%%{%s}" % (100 * min(nxt + 0.4, total) / total, dim))
        kf.append("100%%{%s}" % (bri if i == len(cards) - 1 else dim))
        out.append("@keyframes fc%d{%s}" % (i, "".join(kf)))
    return "".join(out)


def scroll_keyframes(box):
    """阶梯式平滑滚动：到位后静止，下一段再用 2.5s 慢慢滑到下一张卡。"""
    total = box["total"]
    kf = []
    def add(t, y, ease):
        kf.append("%.3f%%{transform:translate3d(0,%.2fpx,0);animation-timing-function:%s;}" % (
            100.0 * t / total, y, ease))
    EASE = "cubic-bezier(.35,.06,.25,1)"
    add(0.0, 0.0, "linear")
    add(box["cover_hold"], 0.0, EASE)
    for c in box["cards"]:
        add(c["arrive"], -c["scroll"], "linear")
        add(c["hold_end"], -c["scroll"], EASE)
    add(total, -box["cards"][-1]["scroll"], "linear")
    return "@keyframes streamScroll{" + "".join(kf) + "}"


def thought_rows(thoughts, start):
    out = ""
    for i, s in enumerate(thoughts):
        out += ('<div class="th-row" style="--cs:%.2fs;--d:%.2fs"><span class="th-ar">▸</span>%s</div>'
                % (start, 0.25 + i * 0.65, E(s)))
    return out


def card_intro(cfg, box):
    c = box["cards"][0]
    d = cfg["intro"]
    return """
    <div class="slot"><div class="card card-intro" style="--cs:%.2fs">
      <div class="c-hd"><span class="c-ico">✦</span><span class="c-tag">深度推演 · 初始化</span>
        <span class="c-state"><i></i>正在比对</span></div>
      <div class="c-title">%s</div>
      <div class="th-box">%s</div>
      <div class="c-hit"><span class="hit-k">已载入</span><span>%s</span></div>
      <div class="c-link">%s</div>
    </div></div>""" % (
        c["arrive"], E(d["title"]), thought_rows(d["thoughts"], c["arrive"]),
        E(d["hit"]), E(d.get("link", "")))


def card_clue(cfg, box, j, cl):
    c = box["cards"][1 + j]
    return """
    <div class="slot"><div class="card card-clue" style="--cs:%.2fs">
      <div class="c-hd"><span class="c-ico">%s</span><span class="c-tag">%s</span>
        <span class="c-period">%s</span><span class="c-state"><i></i>比对中</span></div>
      <div class="c-title">%s</div>
      <div class="th-box">%s</div>
      <div class="c-hit"><span class="hit-k">命中</span><span>%s</span></div>
      <div class="c-link">↳ %s</div>
    </div></div>""" % (
        c["arrive"], E(cl.get("no", "%02d" % (j + 1))), E(cl["tag"]),
        E(cl.get("period", "")), E(cl["title"]),
        thought_rows(cl["thoughts"], c["arrive"]),
        E(cl["hit"]), E(cl.get("link", "")))


def card_chain(cfg, box):
    c = box["cards"][1 + len(cfg["clues"])]
    d = cfg["chain"]
    nodes = ""
    for i, (yr, txt) in enumerate(d["timeline"]):
        nodes += ('<div class="tl-n" style="--cs:%.2fs;--d:%.2fs"><b>%s</b><span>%s</span></div>'
                  % (c["arrive"], 0.35 + i * 0.30, E(yr), E(txt)))
    return """
    <div class="slot"><div class="card card-chain" style="--cs:%.2fs">
      <div class="c-hd"><span class="c-ico">⌘</span><span class="c-tag">线索串联 · 前后关联</span>
        <span class="c-state"><i></i>已关联</span></div>
      <div class="c-title">%s</div>
      <div class="chain-sub"><span class="chain-subj">%s</span><span>%s</span></div>
      <div class="chain-graph">
        <svg viewBox="0 0 900 260" class="graph-svg">
          <path class="g-line" style="--cs:%.2fs;--d:%.2fs" d="M240 42 C 320 42, 380 130, 480 130"/>
          <path class="g-line" style="--cs:%.2fs;--d:%.2fs" d="M240 100 C 320 100, 390 130, 480 130"/>
          <path class="g-line" style="--cs:%.2fs;--d:%.2fs" d="M240 160 C 320 160, 390 130, 480 130"/>
          <path class="g-line" style="--cs:%.2fs;--d:%.2fs" d="M240 218 C 320 218, 380 130, 480 130"/>
          <circle cx="480" cy="130" r="58" class="g-core"/>
          <text x="480" y="142" text-anchor="middle" class="g-core-t">%s</text>
        </svg>
        <div class="g-labs">%s</div>
      </div>
      <div class="tl-row">%s</div>
      <div class="c-hit"><span class="hit-k">综合研判</span><span>%s</span></div>
    </div></div>""" % (
        c["arrive"], E(d["title"]), E(cfg["subject"]["masked"]), E(cfg["subject"]["role"]),
        c["arrive"], 0.25, c["arrive"], 0.60, c["arrive"], 0.95, c["arrive"], 1.30,
        E(cfg["subject"]["masked"]),
        "".join('<span style="--cs:%.2fs;--d:%.2fs;top:%dpx">%s</span>' % (
            c["arrive"], 0.35 + i * 0.30, 26 + i * 58, E(x)) for i, x in enumerate(d["edges"])),
        nodes, E(d["finding"]))


def card_verdict(cfg, box):
    c = box["cards"][-1]
    d = cfg["verdict"]
    lines = "".join('<div class="vd-l" style="--cs:%.2fs;--d:%.2fs">%s</div>' % (
        c["arrive"], 0.20 + i * 0.35, E(x)) for i, x in enumerate(d["lines"]))
    return """
    <div class="slot"><div class="card card-verdict" style="--cs:%.2fs">
      <div class="c-hd"><span class="c-ico">✓</span><span class="c-tag">%s</span>
        <span class="c-state"><i></i>通报结论</span></div>
      <div class="c-title">%s</div>
      <div class="vd-list">%s</div>
      <div class="vd-cta">%s</div>
    </div></div>""" % (
        c["arrive"], E(d["label"]), E(d["title"]), lines, E(d["cta"]))


CSS = r"""
:root{--red:#a11212;--red-dark:#6d0b0b;--gold:#f0c96a;--gold-2:#e8b84b;--cream:#fff6e6;
--cream-rgb:255,246,230;--gold-rgb:240,201,106;--red-rgb:161,18,18;--sys-red:#9e1414;--sys-rgb:158,20,20;
--hit:#c62828;--hit-rgb:198,40,40;--hit-soft:#fdecec;--hit-soft-2:#fff4f4;--hit-line:#f7d9d9;--hit-ink:#c62828;
--ok:#1f7a4d;--ok-soft:#e7f4ec;--ok-line:#c4d6cb;--ok-ink:#7fa98d;}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:#050c16;
font-family:"Microsoft YaHei","PingFang SC",sans-serif;color:#e9f1fb}
.phone{position:relative;width:1080px;height:1920px;overflow:hidden;
background:radial-gradient(circle at 50% 0%,rgba(var(--red-rgb),.55),transparent 55%),#050c16}
/* 手机状态栏 + 顶栏 */
.statusbar{position:absolute;left:0;top:0;width:1080px;height:64px;z-index:30;
display:flex;align-items:center;justify-content:space-between;padding:0 54px;
font-size:24px;font-weight:700;color:rgba(var(--cream-rgb),.82);background:rgba(4,10,20,.72)}
.sb-r{display:flex;align-items:center;gap:14px}
.sb-sig{letter-spacing:2px;font-size:20px}
.sb-bat{width:46px;height:22px;border:2px solid rgba(var(--cream-rgb),.75);border-radius:5px;padding:3px;position:relative}
.sb-bat:after{content:"";position:absolute;right:-7px;top:5px;width:4px;height:8px;background:rgba(var(--cream-rgb),.75);border-radius:0 2px 2px 0}
.sb-bat i{display:block;width:76%;height:100%;background:var(--gold);border-radius:2px}
.appbar{position:absolute;left:0;top:64px;width:1080px;height:112px;z-index:30;
background:rgba(var(--red-dark),.92);border-bottom:1px solid rgba(var(--gold-rgb),.28);
padding:0 48px;display:flex;align-items:center;gap:18px}
.app-ico{width:56px;height:56px;border-radius:14px;background:rgba(var(--gold-rgb),.16);
border:1.5px solid rgba(var(--gold-rgb),.55);display:flex;align-items:center;justify-content:center;
font-size:30px;color:var(--gold)}
.app-t{display:flex;flex-direction:column;gap:4px}
.app-t b{font-size:30px;color:var(--cream);font-weight:800}
.app-t span{font-size:19px;color:rgba(var(--cream-rgb),.60)}
.app-on{margin-left:auto;display:flex;align-items:center;gap:8px;font-size:18px;color:var(--gold);
background:rgba(var(--gold-rgb),.12);border:1px solid rgba(var(--gold-rgb),.30);padding:7px 14px;border-radius:20px}
.app-on i{width:9px;height:9px;border-radius:50%;background:#4fd1a1}
.prog{position:absolute;left:0;top:176px;width:1080px;height:5px;z-index:31;background:rgba(var(--cream-rgb),.10)}
.prog i{display:block;height:100%;width:100%;transform-origin:0 50%;background:linear-gradient(90deg,var(--gold),var(--hit));
animation:progGrow 48s linear both}
@keyframes progGrow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
/* 滚动视口 */
.win{position:absolute;left:0;top:181px;width:1080px;height:1655px;overflow:hidden;z-index:10}
.stream{position:absolute;left:0;top:0;width:1080px;animation:streamScroll 48s linear both;will-change:transform}
.slot{height:1100px;display:flex;align-items:flex-start;justify-content:center;padding:60px 44px}
/* 卡片 */
.card{width:992px;height:980px;border-radius:30px;padding:44px 46px;display:flex;flex-direction:column;
background:linear-gradient(165deg,rgba(18,34,56,.96),rgba(10,20,36,.96));
border:2px solid rgba(var(--gold-rgb),.22);box-shadow:0 18px 60px rgba(0,0,0,.45);
position:relative;overflow:hidden}
.card:before{content:"";position:absolute;left:0;top:0;width:100%;height:6px;
background:linear-gradient(90deg,var(--gold),var(--hit),transparent)}
.c-hd{display:flex;align-items:center;gap:14px;font-size:22px;color:rgba(var(--cream-rgb),.78)}
.c-ico{font-size:26px;font-weight:900;color:var(--gold);background:rgba(var(--gold-rgb),.14);
border:1px solid rgba(var(--gold-rgb),.42);border-radius:10px;padding:4px 12px}
.c-tag{font-weight:700;letter-spacing:1px}
.c-period{color:var(--gold);font-weight:700}
.c-state{margin-left:auto;display:flex;align-items:center;gap:8px;font-size:19px;color:var(--gold)}
.c-state i{width:10px;height:10px;border-radius:50%;background:var(--gold);animation:blink 1.3s infinite}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}
.c-title{margin-top:34px;font-size:58px;font-weight:900;color:var(--cream);line-height:1.18;letter-spacing:1px}
.th-box{margin-top:36px;padding:28px 30px;border-radius:18px;background:rgba(4,11,22,.72);
border:1px solid rgba(var(--cream-rgb),.12);border-left:5px solid var(--gold);
display:flex;flex-direction:column;gap:22px}
.th-row{font-size:27px;line-height:1.4;color:rgba(var(--cream-rgb),.86);font-weight:600;
animation-name:thIn;animation-duration:.55s;animation-timing-function:ease-out;animation-fill-mode:both;
animation-delay:calc(var(--cs) + var(--d))}
.th-ar{color:var(--gold);margin-right:10px;font-weight:900}
.c-hit{margin-top:auto;display:flex;align-items:center;gap:16px;padding:26px 28px;border-radius:16px;
background:rgba(var(--hit-rgb),.18);border:1.5px solid rgba(var(--hit-rgb),.55);
font-size:29px;font-weight:800;color:var(--cream);line-height:1.35;
animation:hitIn .55s cubic-bezier(.2,.9,.3,1) both;animation-delay:calc(var(--cs) + 1.90s)}
.hit-k{flex:none;font-size:21px;padding:7px 15px;border-radius:8px;background:var(--hit);color:#fff}
.c-link{margin-top:18px;font-size:21px;color:var(--gold);opacity:.9;
animation:thIn .5s both;animation-delay:calc(var(--cs) + 2.35s)}
@keyframes thIn{from{opacity:0;transform:translateY(16px)}to{opacity:1;transform:none}}
@keyframes hitIn{from{opacity:0;transform:scale(.97) translateY(14px)}to{opacity:1;transform:none}}
/* 串联卡 */
.chain-sub{margin-top:22px;display:flex;align-items:center;gap:14px;font-size:22px;color:rgba(var(--cream-rgb),.72)}
.chain-subj{font-size:27px;font-weight:900;color:var(--gold)}
.chain-graph{margin-top:24px;position:relative;width:900px;height:260px}
.graph-svg{width:900px;height:260px}
.g-line{fill:none;stroke:var(--hit);stroke-width:4;stroke-dasharray:420;stroke-dashoffset:420;
animation:drawLine .8s ease-out both;animation-delay:calc(var(--cs) + var(--d))}
@keyframes drawLine{to{stroke-dashoffset:0}}
.g-core{fill:rgba(var(--gold-rgb),.16);stroke:var(--gold);stroke-width:3}
.g-core-t{fill:var(--gold);font-size:34px;font-weight:900}
.g-labs{position:absolute;inset:0;pointer-events:none}
.g-labs span{position:absolute;left:0;width:220px;text-align:right;font-size:21px;color:var(--cream);font-weight:700;animation:thIn .45s both;animation-delay:calc(var(--cs) + var(--d))}
.tl-row{margin-top:50px;display:flex;gap:12px}
.tl-n{flex:1;background:rgba(var(--cream-rgb),.06);border:1px solid rgba(var(--cream-rgb),.14);
border-radius:12px;padding:14px 12px;display:flex;flex-direction:column;gap:6px;
animation:thIn .45s both;animation-delay:calc(var(--cs) + var(--d))}
.tl-n b{font-size:24px;color:var(--gold)}
.tl-n span{font-size:19px;color:rgba(var(--cream-rgb),.78);line-height:1.3}
/* 结论卡 */
.vd-list{margin-top:36px;display:flex;flex-direction:column;gap:20px}
.vd-l{font-size:32px;font-weight:800;color:var(--cream);padding:22px 26px;border-radius:14px;
background:rgba(var(--hit-rgb),.14);border-left:6px solid var(--hit);
animation:hitIn .55s both;animation-delay:calc(var(--cs) + var(--d))}
.vd-cta{margin-top:auto;font-size:26px;color:var(--gold);text-align:center;padding:20px;
border-top:1px solid rgba(var(--gold-rgb),.25)}
/* 封面覆盖层 */
.cover{position:absolute;left:0;top:181px;width:1080px;height:1655px;z-index:25;display:flex;flex-direction:column;
background:linear-gradient(160deg,rgba(var(--red-rgb),.97),rgba(var(--red-rgb),.90));
animation:coverFade 48s linear both;pointer-events:none}
.cv-top{padding:40px 60px 0;display:flex;align-items:center;gap:16px;font-size:22px;color:rgba(var(--cream-rgb),.80)}
.cv-top b{color:var(--gold);border:1.5px solid rgba(var(--gold-rgb),.6);padding:7px 16px;border-radius:8px}
.cv-lines{flex:1;display:flex;flex-direction:column;justify-content:center;padding:0 60px}
.cv-line{font-weight:900;line-height:1.15;white-space:nowrap}
.cv-white{color:var(--cream)}.cv-gold{color:var(--gold)}.cv-dim{color:rgba(var(--cream-rgb),.58);font-weight:700}
.cv-foot{padding:0 60px 130px;font-size:21px;color:rgba(var(--cream-rgb),.66)}
@keyframes coverFade{0%,4.5%{opacity:1}7.5%,100%{opacity:0}}
/* 底栏 + 双标注 */
.bottom{position:absolute;left:0;bottom:0;width:1080px;height:84px;z-index:30;
background:rgba(4,10,20,.90);border-top:1px solid rgba(var(--gold-rgb),.25);
padding:10px 44px;display:flex;flex-direction:column;justify-content:center;gap:4px}
.bt-1{font-size:18px;color:rgba(var(--cream-rgb),.62)}
.bt-2{display:flex;justify-content:space-between;font-size:18px;color:rgba(var(--cream-rgb),.88)}
.bt-2 span:last-child{color:var(--gold)}
.home{position:absolute;left:50%;bottom:6px;width:180px;height:6px;margin-left:-90px;
border-radius:3px;background:rgba(var(--cream-rgb),.45);z-index:31}
"""


def build(cfg):
    box = timeline(cfg)
    cov = cfg["cover"]
    tones = {"white": "cv-white", "gold": "cv-gold", "dim": "cv-dim"}
    cl = "".join(
        '<div class="cv-line %s" style="font-size:%dpx;margin-top:%dpx">%s</div>' % (
            tones.get(l.get("tone", "white"), "cv-white"),
            int(l.get("size", 90)), int(l.get("gap", 0)), E(l["text"]))
        for l in cov["lines"])
    cards = (card_intro(cfg, box)
             + "".join(card_clue(cfg, box, j, c) for j, c in enumerate(cfg["clues"]))
             + card_chain(cfg, box) + card_verdict(cfg, box))
    for i in range(len(box["cards"])):
        cards = cards.replace('<div class="card card-', '<div class="card fc%d card-' % i, 1)
    focus_css = "".join(".fc%d{animation:fc%d %.2fs linear both;}" % (
        i, i, box["total"]) for i in range(len(box["cards"]))) + focus_keyframes(box)
    css = CSS.replace("animation:streamScroll 48s linear both",
                      "animation:streamScroll %.2fs linear both" % box["total"])
    css = css.replace("animation:progGrow 48s linear both",
                      "animation:progGrow %.2fs linear both" % box["total"])
    css = css.replace("@keyframes coverFade{0%,4.5%{opacity:1}7.5%,100%{opacity:0}}",
                      "@keyframes coverFade{0%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}" % (
                          100 * (box["cover_hold"] - 0.2) / box["total"],
                          100 * (box["cover_hold"] + 0.7) / box["total"]))
    doc = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>%s</title><style>%s</style><style>%s</style></head>
<body data-total="%.2f"><div class="phone">
  <div class="statusbar"><span>20:36</span><div class="sb-r"><span class="sb-sig">▂▄▆</span>
    <span>5G</span><span class="sb-bat"><i></i></span></div></div>
  <div class="appbar"><div class="app-ico">✦</div><div class="app-t">
    <b>%s</b><span>%s</span></div><div class="app-on"><i></i>模拟推演中</div></div>
  <div class="prog"><i></i></div>
  <div class="win"><div class="stream">%s</div></div>
  <div class="cover"><div class="cv-top"><b>%s</b><span>%s</span></div>
    <div class="cv-lines">%s</div><div class="cv-foot">%s</div></div>
  <div class="bottom"><div class="bt-1">%s</div>
    <div class="bt-2"><span>%s</span><span>%s</span></div></div>
  <div class="home"></div>
</div></body></html>""" % (
        E(cfg.get("page_title", "AI 深度思考 · 线索比对演示")), css, scroll_keyframes(box) + focus_css,
        box["total"],
        E(cfg.get("app_title", "廉政线索智能比对")),
        E(cfg.get("app_sub", "公开通报数据 · 模拟深度思考")),
        cards,
        E(cov.get("kicker", "模拟推演")), E(cov.get("tag", "公开通报 · 已脱敏")),
        cl, E(cov.get("sub", "")),
        E(cfg.get("case_source", "")),
        E(cfg.get("case_source", "")),
        E(cfg.get("sim_notice", "画面为模拟演示 · 非真实办案画面")))
    return doc, box["total"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--output", required=True)
    themes.add_theme_arg(ap, default="navy")
    a = ap.parse_args()
    cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    doc, total = build(cfg)
    doc = themes.apply_theme(doc, a.theme)
    out = pathlib.Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print("wrote %s (total %.2fs, %d clues, theme %s)" % (
        out, total, len(cfg["clues"]), a.theme))


if __name__ == "__main__":
    main()
