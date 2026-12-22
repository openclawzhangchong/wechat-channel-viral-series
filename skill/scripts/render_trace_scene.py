#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Template D — 查账追踪（trace / 侦查叙事）。
区别于 Template C 的"并列清单"：本模板用一条贯穿全程的追踪进度条
（扫描→比对→溯源→穿透→研判）+ 5 种侦查可视化，讲"一张发票如何被顺藤摸瓜
揪出来"的连续过程。红底 / 白后台卡片 / 五行封面 / 片尾 / 双标注沿用既有视觉；
DOM、可视化、进度条、入场动画全部新写。全 CSS 动画（渲染器靠冻结 CSS 逐帧截图）。
"""
import argparse, json, html, pathlib
import themes

E = lambda s: html.escape(str(s))


# ---------- 顶部贯穿的追踪进度条 ----------
def trace_steps(steps, cur):
    """cur = 当前页 index(0-based)。已完成打勾，当前金色高亮，未到灰色。"""
    out = '<div class="trace-steps">'
    for i, name in enumerate(steps):
        if i < cur:
            cls, mark = "done", "✓"
        elif i == cur:
            cls, mark = "now", str(i + 1)
        else:
            cls, mark = "todo", str(i + 1)
        out += ('<div class="ts %s"><div class="ts-dot">%s</div>'
                '<div class="ts-label">%s</div></div>' % (cls, mark, E(name)))
        if i < len(steps) - 1:
            out += '<div class="ts-line %s"></div>' % ("done" if i < cur else "")
    out += '</div>'
    return out


# ---------- 5 种侦查可视化，每种一套独立 HTML + 动画 ----------
def viz_scan(p):
    d = p["data"]
    vs = d["vouchers"]
    hot = int(d.get("hot_index", len(vs) // 2))
    cards = ""
    for i, v in enumerate(vs):
        cls = "hot" if i == hot else ""
        label = E(d.get("hot_label", "抬头不符")) if cls else E(v)
        cards += ('<div class="v-card %s" style="--d:%.2fs"><span class="v-no">%02d</span>'
                  '<span class="v-amt">%s</span></div>' % (cls, 0.5 + i * 0.06, i + 1, label))
    return """
    <div class="viz viz-scan">
      <div class="scan-field">
        <div class="scan-beam"></div>
        <div class="v-grid">%s</div>
      </div>
      <div class="v-note">%s</div>
    </div>""" % (cards, E(d.get("note", "")))


def viz_compare(p):
    d = p["data"]
    def card(title, fields, bad):
        rows = ""
        for i, (k, v) in enumerate(fields):
            hl = " hot" if bad and i == 0 else ""
            rows += ('<div class="cmp-f%s"><span>%s</span><b>%s</b></div>'
                     % (hl, E(k), E(v)))
        return ('<div class="cmp-card %s"><div class="cmp-h">%s</div>%s</div>'
                % ("bad" if bad else "ok", E(title), rows))
    return """
    <div class="viz viz-compare">
      %s
      <div class="cmp-vs">VS</div>
      %s
      <div class="cmp-diff">%s</div>
    </div>""" % (card(d["left_title"], d["left"], True),
                 card(d["right_title"], d["right"], False),
                 E(d.get("diff", "")))


def viz_fundtrace(p):
    d = p["data"]
    nodes = ""
    for i, n in enumerate(d["nodes"]):
        cls = "hot" if len(n) > 2 and n[2] == "hot" else ""
        arrow = '<div class="fd-arrow" style="--d:%.2fs">›</div>' % (1.0 + i * 0.5) if i < len(d["nodes"]) - 1 else ""
        nodes += ('<div class="fd-node %s" style="--d:%.2fs"><span>%s</span>'
                  '<b>%s</b></div>%s' % (cls, 0.4 + i * 0.5, E(n[0]), E(n[1]), arrow))
    return """
    <div class="viz viz-fund">
      <div class="fd-row">%s</div>
      <div class="fd-note">%s</div>
    </div>""" % (nodes, E(d.get("note", "")))


def viz_relation(p):
    d = p["data"]
    nodes = ""
    for i, n in enumerate(d["nodes"]):
        nodes += ('<div class="rl-node" style="--d:%.2fs">%s</div>'
                  % (0.9 + i * 0.35, E(n)))
    return """
    <div class="viz viz-relation">
      <div class="rl-center">%s</div>
      <div class="rl-stem"></div>
      <div class="rl-branch"></div>
      <div class="rl-nodes">%s</div>
      <div class="rl-note">%s</div>
    </div>""" % (E(d["center"]), nodes, E(d.get("note", "")))


def viz_verdict(p):
    d = p["data"]
    lines = ""
    for i, ln in enumerate(d["lines"]):
        lines += ('<div class="vd-line" style="--d:%.2fs"><span>%%%d</span>%s</div>'
                  % (0.5 + i * 0.4, i + 1, E(ln)))
    return """
    <div class="viz viz-verdict">
      <div class="vd-score">综合风险 <b>%s%%</b></div>
      <div class="vd-lines">%s</div>
      <div class="vd-stamp">%s</div>
    </div>""" % (E(d["score"]), lines, E(d.get("stamp", "")))


VIZ = {"scan": viz_scan, "compare": viz_compare, "fundtrace": viz_fundtrace,
       "relation": viz_relation, "verdict": viz_verdict}


def scene(p, cur, delay, dur, steps, total_pages):
    viz = VIZ[p["viz"]](p)
    flag = p.get("finding_flag", "命中")
    return """
  <div class="frame scene" style="--delay:%ss;--dur:%ss">
    <div class="scene-in">
      %s
      <div class="s-head">
        <div class="s-sys">%s</div>
        <div class="s-no">%s<span>/%02d</span></div>
      </div>
      <div class="s-sub">%s</div>
      <div class="s-title">%s</div>
      <div class="dash">
        <div class="d-bar"><span class="d-live"><i></i>实时核验</span><span>%s</span></div>
        <div class="d-body">%s</div>
        <div class="d-finding"><span class="f-flag">%s</span>%s</div>
      </div>
    </div>
  </div>""" % (delay, dur, trace_steps(steps, cur), E(p["sys_sub"]), E(p["no"]),
               total_pages, E(p["eyebrow"]), E(p["title"]),
               E("自动留痕 · 不可删除"), viz, E(flag), E(p["finding"]))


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
.frame{position:absolute;inset:0;display:flex;flex-direction:column;justify-content:center;padding:3.5% 5%;
  opacity:0;z-index:3;animation:frameIO var(--dur) linear var(--delay) both}
@keyframes frameIO{0%{opacity:0;transform:scale(1.02)}4%{opacity:1;transform:scale(1)}94%{opacity:1;transform:scale(1)}100%{opacity:0;transform:scale(.99)}}
body.paused *{animation-play-state:paused!important}

/* 封面 */
.brand{position:absolute;top:40px;left:0;right:0;text-align:center;font-size:30px;letter-spacing:8px;color:var(--gold);z-index:4;
  animation:covHold var(--cov-dur) linear 0s both}
.brand::before{content:"★";display:block;font-size:24px;margin-bottom:8px}
@keyframes covHold{0%{opacity:1}92%{opacity:1}100%{opacity:0}}
.cover{animation:covHold var(--cov-dur) linear 0s both}
.eye.five{margin-bottom:26px;font-size:26px;letter-spacing:5px;color:var(--gold);margin-top:4px}
.c-row{display:flex;align-items:stretch}
.c-bar{width:10px;background:var(--gold);margin-right:24px;flex:none}
.cl{font-weight:900;line-height:1.08;white-space:nowrap;letter-spacing:2px}
.cl.gold{color:var(--gold)}.cl.white{color:var(--cream)}
.cl.dim{color:rgba(var(--cream-rgb),.78);font-weight:600;letter-spacing:4px}
.cl.u u{text-decoration-thickness:8px;text-underline-offset:12px;text-decoration-color:var(--gold)}
.cl.mixed{display:flex;align-items:baseline;gap:18px}
.cp{font-weight:900;line-height:1.08;white-space:nowrap;letter-spacing:2px}
.cp.gold{color:var(--gold)}.cp.white{color:var(--cream)}
.cp.dim{color:rgba(var(--cream-rgb),.78);font-weight:600;letter-spacing:4px}

/* 追踪进度条（贯穿全程的侦查叙事） */
.trace-steps{display:flex;align-items:flex-start;justify-content:space-between;margin:0 4px 30px;
  animation:sIn .5s ease-out calc(var(--delay) + .02s * var(--s)) both}
.ts{width:15%;text-align:center;position:relative;z-index:2}
.ts-dot{width:52px;height:52px;border-radius:50%;margin:0 auto 10px;display:flex;align-items:center;justify-content:center;
  font-size:30px;font-weight:900;border:4px solid rgba(var(--cream-rgb),.35);color:rgba(var(--cream-rgb),.6);background:var(--red-dark)}
.ts-label{font-size:22px;letter-spacing:1px;color:rgba(var(--cream-rgb),.6)}
.ts.now .ts-dot{border-color:var(--gold);color:var(--red-dark);background:var(--gold);
  box-shadow:0 0 0 8px rgba(var(--gold-rgb),.25);transform:scale(1.12)}
.ts.now .ts-label{color:var(--gold);font-weight:900}
.ts.done .ts-dot{border-color:var(--ok);background:var(--ok);color:#fff}
.ts.done .ts-label{color:rgba(var(--cream-rgb),.85)}
.ts-line{height:4px;background:rgba(var(--cream-rgb),.25);flex:1;margin-top:24px}
.ts-line.done{background:var(--ok)}

/* 场景通用 */
.scene-in{width:100%}
.s-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px;
  animation:sIn .6s ease-out calc(var(--delay) + .05s * var(--s)) both}
.s-sys{font-size:25px;color:rgba(var(--cream-rgb),.85);letter-spacing:2px}
.s-no{font-size:42px;font-weight:900;color:var(--gold)}.s-no span{font-size:22px;color:rgba(var(--cream-rgb),.6)}
.s-sub{font-size:31px;color:var(--gold-2);letter-spacing:3px;margin-bottom:6px;
  animation:sIn .6s ease-out calc(var(--delay) + .18s * var(--s)) both}
.s-title{font-size:56px;font-weight:900;line-height:1.2;letter-spacing:1px;margin-bottom:18px;
  animation:sIn .6s ease-out calc(var(--delay) + .3s * var(--s)) both}
@keyframes sIn{from{opacity:0;transform:translateY(26px)}to{opacity:1;transform:translateY(0)}}
.dash{background:var(--paper);border:3px solid var(--line);box-shadow:0 20px 60px rgba(0,0,0,.3);color:var(--ink);
  animation:dIn .55s ease-out calc(var(--delay) + .45s * var(--s)) both}
@keyframes dIn{from{opacity:0;transform:scale(.97)}to{opacity:1;transform:scale(1)}}
.d-bar{display:flex;align-items:center;justify-content:space-between;padding:16px 28px;border-bottom:2px solid var(--line);
  font-size:23px;color:var(--ink-2)}
.d-live{color:var(--hit);font-weight:700}.d-live i{display:inline-block;width:15px;height:15px;border-radius:50%;background:var(--hit);margin-right:10px;
  animation:pulse 1.2s ease-in-out infinite}
@keyframes pulse{50%{opacity:.25}}
.d-body{padding:26px 28px 22px;min-height:660px;display:flex;align-items:center}
.d-finding{display:flex;align-items:center;gap:18px;padding:22px 28px;background:var(--hit-soft-2);border-top:3px solid var(--hit);
  font-size:31px;font-weight:800;color:var(--ink);animation:sIn .5s ease-out calc(var(--delay) + 2.55s * var(--s)) both}
.f-flag{background:var(--hit);color:#fff;font-size:25px;padding:8px 18px;letter-spacing:3px;flex:none}
.viz{width:100%}

/* 页1 凭证扫描 */
.scan-field{position:relative;padding:8px 4px}
.scan-beam{position:absolute;left:0;right:0;height:6px;top:0;z-index:3;
  background:linear-gradient(90deg,transparent,var(--hit),transparent);box-shadow:0 0 26px var(--hit);
  animation:scanMove 1.5s linear calc(var(--delay) + .5s * var(--s)) both}
@keyframes scanMove{0%{top:0;opacity:0}12%{opacity:1}88%{opacity:1}100%{top:100%;opacity:0}}
.v-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.v-card{background:var(--paper-2);border:2px solid var(--line);border-radius:5px;height:104px;
  display:flex;flex-direction:column;align-items:center;justify-content:center;
  animation:cardIn .35s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.v-no{font-size:20px;color:var(--ink-2)}
.v-amt{font-size:28px;font-weight:800;color:var(--ink);margin-top:6px}
.v-card.hot{border-color:var(--hit);background:var(--hit-soft);
  animation:hotPop .5s ease-out calc(var(--delay) + 1.45s * var(--s)) both}
.v-card.hot .v-amt{color:var(--hit);font-size:30px}
@keyframes cardIn{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:scale(1)}}
@keyframes hotPop{0%{opacity:0;transform:scale(.8)}60%{transform:scale(1.14)}100%{opacity:1;transform:scale(1)}}
.v-note{font-size:24px;color:var(--ink-2);margin-top:18px;text-align:center}

/* 页2 字段比对 */
.viz-compare{display:flex;flex-wrap:wrap;gap:14px;align-items:stretch}
.cmp-card{flex:1;min-width:44%;border:3px solid var(--line);border-radius:6px;padding:20px;background:var(--paper-2);
  animation:cmpIn .5s ease-out calc(var(--delay) + .6s * var(--s)) both}
.cmp-card.bad{border-color:var(--hit);animation-delay:calc(var(--delay) + .55s * var(--s))}
@keyframes cmpIn{from{opacity:0;transform:translateY(24px)}to{opacity:1;transform:translateY(0)}}
.cmp-h{font-size:30px;font-weight:900;margin-bottom:14px;padding-bottom:10px;border-bottom:2px solid var(--line)}
.cmp-card.bad .cmp-h{color:var(--hit)}.cmp-card.ok .cmp-h{color:var(--ok)}
.cmp-f{display:flex;justify-content:space-between;gap:10px;font-size:26px;padding:9px 0;border-bottom:1px dashed var(--line)}
.cmp-f span{color:var(--ink-2)}.cmp-f b{color:var(--ink)}
.cmp-f.hot{background:var(--hit-soft);margin:0 -10px;padding:9px 10px;border-radius:4px}
.cmp-f.hot b{color:var(--hit)}
.cmp-vs{align-self:center;font-size:26px;font-weight:900;color:var(--gold-2)}
.cmp-diff{width:100%;text-align:center;font-size:27px;font-weight:800;color:var(--hit);background:var(--hit-soft-2);
  border:2px solid var(--hit);border-radius:6px;padding:14px;
  animation:sIn .5s ease-out calc(var(--delay) + 1.6s * var(--s)) both}

/* 页3 资金溯源 */
.fd-row{display:flex;align-items:center;justify-content:space-between}
.fd-node{flex:1;text-align:center;background:var(--paper-2);border:3px solid var(--line);border-radius:6px;padding:22px 8px;
  animation:fdPop .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.fd-node span{display:block;font-size:24px;color:var(--ink-2);margin-bottom:10px}
.fd-node b{font-size:40px;font-weight:900;color:var(--ink)}
.fd-node.hot{border-color:var(--hit);background:var(--hit-soft)}
.fd-node.hot b{color:var(--hit)}
@keyframes fdPop{from{opacity:0;transform:scale(.8)}to{opacity:1;transform:scale(1)}}
.fd-arrow{font-size:56px;color:var(--gold-2);font-weight:900;padding:0 4px;line-height:1;
  animation:sIn .4s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.fd-note{font-size:24px;color:var(--hit);text-align:center;margin-top:24px;font-weight:700;
  animation:sIn .5s ease-out calc(var(--delay) + 1.7s * var(--s)) both}

/* 页4 关系穿透 */
.viz-relation{text-align:center}
.rl-center{display:inline-block;background:var(--sys-red);color:#fff;font-size:34px;font-weight:900;
  padding:18px 42px;border-radius:8px;box-shadow:0 8px 24px rgba(var(--sys-rgb),.3);
  animation:rlPop .5s ease-out calc(var(--delay) + .6s * var(--s)) both}
.rl-stem{width:4px;height:44px;background:var(--gold-2);margin:0 auto}
.rl-branch{height:4px;background:var(--gold-2);margin:0 14%;
  animation:fdLine .5s ease-out calc(var(--delay) + .9s * var(--s)) both}
@keyframes fdLine{from{opacity:0;transform:scaleX(0)}to{opacity:1;transform:scaleX(1)}}
.rl-nodes{display:flex;justify-content:space-around;margin-top:0}
.rl-node{position:relative;background:var(--paper-2);border:3px solid var(--hit);border-radius:6px;
  padding:24px 6px;font-size:27px;font-weight:800;color:var(--hit);flex:1;margin:0 8px;
  animation:rlPop .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.rl-node::before{content:"";position:absolute;top:-30px;left:50%;width:4px;height:30px;background:var(--gold-2)}
@keyframes rlPop{from{opacity:0;transform:translateY(-24px)}to{opacity:1;transform:translateY(0)}}
.rl-note{font-size:24px;color:var(--ink-2);margin-top:22px}

/* 页5 研判结论 */
.vd-score{text-align:center;font-size:36px;font-weight:800;color:var(--ink);margin-bottom:20px;
  animation:fdPop .5s ease-out calc(var(--delay) + .5s * var(--s)) both}
.vd-score b{color:var(--hit);font-size:58px}
.vd-lines{display:flex;flex-direction:column;gap:14px}
.vd-line{display:flex;align-items:center;gap:16px;background:var(--paper-2);border:2px solid var(--line);
  border-radius:6px;padding:16px 20px;font-size:27px;font-weight:700;color:var(--ink);
  animation:sIn .45s ease-out calc(var(--delay) + var(--d) * var(--s)) both}
.vd-line span{width:36px;height:36px;border-radius:50%;background:var(--sys-red);color:#fff;
  display:flex;align-items:center;justify-content:center;font-size:22px;flex:none}
.vd-stamp{margin-top:24px;text-align:center;font-size:34px;font-weight:900;color:var(--hit);
  border:4px double var(--hit);border-radius:8px;padding:18px;letter-spacing:2px;
  animation:hotPop .5s ease-out calc(var(--delay) + 1.9s * var(--s)) both}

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
  var avail=920;
  function w(el){var r=document.createRange();r.selectNodeContents(el);return r.getBoundingClientRect().width;}
  document.querySelectorAll('.cl,.cp').forEach(function(el){
    var s=parseFloat(el.getAttribute('data-size'))||46, g=0;
    while(w(el)>avail && g++<60 && s>30){s-=2;el.style.fontSize=s+'px';}
  });
  document.querySelectorAll('.s-title').forEach(function(el){
    var s=56, g=0; while(w(el)>avail && g++<40 && s>34){s-=2;el.style.fontSize=s+'px';}
  });
})();
</script>"""


def build(cfg):
    cover_dur = cfg.get("cover_dur", 2.5)
    page_dur = cfg.get("page_dur", 4.5)
    final_dur = cfg.get("final_dur", 5.0)
    pages = cfg["pages"]
    steps = cfg.get("steps", ["扫描", "比对", "溯源", "穿透", "研判"])
    total = cover_dur + len(pages) * page_dur + final_dur

    # 五行层级封面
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

    scenes = ""
    for i, p in enumerate(pages):
        delay = cover_dur + i * page_dur
        scenes += scene(p, i, round(delay, 2), page_dur, steps, len(pages))

    final_delay = cover_dur + len(pages) * page_dur
    final = """
  <div class="frame final" style="--delay:%ss">
    <div class="fin-eye">%s</div>
    <div class="fin-num">第 %d 期</div>
    <div class="fin-cta">%s</div>
  </div>""" % (round(final_delay, 2), E(cfg["series"]), cfg["episode"], E(cfg["cta"]))

    note_lines = cfg.get("note", [cfg.get("case_source", ""), cfg.get("sim_notice", "")])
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
</body></html>""" % (E(cfg.get("page_title", "廉政预警 · 查账追踪")), CSS, total,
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
