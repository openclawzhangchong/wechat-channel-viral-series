#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板 E · 电脑端后台运镜（Console Camera / 一镜到底巡屏）。

核心：不是一页一页切 PPT，而是把整期内容铺在一张电脑端后台大画布上，
固定客户端外壳（标题栏 / 左侧导航 / 状态栏），主视口用一条 30s CSS
transform 关键帧时间轴连续推拉、横移、聚焦到各个模块，形成"镜头运镜"
的录屏质感。所有动画由 CSS animation 驱动，render_video.py 通过
document.getAnimations() 冻结时间点逐帧截图。
"""
import argparse
import html
import json
import pathlib
import themes

E = lambda s: html.escape(str(s))

# 画布与视口几何（1080x1920 竖屏取景框）
VIEW_W, VIEW_H = 962, 1716          # 主视口：去掉左导航 118 与顶栏 128、底栏 76
VCX, VCY = VIEW_W / 2.0, VIEW_H / 2.0

# 模块默认错落布局：x, y, w, h, kind(wide/left/right)
LAYOUT = [
    (120,   20, 1400, 400, "wide"),   # 01 总览
    (40,   470,  760, 560, "left"),   # 02 白手套
    (840,  470,  760, 560, "right"),  # 03 饭局间接化
    (40,  1080,  760, 560, "left"),   # 04 借贷薪酬
    (840, 1080,  760, 560, "right"),  # 05 交易投资
    (120, 1690, 1400, 500, "wide"),   # 06 现金化
    (120, 2240, 1400, 560, "wide"),   # 07 三看研判
]

# 每种布局的镜头倍率与纵向焦点（wide 全宽展示，narrow 推近并可看到邻块边缘）
SHOT_ZOOM = {"wide": 0.68, "left": 1.16, "right": 1.16}
SHOT_FOCUS_Y = {"wide": 590, "left": VCY, "right": VCY}


def camera_at(zone, x, y, w, h, kind, big=False, focus_y=None):
    """计算让目标模块落在取景框预定位置的 translate/scale。"""
    s = (0.60 if big else SHOT_ZOOM[kind])
    cx, cy = x + w / 2.0, y + h / 2.0
    tx = VCX - cx * s
    ty = (SHOT_FOCUS_Y[kind] if focus_y is None else focus_y) - cy * s
    return "translate3d(%.2fpx,%.2fpx,0) scale(%.4f)" % (tx, ty, s)


def tv(box, idx, d):
    """生成模块局部入场动画的绝对延迟（镜头到位时刻 + 元素相对延迟）。"""
    return "--shot-start:%.2fs;--d:%.2fs;" % (box["arrive"][idx], d)


# ---------- 可视化模块（紧凑后台卡片版） ----------
def viz_grid(p, box, i):
    d = p["data"]
    hot = set(d["hot"])
    cells = "".join(
        '<div class="g-cell %s" style="%s"></div>' % (
            "hot" if k in hot else "", tv(box, i, 0.25 + k * 0.05))
        for k in range(d["cols"] * d["rows"]))
    met = "".join(
        '<div class="g-met" style="%s"><span>%s</span><b class="bad">%s</b></div>' % (
            tv(box, i, 0.40 + k * 0.22), E(a), E(b))
        for k, (a, b) in enumerate(d["metrics"]))
    lg = d["legend"]
    return """
    <div class="viz viz-grid">
      <div class="grid-wrap"><div class="grid-cells">%s</div>
        <div class="grid-legend"><span><i class="sw ok"></i>%s</span><span><i class="sw bad"></i>%s</span></div>
      </div>
      <div class="g-mets">%s</div>
    </div>""" % (cells, E(lg[0]), E(lg[1]), met)


def viz_roster(p, box, i):
    d = p["data"]
    heads = "".join('<th>%s</th>' % E(h) for h in d["headers"])
    rows = ""
    for k, r in enumerate(d["rows"]):
        cls = "hot" if r[4] == "hot" else ""
        rows += ('<tr class="%s" style="%s"><td>%s</td><td>%s</td><td>%s</td>'
                 '<td><span class="tag %s">%s</span></td></tr>'
                 % (cls, tv(box, i, 0.35 + k * 0.28), E(r[0]), E(r[1]), E(r[2]),
                    "bad" if cls else "ok", E(r[3])))
    return """
    <div class="viz viz-roster"><div class="tbl-note">%s</div>
      <table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table></div>""" % (
        E(d["note"]), heads, rows)


def viz_split(p, box, i):
    d = p["data"]
    left = "".join('<li style="%s">%s</li>' % (
        tv(box, i, 0.35 + k * 0.25), E(x)) for k, x in enumerate(d["left"]))
    right = "".join('<li style="%s">%s</li>' % (
        tv(box, i, 0.45 + k * 0.25), E(x)) for k, x in enumerate(d["right"]))
    return """
    <div class="viz viz-split">
      <div class="sp-col sp-left"><div class="sp-h ok">%s</div><ul>%s</ul></div>
      <div class="sp-vs">VS</div>
      <div class="sp-col sp-right"><div class="sp-h bad">%s</div><ul>%s</ul></div>
    </div>""" % (E(d["left_title"]), left, E(d["right_title"]), right)


def viz_contracts(p, box, i):
    d = p["data"]
    cards = ""
    for k, c in enumerate(d["cards"]):
        cards += ('<div class="ct-card" style="%s"><div class="ct-t">%s</div>'
                  '<div class="ct-m">%s</div><div class="ct-f bad">%s</div></div>'
                  % (tv(box, i, 0.35 + k * 0.35), E(c[0]), E(c[1]), E(c[2])))
    return '<div class="viz viz-contracts"><div class="ct-list">%s</div></div>' % cards


def viz_bars(p, box, i):
    """窄模块用横向条形，比竖向柱状更易读。"""
    d = p["data"]
    bars = ""
    for k, b in enumerate(d["bars"]):
        cls = "hot" if b[2] == "hot" else "ok"
        val = int(b[1])
        bars += ('<div class="hb-item" style="%s"><div class="hb-lab">%s</div>'
                 '<div class="hb-track"><div class="hb-fill %s" style="width:%d%%"></div></div>'
                 '<div class="hb-val %s">%s</div></div>'
                 % (tv(box, i, 0.35 + k * 0.25), E(b[0]), cls, val, cls,
                    E(b[3] if len(b) > 3 else val)))
    return '<div class="viz viz-bars"><div class="hb-list">%s</div></div>' % bars


def viz_flow(p, box, i):
    d = p["data"]
    nodes = ""
    for k, n in enumerate(d["nodes"]):
        cls = "hot" if n[2] == "hot" else "ok"
        arrow = ('<div class="fl-arrow" style="%s">›</div>' % (
            tv(box, i, 0.55 + k * 0.32),)) if k < len(d["nodes"]) - 1 else ""
        nodes += ('<div class="fl-node %s" style="%s"><div class="fl-t">%s</div>'
                  '<div class="fl-s">%s</div></div>%s'
                  % (cls, tv(box, i, 0.35 + k * 0.32), E(n[0]), E(n[1]), arrow))
    return '<div class="viz viz-flow"><div class="fl-row">%s</div></div>' % nodes


def viz_recall(p, box, i):
    d = p["data"]
    items = ""
    for k, it in enumerate(d["items"]):
        cls = "hot" if it[2] == "hot" else "ok"
        mark = "↺" if cls == "hot" else "✓"
        items += ('<div class="rc-item %s" style="%s"><span class="rc-mark">%s</span>'
                  '<span class="rc-t">%s</span><span class="rc-s %s">%s</span></div>'
                  % (cls, tv(box, i, 0.30 + k * 0.25), mark, E(it[0]), cls, E(it[1])))
    return '<div class="viz viz-recall"><div class="rc-list">%s</div></div>' % items


VIZ = {"grid": viz_grid, "roster": viz_roster, "split": viz_split,
       "contracts": viz_contracts, "bars": viz_bars, "flow": viz_flow,
       "recall": viz_recall, "timeline": viz_flow}


def timeline(cfg):
    """生成封面 / 各镜头 / 片尾的绝对时间轴（总长 30s）。"""
    cover = float(cfg.get("cover_dur", 2.5))
    final = float(cfg.get("final_dur", 3.0))
    total = 30.0
    pages = cfg["pages"]
    n = len(pages)
    move = 0.70
    usable = total - cover - final
    shot = usable / n
    arrive = []; holds = []
    for i in range(n):
        s = cover + i * shot
        arrives = s + move
        arrive.append(round(arrives, 2))
        holds.append(round(s + shot, 2))
    return {
        "total": total, "cover": cover, "final": final,
        "shot": shot, "arrive": arrive, "holds": holds,
        "final_start": round(total - final, 2),
        "final_arrive": round(total - final + 0.8, 2),
    }


def cam_keyframes(cfg, box):
    """构造一条 30s 连续相机关键帧（含缓动运镜与停留）。"""
    total = box["total"]
    geom = []
    # 封面机位：画布顶部全景稍偏下
    x, y, w, h, kind = LAYOUT[0]
    geom.append(camera_at("cover", x, y, w, h, "wide", big=False, focus_y=150))
    for i, (x, y, w, h, kind) in enumerate(LAYOUT[:len(cfg["pages"])]):
        fy = 150 if i == 0 else (1500 if (i == len(cfg["pages"]) - 1 and kind == "wide") else None)
        geom.append(camera_at(kind, x, y, w, h, kind, focus_y=fy))
    x, y, w, h, kind = LAYOUT[-1]
    geom.append(camera_at("final", x, y, w, h, "wide", big=True, focus_y=1500))
    # 0=封面机位, 1..n=各模块机位, n+1=片尾机位
    kf = []
    def add(t, val, ease):
        kf.append("%.3f%%{transform:%s;animation-timing-function:%s;}" % (
            100.0 * t / total, val, ease))
    EASE = "cubic-bezier(.22,.82,.24,1)"
    add(0.0, geom[0], "linear")
    add(box["cover"], geom[0], EASE)
    for i in range(len(cfg["pages"])):
        add(box["arrive"][i], geom[i + 1], "linear")
        add(box["holds"][i], geom[i + 1], EASE)
    add(box["final_start"], geom[-2], EASE)
    add(box["final_arrive"], geom[-1], "linear")
    add(total, geom[-1], "linear")
    return "@keyframes cameraMove{" + "".join(kf) + "}"


def nav_keyframes(box, nav_items):
    """左侧导航高亮随镜头切换。"""
    n = len(box["arrive"])
    kfs = []
    total = box["total"]
    for idx in range(len(nav_items)):
        frames = ["0%{background:rgba(var(--cream-rgb),.06);color:var(--cream);border-color:transparent;}"]
        start = 0.0 if idx == 0 else (box["holds"][idx - 1] if idx - 1 < n else box["final_start"])
        end = box["holds"][idx] if idx < n else box["final_start"]
        if start > 0:
            frames.append("%.3f%%{background:rgba(var(--cream-rgb),.06);color:var(--cream);border-color:transparent;}" % (100 * start / total))
        frames.append("%.3f%%{background:rgba(var(--gold-rgb),.18);color:var(--gold);border-color:var(--gold);}" % (100 * (start + 0.12) / total))
        frames.append("%.3f%%{background:rgba(var(--gold-rgb),.18);color:var(--gold);border-color:var(--gold);}" % (100 * end / total))
        if end < total:
            frames.append("%.3f%%{background:rgba(var(--cream-rgb),.06);color:var(--cream);border-color:transparent;}" % (100 * min(end + 0.25, total) / total))
        frames.append("100%{background:rgba(var(--cream-rgb),.06);color:var(--cream);border-color:transparent;}")
        kfs.append("@keyframes nav%d{%s}" % (idx, "".join(frames)))
    return "".join(kfs)


def cover_html(cfg, box):
    lines = cfg.get("cover_lines") or []
    tones = {"white": "cv-white", "gold": "cv-gold", "dim": "cv-dim"}
    rows = "".join(
        '<div class="cv-line %s" style="font-size:%dpx;margin-top:%dpx">%s</div>' % (
            tones.get(l.get("tone", "white"), "cv-white"),
            int(l.get("size", 90)), int(l.get("gap", 0)), E(l["text"]))
        for l in lines)
    return """
    <div class="cover">
      <div class="cv-top"><span class="cv-badge">廉政风险智能研判平台</span><span>实时巡屏 · 手法识别</span></div>
      <div class="cv-lines">%s</div>
      <div class="cv-foot">%s</div>
    </div>""" % (rows, E(cfg.get("note", ["", ""])[0]))


def module_html(p, i, box):
    x, y, w, h, kind = LAYOUT[i]
    viz = VIZ[p["viz"]](p, box, i)
    lit = "@keyframes lit%d{0%%,100%%{box-shadow:0 8px 26px rgba(12,24,40,.10);border-color:rgba(var(--red-rgb),.14);}" \
          "12%%,85%%{box-shadow:0 10px 44px rgba(var(--hit-rgb),.30);border-color:var(--hit);}}" % i
    return """
    <style>%s</style>
    <div class="mod mod-%s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx;--shot-start:%.2fs;animation:lit%d %.2fs linear %.2fs both;">
      <div class="mod-hd">
        <div class="mod-no">%s</div>
        <div class="mod-hd-t"><b>%s</b><span>%s</span></div>
        <div class="mod-live"><i></i>已命中</div>
      </div>
      <div class="mod-bd">%s</div>
      <div class="mod-ft"><span class="ft-key">研判命中</span><span>%s</span></div>
    </div>""" % (lit, kind, x, y, w, h, box["arrive"][i], i,
                 box["shot"] + 0.30, box["arrive"][i], E(p.get("no", "%02d" % (i + 1))),
                 E(p.get("title", "")), E(p.get("sys_sub", "")),
                 viz, E(p.get("finding", "")))


CSS = r"""
:root{--red:#a11212;--red-dark:#6d0b0b;--gold:#f0c96a;--gold-2:#e8b84b;--cream:#fff6e6;
--cream-rgb:255,246,230;--gold-rgb:240,201,106;--red-rgb:161,18,18;--sys-red:#9e1414;--sys-rgb:158,20,20;
--hit:#c62828;--hit-rgb:198,40,40;--hit-soft:#fdecec;--hit-soft-2:#fff4f4;--hit-line:#f7d9d9;--hit-ink:#c62828;
--ok:#1f7a4d;--ok-soft:#e7f4ec;--ok-line:#c4d6cb;--ok-ink:#7fa98d;}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--red-dark);
font-family:"Microsoft YaHei","PingFang SC",sans-serif;color:#182436}
.app{position:relative;width:1080px;height:1920px;overflow:hidden}
/* ---------- 固定客户端外壳 ---------- */
.chrome-top{position:absolute;left:0;top:0;width:1080px;height:76px;background:var(--red-dark);
display:flex;align-items:center;padding:0 26px;gap:18px;z-index:20;
border-bottom:1px solid rgba(var(--gold-rgb),.35)}
.dots{display:flex;gap:9px}.dots i{width:13px;height:13px;border-radius:50%;background:rgba(var(--cream-rgb),.30)}
.dots i:nth-child(1){background:#ff6b6b}.dots i:nth-child(2){background:#ffc861}.dots i:nth-child(3){background:#4fd1a1}
.sys-name{font-size:27px;font-weight:800;color:var(--cream);letter-spacing:1px}
.sys-name em{font-style:normal;color:var(--gold);font-size:20px;margin-left:12px;font-weight:600}
.sys-clock{margin-left:auto;font-size:20px;color:rgba(var(--cream-rgb),.72)}
.sys-online{display:flex;align-items:center;gap:8px;font-size:19px;color:var(--gold);
background:rgba(var(--gold-rgb),.14);border:1px solid rgba(var(--gold-rgb),.35);
padding:7px 14px;border-radius:20px}
.sys-online i{width:9px;height:9px;border-radius:50%;background:#4fd1a1}
.chrome-sub{position:absolute;left:0;top:76px;width:1080px;height:52px;background:var(--red);
display:flex;align-items:center;padding:0 26px 0 140px;gap:14px;z-index:20;
border-bottom:1px solid rgba(var(--gold-rgb),.22)}
.crumb{font-size:20px;color:rgba(var(--cream-rgb),.92);font-weight:600}
.crumb span{opacity:.55;margin:0 8px}
.sub-tag{margin-left:auto;font-size:17px;padding:5px 13px;border-radius:6px;
color:var(--cream);border:1px solid rgba(var(--cream-rgb),.32);background:rgba(var(--cream-rgb),.08)}
.nav{position:absolute;left:0;top:128px;width:118px;height:1716px;background:var(--red-dark);
z-index:19;padding:20px 10px;display:flex;flex-direction:column;gap:10px}
.nav-cap{font-size:15px;color:rgba(var(--cream-rgb),.45);letter-spacing:2px;padding:0 8px 8px}
.nav-item{height:66px;border-radius:9px;border-left:4px solid transparent;
display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;
font-size:17px;font-weight:600;color:var(--cream);background:rgba(var(--cream-rgb),.06)}
.nav-item b{font-size:19px;line-height:1}
.status{position:absolute;left:0;bottom:0;width:1080px;height:76px;background:var(--red-dark);
z-index:20;padding:9px 24px;display:flex;flex-direction:column;justify-content:center;gap:4px;
border-top:1px solid rgba(var(--gold-rgb),.30)}
.st-line1{display:flex;align-items:center;gap:16px;font-size:17px;color:rgba(var(--cream-rgb),.62)}
.st-line1 em{font-style:normal;color:var(--gold)}
.st-line2{display:flex;align-items:center;justify-content:space-between;font-size:18px;color:rgba(var(--cream-rgb),.92)}
.st-line2 span:last-child{color:var(--gold)}
/* ---------- 取景框与运镜画布 ---------- */
.viewport{position:absolute;left:118px;top:128px;width:962px;height:1716px;overflow:hidden;
background:var(--hit-soft-2);z-index:5}
.camera{position:absolute;left:0;top:0;width:1640px;height:3200px;transform-origin:0 0;
animation:cameraMove 30s linear both;will-change:transform}
.desk-bg{position:absolute;inset:0;background:
 radial-gradient(circle at 20% 12%,rgba(var(--red-rgb),.06),transparent 45%),
 repeating-linear-gradient(0deg,rgba(var(--red-rgb),.025) 0 1px,transparent 1px 56px),
 repeating-linear-gradient(90deg,rgba(var(--red-rgb),.025) 0 1px,transparent 1px 56px),
 var(--hit-soft-2)}
.desk-watermark{position:absolute;left:120px;top:3140px;font-size:24px;color:rgba(var(--red-rgb),.18);letter-spacing:4px}
/* ---------- 后台模块卡片 ---------- */
.mod{position:absolute;background:#ffffff;border:2px solid rgba(var(--red-rgb),.14);
border-radius:16px;overflow:hidden;box-shadow:0 8px 26px rgba(12,24,40,.10);
display:flex;flex-direction:column}
.mod-hd{height:64px;flex:none;display:flex;align-items:center;gap:16px;padding:0 22px;
background:linear-gradient(90deg,rgba(var(--red-rgb),.08),rgba(var(--cream-rgb),.65));
border-bottom:1px solid rgba(var(--red-rgb),.12)}
.mod-no{font-size:24px;font-weight:900;color:var(--red);font-variant-numeric:tabular-nums}
.mod-hd-t{display:flex;flex-direction:column;gap:2px;min-width:0}
.mod-hd-t b{font-size:25px;color:#142238;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mod-hd-t span{font-size:17px;color:#6b7d94}
.mod-live{margin-left:auto;display:flex;align-items:center;gap:7px;font-size:17px;font-weight:700;
color:var(--hit-ink);background:var(--hit-soft);padding:6px 12px;border-radius:14px;white-space:nowrap}
.mod-live i{width:8px;height:8px;border-radius:50%;background:var(--hit);animation:pulse 1.4s infinite}
@keyframes pulse{0%,100%{opacity:1;transform:scale(1)}50%{opacity:.35;transform:scale(1.35)}}
.mod-bd{flex:1;min-height:0;padding:18px 22px;display:flex;flex-direction:column;justify-content:center}
.mod-ft{height:52px;flex:none;display:flex;align-items:center;gap:12px;padding:0 22px;
background:var(--hit-soft-2);border-top:1px solid var(--hit-line);
font-size:18px;font-weight:700;color:var(--hit-ink)}
.ft-key{font-size:15px;padding:4px 10px;border-radius:5px;background:var(--hit);color:#fff;white-space:nowrap}
/* ---------- 模块内可视化 ---------- */
.viz{width:100%;height:100%;display:flex;flex-direction:column;justify-content:center}
.viz [style*="--d"]{animation-duration:.62s;animation-timing-function:cubic-bezier(.2,.85,.3,1);animation-fill-mode:both;
animation-name:popIn;animation-delay:calc(var(--shot-start,0s) + var(--d,0s));opacity:0}
.g-cell,.bar-fill,.hb-fill,.fl-arrow,.tl-line{opacity:1}
/* grid */
.viz-grid{flex-direction:row;gap:34px;align-items:center}
.grid-wrap{flex:1;display:flex;flex-direction:column;gap:14px}
.grid-cells{display:grid;grid-template-columns:repeat(6,1fr);grid-template-rows:repeat(3,44px);gap:10px}
.g-cell{border-radius:9px;background:var(--ok-soft);border:1.5px solid var(--ok-line);animation:popIn .5s both}
.g-cell.hot{background:var(--hit-soft);border-color:var(--hit);box-shadow:0 0 0 3px rgba(var(--hit-rgb),.12) inset}
.grid-legend{display:flex;gap:26px;font-size:19px;color:#64758a}
.sw{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:7px;vertical-align:-1px}
.sw.ok{background:var(--ok)}.sw.bad{background:var(--hit)}
.g-mets{width:390px;display:flex;flex-direction:column;gap:14px}
.g-met{display:flex;align-items:center;justify-content:space-between;background:#f6f8fb;
border:1px solid #e3eaf2;border-radius:10px;padding:14px 20px;font-size:25px;font-weight:700}
.g-met b.bad{color:var(--hit-ink);font-size:23px}
/* roster */
.tbl-note{font-size:17px;color:#6b7d94;margin-bottom:12px}
.tbl{width:100%;border-collapse:collapse;font-size:20px}
.tbl th{background:#eef2f7;color:#4b5d73;font-weight:700;text-align:left;padding:12px 12px;font-size:18px}
.tbl td{padding:13px 12px;border-bottom:1px solid #edf1f6;color:#26354a;font-weight:600}
.tbl tr.hot td{background:var(--hit-soft-2);color:var(--hit-ink)}
.tag{display:inline-block;padding:4px 11px;border-radius:5px;font-size:17px;font-weight:700}
.tag.bad{background:var(--hit);color:#fff}.tag.ok{background:var(--ok-soft);color:var(--ok-ink)}
/* split */
.viz-split{flex-direction:row;gap:12px;align-items:stretch}
.sp-col{flex:1;background:#f7f9fc;border:1.5px solid #e4ebf3;border-radius:12px;padding:16px 16px}
.sp-col.sp-right{background:var(--hit-soft-2);border-color:var(--hit-line)}
.sp-h{font-size:23px;font-weight:800;padding-bottom:10px;margin-bottom:10px;border-bottom:1.5px solid #e0e8f1}
.sp-h.ok{color:var(--ok-ink)}.sp-h.bad{color:var(--hit-ink)}
.sp-col ul{list-style:none;display:flex;flex-direction:column;gap:12px}
.sp-col li{font-size:20px;font-weight:600;color:#304159;line-height:1.35;padding-left:20px;position:relative}
.sp-col li:before{content:"";position:absolute;left:0;top:10px;width:9px;height:9px;border-radius:50%;background:var(--ok)}
.sp-right li:before{background:var(--hit)}
.sp-vs{align-self:center;font-size:20px;font-weight:900;color:#9aa9bc}
/* contracts */
.ct-list{display:flex;flex-direction:column;gap:14px}
.ct-card{background:#f7f9fc;border:1.5px solid #e2eaf3;border-left:6px solid var(--hit);
border-radius:10px;padding:14px 18px;display:flex;flex-direction:column;gap:6px}
.ct-t{font-size:24px;font-weight:800;color:#1a2a40}
.ct-m{font-size:19px;color:#54667d}
.ct-f{font-size:17px;font-weight:700;color:var(--hit-ink)}
/* bars (横向) */
.hb-list{display:flex;flex-direction:column;gap:20px}
.hb-item{display:flex;align-items:center;gap:14px}
.hb-lab{width:210px;flex:none;font-size:20px;font-weight:700;color:#26354a}
.hb-track{flex:1;height:24px;background:#eef2f7;border-radius:12px;overflow:hidden}
.hb-fill{height:100%;border-radius:12px;background:var(--ok)}
.hb-fill.hot{background:linear-gradient(90deg,var(--hit),var(--gold-2))}
.hb-val{width:100px;flex:none;text-align:right;font-size:20px;font-weight:800;color:var(--ok-ink)}
.hb-val.hot{color:var(--hit-ink)}
/* flow */
.fl-row{display:flex;align-items:stretch;gap:8px}
.fl-node{flex:1;background:var(--hit-soft-2);border:2px solid var(--hit-line);border-radius:12px;
padding:20px 16px;display:flex;flex-direction:column;gap:10px}
.fl-t{font-size:29px;font-weight:900;color:var(--hit-ink)}
.fl-s{font-size:20px;color:#5b6c82;line-height:1.35}
.fl-arrow{align-self:center;font-size:44px;font-weight:900;color:var(--hit)}
/* recall */
.rc-list{display:grid;grid-template-columns:1fr 1fr;gap:14px 22px}
.rc-item{display:flex;align-items:center;gap:12px;background:#f7f9fc;
border:1.5px solid #e3ebf3;border-radius:10px;padding:13px 16px}
.rc-item:last-child{grid-column:1 / -1}
.rc-mark{font-size:22px;font-weight:900;color:var(--hit)}
.rc-t{font-size:22px;font-weight:800;color:#1d2d44}
.rc-s{margin-left:auto;font-size:18px;color:var(--hit-ink);font-weight:700}
/* ---------- 封面 / 片尾浮层 ---------- */
.cover{position:absolute;inset:0;z-index:30;display:flex;flex-direction:column;
background:linear-gradient(158deg,rgba(var(--red-rgb),.97),rgba(var(--red-rgb),.90));
animation:coverFade 30s linear both;pointer-events:none}
.cv-top{display:flex;align-items:center;justify-content:space-between;padding:70px 60px 0;
font-size:22px;color:rgba(var(--cream-rgb),.80)}
.cv-badge{border:1.5px solid rgba(var(--gold-rgb),.65);color:var(--gold);
padding:8px 18px;border-radius:8px;font-weight:700}
.cv-lines{flex:1;display:flex;flex-direction:column;justify-content:center;padding:0 60px}
.cv-line{font-weight:900;line-height:1.12;letter-spacing:1px;white-space:nowrap}
.cv-white{color:var(--cream);text-shadow:0 6px 24px rgba(0,0,0,.22)}
.cv-gold{color:var(--gold);text-shadow:0 6px 26px rgba(0,0,0,.28)}
.cv-dim{color:rgba(var(--cream-rgb),.58);font-weight:700}
.cv-foot{padding:0 60px 110px;font-size:21px;color:rgba(var(--cream-rgb),.62)}
.final{position:absolute;inset:0;z-index:28;display:flex;flex-direction:column;
align-items:center;justify-content:flex-end;padding:0 70px 160px;
background:linear-gradient(0deg,rgba(var(--red-rgb),.94) 0%,rgba(var(--red-rgb),.72) 42%,transparent 82%);
animation:finalFade 30s linear both;pointer-events:none}
.final-tag{font-size:23px;color:var(--gold);letter-spacing:5px;margin-bottom:20px}
.final-title{font-size:46px;font-weight:900;color:var(--cream);text-align:center;line-height:1.25}
.final-line{width:140px;height:5px;background:var(--gold);border-radius:3px;margin:26px 0}
.final-sub{font-size:25px;color:rgba(var(--cream-rgb),.82);text-align:center}
@keyframes popIn{from{opacity:0;transform:translateY(18px) scale(.96)}to{opacity:1;transform:none}}
@keyframes slideL{from{opacity:0;transform:translateX(22px)}to{opacity:1;transform:none}}
@keyframes growW{from{opacity:.2;width:0}to{opacity:1}}
"""

def build(cfg):
    box = timeline(cfg)
    nav = (cfg.get("console") or {}).get("nav") or [
        "总览", "关系图谱", "请托比对", "借贷薪酬", "交易投资", "现金追踪", "研判结论"]
    mods = "".join(module_html(p, i, box) for i, p in enumerate(cfg["pages"]))
    cover = cover_html(cfg, box)
    nav_items = "".join(
        '<div class="nav-item" style="animation:nav%d %.2fs linear both"><b>%s</b><span>%s</span></div>' % (
            i, box["total"], ["◈", "◉", "⇄", "▤", "⌁", "✓"][i % 6], E(t))
        for i, t in enumerate(nav))
    crumb = (cfg.get("console") or {}).get("crumb") or "研判工作台 <span>/</span> 行受贿手法识别 <span>/</span> 三类伪装穿透"
    notes = cfg.get("note") or ["手法解读 · 据公开纪法文章", "画面为模拟演示 · 非真实办案画面"]
    final_fade = (
        "@keyframes coverFade{0%%,%.3f%%{opacity:1}%.3f%%,100%%{opacity:0}}" % (
            100 * (box["cover"] - 0.1) / box["total"],
            100 * (box["cover"] + 0.45) / box["total"]))
    final_in = (
        "@keyframes finalFade{0%%,%.3f%%{opacity:0}%.3f%%,100%%{opacity:1}}" % (
            100 * (box["final_start"] + 0.15) / box["total"],
            100 * (box["final_arrive"]) / box["total"]))
    doc = """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>%s</title><style>%s</style>
<style>%s%s%s</style></head>
<body data-total="%.2f"><div class="app">
  <div class="chrome-top">
    <div class="dots"><i></i><i></i><i></i></div>
    <div class="sys-name">%s<em>%s</em></div>
    <div class="sys-clock">2026-12-23 15:30</div>
    <div class="sys-online"><i></i>在线研判</div>
  </div>
  <div class="chrome-sub"><div class="crumb">%s</div><div class="sub-tag">穿透模式 · 已启用</div></div>
  <div class="nav"><div class="nav-cap">功能菜单</div>%s</div>
  <div class="viewport"><div class="camera">
    <div class="desk-bg"></div>
    %s
    <div class="desk-watermark">廉政风险智能研判平台 · 模拟演示界面</div>
  </div></div>
  <div class="final">
    <div class="final-tag">三看穿透伪装</div>
    <div class="final-title">%s</div>
    <div class="final-line"></div>
    <div class="final-sub">%s</div>
  </div>
  %s
  <div class="status">
    <div class="st-line1"><span>数据源：<em>%s</em></span><span>模型版本 V3.2</span><span>状态：研判完成</span></div>
    <div class="st-line2"><span>%s</span><span>%s</span></div>
  </div>
</div></body></html>""" % (
        E(cfg.get("page_title", "廉政预警 · 后台巡屏")), CSS,
        cam_keyframes(cfg, box), nav_keyframes(box, nav), final_fade + final_in,
        box["total"],
        E((cfg.get("console") or {}).get("title", "廉政风险智能研判平台")),
        E((cfg.get("console") or {}).get("subtitle", "V3.2 · 后台巡屏")),
        crumb, nav_items, mods,
        E(cfg.get("cta", "看关系、看对价、看风险，伪装挡不住核查")),
        E(" · ".join(str(x) for x in (cfg.get("console") or {}).get("tags", ["间接化", "民事化", "现金化"]))),
        cover, E(cfg.get("source_short", "公开纪法文章")), E(notes[0]), E(notes[-1]))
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
    print("wrote %s (total %.2fs, %d modules, theme %s)" % (out, total, len(cfg["pages"]), a.theme))


if __name__ == "__main__":
    main()
