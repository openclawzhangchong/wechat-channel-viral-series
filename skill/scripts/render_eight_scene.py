#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全新 8 页竖屏模板（Template C · 巡察八处）。
红底 + 后台截图质感保留；其余 DOM / 可视化 / 入场动画全部新写，与模板 A/B 不同。
每页一种后台可视化 + 一种入场动画，全部 CSS animation 驱动（渲染器靠冻结 CSS 动画逐帧截图）。
"""
import argparse, json, html, pathlib
import themes

E = lambda s: html.escape(str(s))


def esc_rows(rows):
    return [[E(c) for c in r] for r in rows]


# ---------- 8 种可视化，每种一套独立 HTML + 动画 ----------
def viz_grid(p):
    d = p["data"]; cols = d["cols"]; hot = set(d["hot"])
    cells = "".join(
        '<div class="g-cell %s" style="--d:%.2fs"></div>' % (
            "hot" if i in hot else "", 0.6 + i * 0.09)
        for i in range(cols * d["rows"]))
    met = "".join(
        '<div class="g-met"><span>%s</span><b class="%s">%s</b></div>' % (
            E(k), "bad" if "未" in v or "处" in v else "", E(v))
        for k, v in d["metrics"])
    lg = d["legend"]
    return """
    <div class="viz viz-grid">
      <div class="grid-wrap"><div class="grid-cells">%s</div>
        <div class="grid-legend"><span><i class="sw ok"></i>%s</span><span><i class="sw bad"></i>%s</span></div>
      </div>
      <div class="g-mets">%s</div>
    </div>""" % (cells, E(lg[0]), E(lg[1]), met)


def viz_roster(p):
    d = p["data"]
    heads = "".join('<th>%s</th>' % E(h) for h in d["headers"])
    rows = ""
    for i, r in enumerate(esc_rows(d["rows"])):
        cls = "hot" if r[4] == "hot" else ""
        rows += ('<tr class="%s" style="--d:%.2fs"><td>%s</td><td>%s</td><td>%s</td><td><span class="tag %s">%s</span></td></tr>'
                 % (cls, 0.7 + i * 0.45, r[0], r[1], r[2], "bad" if cls else "ok", r[3]))
    return """
    <div class="viz viz-roster">
      <div class="tbl-note">%s</div>
      <table class="tbl"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>
    </div>""" % (E(d["note"]), heads, rows)


def viz_contracts(p):
    d = p["data"]
    cards = ""
    for i, c in enumerate(d["cards"]):
        cards += ('<div class="ct-card" style="--d:%.2fs"><div class="ct-t">%s</div>'
                  '<div class="ct-m">%s</div><div class="ct-f bad">%s</div></div>'
                  % (0.6 + i * 0.7, E(c[0]), E(c[1]), E(c[2])))
    return '<div class="viz viz-contracts"><div class="ct-list">%s</div></div>' % cards


def viz_timeline(p):
    d = p["data"]
    nodes = ""
    for i, n in enumerate(d["nodes"]):
        cls = "hot" if n[2] == "hot" else "ok"
        nodes += ('<div class="tl-node %s" style="--d:%.2fs"><div class="tl-dot"></div>'
                  '<div class="tl-t">%s</div><div class="tl-s %s">%s</div></div>'
                  % (cls, 0.5 + i * 0.8, E(n[0]), cls, E(n[1])))
    return '<div class="viz viz-timeline"><div class="tl-line"></div><div class="tl-nodes">%s</div></div>' % nodes


def viz_split(p):
    d = p["data"]
    left = "".join('<li style="--d:%.2fs">%s</li>' % (0.7 + i * 0.35, E(x)) for i, x in enumerate(d["left"]))
    right = "".join('<li style="--d:%.2fs">%s</li>' % (0.9 + i * 0.35, E(x)) for i, x in enumerate(d["right"]))
    return """
    <div class="viz viz-split">
      <div class="sp-col sp-left"><div class="sp-h ok">%s</div><ul>%s</ul></div>
      <div class="sp-vs">VS</div>
      <div class="sp-col sp-right"><div class="sp-h bad">%s</div><ul>%s</ul></div>
    </div>""" % (E(d["left_title"]), left, E(d["right_title"]), right)


def viz_flow(p):
    d = p["data"]
    nodes = ""
    for i, n in enumerate(d["nodes"]):
        cls = "hot" if n[2] == "hot" else "ok"
        arrow = '<div class="fl-arrow" style="--d:%.2fs"></div>' % (1.0 + i * 0.9) if i < len(d["nodes"]) - 1 else ""
        nodes += ('<div class="fl-node %s" style="--d:%.2fs"><div class="fl-t">%s</div><div class="fl-s">%s</div></div>%s'
                  % (cls, 0.5 + i * 0.9, E(n[0]), E(n[1]), arrow))
    return '<div class="viz viz-flow"><div class="fl-row">%s</div></div>' % nodes


def viz_bars(p):
    d = p["data"]
    bars = ""
    for i, b in enumerate(d["bars"]):
        cls = "hot" if b[2] == "hot" else "ok"
        h = int(b[1] * 3.4)
        bars += ('<div class="bar-item"><div class="bar-val %s">%s</div>'
                 '<div class="bar-track"><div class="bar-fill %s" style="height:%dpx;--d:%.2fs"></div></div>'
                 '<div class="bar-lab">%s</div></div>'
                 % (cls, E(b[3] if len(b) > 3 else b[1]), cls, h, 0.6 + i * 0.35, E(b[0])))
    return '<div class="viz viz-bars"><div class="bar-items">%s</div></div>' % bars


def viz_recall(p):
    d = p["data"]
    items = ""
    for i, it in enumerate(d["items"]):
        cls = "hot" if it[2] == "hot" else "ok"
        mark = "↺" if cls == "hot" else "✓"
        items += ('<div class="rc-item %s" style="--d:%.2fs"><span class="rc-mark">%s</span>'
                  '<span class="rc-t">%s</span><span class="rc-s %s">%s</span></div>'
                  % (cls, 0.5 + i * 0.5, mark, E(it[0]), cls, E(it[1])))
    return '<div class="viz viz-recall"><div class="rc-list">%s</div></div>' % items


VIZ = {"grid": viz_grid, "roster": viz_roster, "contracts": viz_contracts,
       "timeline": viz_timeline, "split": viz_split, "flow": viz_flow,
       "bars": viz_bars, "recall": viz_recall}


def scene(p, delay, dur, total_pages):
    viz = VIZ[p["viz"]](p)
    return """
  <div class="frame scene" style="--delay:%ss;--dur:%ss">
    <div class="scene-in">
      <div class="s-head">
        <div class="s-sys">%s</div>
        <div class="s-no">%s<span>/%02d</span></div>
      </div>
      <div class="s-sub">%s</div>
      <div class="s-title">%s</div>
      <div class="dash">
        <div class="d-bar"><span class="d-live"><i></i>实时核验</span><span>%s</span></div>
        <div class="d-body">%s</div>
        <div class="d-finding"><span class="f-flag">命中</span>%s</div>
      </div>
    </div>
  </div>""" % (delay, dur, E(p["sys_sub"]), E(p["no"]), total_pages, E(p["eyebrow"]),
              E(p["title"]), E("自动留痕 · 不可删除"), viz, E(p["finding"]))


CSS = r"""
:root{
  --red:#a11212;--red-dark:#6d0b0b;--gold:#f0c96a;--cream:#fff6e6;
  --paper:#ffffff;--paper-2:#f3f5f8;--line:#d8dee8;--ink:#1a2230;--ink-2:#5a6472;
  --sys-red:#9e1414;--hit:#c62828;--ok:#1f7a4d;--gold-2:#e8b84b;
}
*{box-sizing:border-box}
html,body{margin:0;height:100%;background:#000;overflow:hidden}
body{font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;color:var(--cream)}
.stage{position:absolute;top:50%;left:50%;width:min(100vw,calc(100vh*9/16));height:min(100vh,calc(100vw*16/9));
  transform:translate(-50%,-50%);background:var(--red);overflow:hidden}
.red-field{position:absolute;inset:0;background:linear-gradient(180deg,var(--red) 0%,var(--red-dark) 100%)}
.grid{position:absolute;inset:0;background-image:linear-gradient(rgba(255,255,255,.035) 1px,transparent 1px),
  linear-gradient(90deg,rgba(255,255,255,.035) 1px,transparent 1px);background-size:54px 54px}
.rule-t,.rule-b{position:absolute;left:0;right:0;height:6px;background:var(--gold);z-index:9}
.rule-t{top:0}.rule-b{bottom:0}
.frame{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;padding:4% 5%;
  opacity:0;z-index:3;animation:frameIO var(--dur) linear var(--delay) both}
@keyframes frameIO{0%{opacity:0;transform:scale(1.02)}4%{opacity:1;transform:scale(1)}94%{opacity:1;transform:scale(1)}100%{opacity:0;transform:scale(.99)}}
body.paused *{animation-play-state:paused!important}

/* 封面 */
.brand{position:absolute;top:40px;left:0;right:0;text-align:center;font-size:30px;letter-spacing:8px;color:var(--gold);z-index:4;
  animation:covHold var(--cov-dur) linear 0s both}
.brand::before{content:"★";display:block;font-size:24px;margin-bottom:8px}
@keyframes covHold{0%{opacity:1}92%{opacity:1}100%{opacity:0}}
.cover{animation:covHold var(--cov-dur) linear 0s both}
.eye{font-size:26px;letter-spacing:5px;color:var(--gold);margin-bottom:20px}
.c-row{display:flex;align-items:stretch}
.c-bar{width:10px;background:var(--gold);margin-right:24px;flex:none}
.t-main{font-size:112px;line-height:1.08;font-weight:900;letter-spacing:2px;white-space:nowrap}
.t-hl{font-size:118px;line-height:1.06;font-weight:900;color:var(--gold);margin-top:12px;white-space:nowrap}
.t-sub{font-size:84px;line-height:1.1;font-weight:900;margin-top:10px;white-space:nowrap}
.t-sub u{text-decoration-thickness:9px;text-underline-offset:12px;text-decoration-color:var(--gold)}
.lead{margin-top:30px;font-size:28px;color:rgba(var(--cream-rgb),.85);letter-spacing:3px;white-space:nowrap}
/* 五行层级封面（cover_lines） */
.eye.five{margin-bottom:26px}
.cl{font-weight:900;line-height:1.08;white-space:nowrap;letter-spacing:2px}
.cl.gold{color:var(--gold)}.cl.white{color:var(--cream)}
.cl.dim{color:rgba(var(--cream-rgb),.78);font-weight:600;letter-spacing:4px}
.cl.u u{text-decoration-thickness:8px;text-underline-offset:12px;text-decoration-color:var(--gold)}
.cl.mixed{display:flex;align-items:baseline;gap:18px}
.cp{font-weight:900;line-height:1.08;white-space:nowrap;letter-spacing:2px}
.cp.gold{color:var(--gold)}.cp.white{color:var(--cream)}
.cp.dim{color:rgba(var(--cream-rgb),.78);font-weight:600;letter-spacing:4px}

/* 场景通用 */
.scene-in{width:100%}
.s-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:14px;
  animation:sIn .6s ease-out calc(var(--delay) + .05s * var(--s)) both}
.s-sys{font-size:26px;color:rgba(var(--cream-rgb),.85);letter-spacing:2px}
.s-no{font-size:44px;font-weight:900;color:var(--gold)}.s-no span{font-size:22px;color:rgba(var(--cream-rgb),.6)}
.s-sub{font-size:32px;color:var(--gold-2);letter-spacing:3px;margin-bottom:8px;
  animation:sIn .6s ease-out calc(var(--delay) + .18s * var(--s)) both}
.s-title{font-size:58px;font-weight:900;line-height:1.2;letter-spacing:1px;margin-bottom:22px;
  animation:sIn .6s ease-out calc(var(--delay) + .3s * var(--s)) both}
@keyframes sIn{from{opacity:0;transform:translateY(26px)}to{opacity:1;transform:translateY(0)}}
.dash{background:var(--paper);border:3px solid var(--line);box-shadow:0 20px 60px rgba(0,0,0,.3);color:var(--ink);
  animation:dIn .55s ease-out calc(var(--delay) + .45s * var(--s)) both}
@keyframes dIn{from{opacity:0;transform:scale(.97)}to{opacity:1;transform:scale(1)}}
.d-bar{display:flex;align-items:center;justify-content:space-between;padding:20px 30px;border-bottom:2px solid var(--line);
  font-size:24px;color:var(--ink-2)}
.d-live{color:var(--hit);font-weight:700}.d-live i{display:inline-block;width:16px;height:16px;border-radius:50%;background:var(--hit);margin-right:10px;
  animation:pulse 1.2s ease-in-out infinite}
@keyframes pulse{50%{opacity:.25}}
.d-body{padding:34px 30px 26px;min-height:760px}
.d-finding{display:flex;align-items:center;gap:18px;padding:26px 30px;background:var(--hit-soft-2);border-top:3px solid var(--hit);
  font-size:32px;font-weight:800;color:var(--ink);animation:sIn .5s ease-out calc(var(--delay) + 3.4s * var(--s)) both}
.f-flag{background:var(--hit);color:#fff;font-size:26px;padding:8px 18px;letter-spacing:3px;flex:none}
.viz{width:100%}

/* 页1 地块网格 */
.grid-cells{display:grid;grid-template-columns:repeat(6,1fr);gap:12px}
.g-cell{aspect-ratio:1.35;background:var(--ok-soft);border:2px solid var(--ok-line);border-radius:6px;
  animation:cellPop .4s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.g-cell.hot{background:var(--hit-line);border-color:var(--hit);box-shadow:inset 0 0 0 3px rgba(var(--hit-rgb),.15)}
@keyframes cellPop{from{opacity:0;transform:scale(.3)}to{opacity:1;transform:scale(1)}}
.grid-legend{display:flex;gap:34px;margin-top:18px;font-size:24px;color:var(--ink-2)}
.sw{display:inline-block;width:22px;height:22px;border-radius:4px;margin-right:8px;vertical-align:-3px}
.sw.ok{background:var(--ok-soft);border:2px solid var(--ok-line)}.sw.bad{background:var(--hit-line);border:2px solid var(--hit)}
.g-mets{display:flex;gap:16px;margin-top:30px}
.g-met{flex:1;background:var(--paper-2);border:2px solid var(--line);padding:20px 16px;text-align:center}
.g-met span{display:block;font-size:24px;color:var(--ink-2);margin-bottom:8px}
.g-met b{font-size:36px;color:var(--ink)}.g-met b.bad{color:var(--hit)}

/* 页2 名单比对 */
.tbl-note{font-size:24px;color:var(--ink-2);margin-bottom:18px}
.tbl{width:100%;border-collapse:collapse;font-size:30px}
.tbl th{background:var(--sys-red);color:#fff;padding:16px 12px;text-align:left;font-size:26px;font-weight:600}
.tbl td{padding:22px 12px;border-bottom:2px solid var(--line)}
.tbl tr{animation:rowSlide .5s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.tbl tr.hot{background:var(--hit-soft-2)}
@keyframes rowSlide{from{opacity:0;transform:translateX(46px)}to{opacity:1;transform:translateX(0)}}
.tag{padding:8px 16px;border-radius:6px;font-size:26px;font-weight:700}
.tag.ok{background:var(--ok-soft);color:var(--ok)}.tag.bad{background:var(--hit);color:#fff}

/* 页3 合同卡片 */
.ct-list{display:flex;flex-direction:column;gap:22px}
.ct-card{border:3px solid var(--line);border-left:12px solid var(--hit);background:var(--paper-2);padding:26px 28px;
  animation:cardFlip .5s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
@keyframes cardFlip{from{opacity:0;transform:perspective(600px) rotateX(-28deg) translateY(20px)}to{opacity:1;transform:none}}
.ct-t{font-size:38px;font-weight:900;color:var(--ink);margin-bottom:12px}
.ct-m{font-size:30px;color:var(--ink-2);margin-bottom:10px}
.ct-f{display:inline-block;font-size:26px;font-weight:700;padding:8px 16px;border-radius:6px}
.ct-f.bad{background:var(--hit-soft);color:var(--hit)}

/* 页4 走访时间轴 */
.viz-timeline{position:relative;padding-top:60px}
.tl-line{position:absolute;left:8%;right:8%;top:96px;height:4px;background:var(--line)}
.tl-nodes{display:flex;justify-content:space-between;position:relative}
.tl-node{width:23%;text-align:center;animation:tlPop .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
@keyframes tlPop{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:translateY(0)}}
.tl-dot{width:40px;height:40px;border-radius:50%;background:var(--ok);margin:0 auto 20px;border:6px solid #fff;box-shadow:0 0 0 3px var(--ok)}
.tl-node.hot .tl-dot{background:var(--hit);box-shadow:0 0 0 3px var(--hit)}
.tl-t{font-size:30px;font-weight:800;color:var(--ink);margin-bottom:8px}
.tl-s{font-size:26px;font-weight:700}.tl-s.ok{color:var(--ok)}.tl-s.hot{color:var(--hit)}

/* 页5 材料现场对照 */
.viz-split{display:flex;align-items:stretch;gap:18px}
.sp-col{flex:1;background:var(--paper-2);border:3px solid var(--line);padding:26px 22px}
.sp-left{animation:spLeft .55s ease-out calc(var(--delay) + .6s * var(--s)) both}
.sp-right{animation:spRight .55s ease-out calc(var(--delay) + .6s * var(--s)) both}
@keyframes spLeft{from{opacity:0;transform:translateX(-40px)}to{opacity:1;transform:translateX(0)}}
@keyframes spRight{from{opacity:0;transform:translateX(40px)}to{opacity:1;transform:translateX(0)}}
.sp-h{font-size:36px;font-weight:900;text-align:center;padding-bottom:18px;border-bottom:3px solid var(--line);margin-bottom:20px}
.sp-h.ok{color:var(--ok)}.sp-h.bad{color:var(--hit)}
.sp-col ul{list-style:none;margin:0;padding:0}
.sp-col li{font-size:30px;padding:16px 0;border-bottom:2px dashed var(--line);color:var(--ink);
  animation:sIn .4s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.sp-right li{color:var(--hit);font-weight:700}
.sp-vs{align-self:center;font-size:30px;font-weight:900;color:var(--gold-2)}

/* 页6 资金流 */
.fl-row{display:flex;align-items:flex-start;justify-content:space-between;padding-top:20px}
.fl-node{width:22%;text-align:center;background:var(--paper-2);border:3px solid var(--line);padding:24px 12px;
  animation:flPop .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
@keyframes flPop{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:scale(1)}}
.fl-node.hot{border-color:var(--hit);background:var(--hit-soft-2)}
.fl-t{font-size:30px;font-weight:900;color:var(--ink);margin-bottom:8px}
.fl-node.hot .fl-t{color:var(--hit)}
.fl-s{font-size:26px;color:var(--ink-2)}
.fl-arrow{width:6%;height:4px;background:var(--gold-2);margin-top:60px;position:relative;
  animation:flLine .4s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
@keyframes flLine{from{opacity:0;transform:scaleX(0)}to{opacity:1;transform:scaleX(1)}}

/* 页7 柱状图 */
.viz-bars{padding-top:30px}
.bar-items{display:flex;align-items:flex-end;justify-content:space-around;height:560px;border-bottom:4px solid var(--line)}
.bar-item{width:21%;text-align:center;display:flex;flex-direction:column;justify-content:flex-end;height:100%}
.bar-val{font-size:30px;font-weight:900;margin-bottom:8px}.bar-val.ok{color:var(--ink-2)}.bar-val.hot{color:var(--hit)}
.bar-track{height:400px;display:flex;align-items:flex-end;justify-content:center}
.bar-fill{width:72%;background:var(--ok-ink);border-radius:8px 8px 0 0;
  animation:barGrow .6s cubic-bezier(.2,.8,.3,1) calc(var(--delay) + var(--d) * var(--s)) both}
.bar-fill.hot{background:var(--hit)}
@keyframes barGrow{from{height:0!important;opacity:.3}to{opacity:1}}
.bar-lab{font-size:26px;color:var(--ink);margin-top:16px;line-height:1.3}

/* 页8 整改回头看 */
.rc-list{display:flex;flex-direction:column;gap:14px}
.rc-item{display:flex;align-items:center;gap:22px;background:var(--paper-2);border:2px solid var(--line);padding:22px 26px;
  animation:rcIn .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
@keyframes rcIn{from{opacity:0;transform:translateX(-40px)}to{opacity:1;transform:translateX(0)}}
.rc-item.hot{border-color:var(--hit);background:var(--hit-soft-2)}
.rc-mark{width:52px;height:52px;border-radius:50%;display:flex;align-items:center;justify-content:center;
  font-size:36px;font-weight:900;color:#fff;background:var(--ok);flex:none}
.rc-item.hot .rc-mark{background:var(--hit)}
.rc-t{font-size:34px;font-weight:800;color:var(--ink);flex:1}
.rc-s{font-size:28px;font-weight:700}.rc-s.ok{color:var(--ok)}.rc-s.hot{color:var(--hit)}

/* 片尾 */
.final{align-items:center;text-align:center;animation:finHold var(--fin-dur) linear var(--delay) both}
@keyframes finHold{0%{opacity:0}8%{opacity:1}100%{opacity:1}}
.fin-eye{font-size:34px;letter-spacing:12px;color:var(--gold)}
.fin-num{font-size:150px;font-weight:900;color:var(--cream);line-height:1.15;margin:10px 0}
.fin-cta{font-size:40px;color:var(--gold-2);letter-spacing:3px}
.note{position:absolute;left:5%;right:5%;bottom:24px;z-index:8;font-size:21px;color:rgba(var(--cream-rgb),.82);line-height:1.5}
.note b{color:var(--gold)}
"""


def fit_js():
    return r"""<script>
(function(){
  var avail=920, init={tMain:112,tHl:118,tSub:84};
  function w(el){var r=document.createRange();r.selectNodeContents(el);return r.getBoundingClientRect().width;}
  Object.keys(init).forEach(function(id){
    var el=document.getElementById(id); if(!el)return; var s=init[id]; el.style.fontSize=s+'px';
    var g=0; while(w(el)>avail && g++<60 && s>34){s-=3;el.style.fontSize=s+'px';}
  });
  document.querySelectorAll('.cl,.cp').forEach(function(el){
    var s=parseFloat(el.getAttribute('data-size'))||46, g=0;
    while(w(el)>avail && g++<60 && s>30){s-=2;el.style.fontSize=s+'px';}
  });
})();
</script>"""


def build(cfg):
    cover_dur = cfg.get("cover_dur", 3.5)
    page_dur = cfg.get("page_dur", 6)
    final_dur = cfg.get("final_dur", 6)
    pages = cfg["pages"]
    total = cover_dur + len(pages) * page_dur + final_dur

    if cfg.get("cover_lines"):
        lines = ""
        for i, ln in enumerate(cfg["cover_lines"]):
            tone = ln.get("tone", "white")
            gap = ln.get("gap", 10)
            if ln.get("parts"):
                inner = "".join(
                    '<span class="cp %s" data-size="%s" style="font-size:%dpx">%s</span>'
                    % (pt.get("tone", "white"), pt["size"], pt["size"], E(pt["text"]))
                    for pt in ln["parts"])
                lines += '<div class="cl mixed" id="cl%d" style="margin-top:%dpx">%s</div>' % (i, gap, inner)
            else:
                ul = "<u>%s</u>" % E(ln["text"]) if ln.get("underline") else E(ln["text"])
                lines += ('<div class="cl %s%s" id="cl%d" data-size="%s" style="font-size:%dpx;margin-top:%dpx">%s</div>'
                          % (tone, " u" if ln.get("underline") else "", i, ln["size"],
                             ln["size"], gap, ul))
        cover = """
  <div class="frame cover">
    <div class="c-row"><div class="c-bar"></div><div>
      <div class="eye five">%s</div>
      %s
    </div></div>
  </div>""" % (E(cfg["series"]), lines)
    else:
        cover = """
  <div class="frame cover">
    <div class="c-row"><div class="c-bar"></div><div>
      <div class="eye" id="eye">%s</div>
      <div class="t-main" id="tMain">%s</div>
      <div class="t-hl" id="tHl">%s</div>
      <div class="t-sub" id="tSub"><u>%s</u></div>
      <div class="lead">%s</div>
    </div></div>
  </div>""" % (E(cfg["series"]), E(cfg["title_main"]), E(cfg["title_highlight"]),
                  E(cfg["title_sub"]), E(cfg["lead"]))

    scenes = ""
    for i, p in enumerate(pages):
        delay = cover_dur + i * page_dur
        scenes += scene(p, round(delay, 2), page_dur, len(pages))

    final_delay = cover_dur + len(pages) * page_dur
    final = """
  <div class="frame final" style="--delay:%ss">
    <div class="fin-eye">%s</div>
    <div class="fin-num">第 %d 期</div>
    <div class="fin-cta">%s</div>
  </div>""" % (round(final_delay, 2), E(cfg["series"]), cfg["episode"], E(cfg["cta"]))

    note_lines = cfg.get("note", ["会议定方向 · 巡察抓落实", "画面为模拟演示 · 非真实办案画面"])
    note = '<div class="note"><b>%s</b><br>%s</div>' % (E(note_lines[0]), E(note_lines[1]))

    doc = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<style>%s</style></head>
<body data-total="%s">
<div class="stage" style="--s:%.4f;--cov-dur:%ss;--fin-dur:%ss">
  <div class="red-field"></div><div class="grid"></div>
  <div class="rule-t"></div><div class="rule-b"></div>
  <div class="brand">%s</div>
%s
%s
%s
%s
</div>
%s
</body></html>""" % (E(cfg.get("page_title", "廉政预警 · 巡察解读")), CSS, total,
                        round(page_dur / 6.0, 4), cover_dur, final_dur,
                        E("智策Ai纪检利器"), cover, scenes, final, note, fit_js())
    return doc, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--output", required=True)
    themes.add_theme_arg(ap)
    a = ap.parse_args()
    cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    doc, total = build(cfg)
    doc = themes.apply_theme(doc, a.theme)
    out = pathlib.Path(a.output)
    out.write_text(doc, encoding="utf-8")
    print("%s  (total %.1fs)" % (out, total))


if __name__ == "__main__":
    main()
