#!/usr/bin/env python3
"""Template G — JS-driven剧情推演 renderer (mobile portrait, 1080x1920).

Unlike templates A–F (CSS-keyframe driven), this generator emits a real
JavaScript timeline engine:

  window.__wbSeek(t)  ->  pure-function renderAt(t), recomputing every node,
                          SVG link progress, popup scroll position, typewriter
                          text, hit badge and progress bar for the exact second.

render_video.py calls __wbSeek(t) before each frame capture, so the JS story is
frame-accurate and deterministic. In a normal browser the same engine plays
smoothly via requestAnimationFrame.

Typical story: 王某某 -> 6222****8821 脱敏账户 -> 比对确认 -> 牵出会所/宴请/礼品
-> 四条线索串回同一主体 -> 官方通报处理结果.
"""
import argparse
import html
import json
import pathlib
import re

import themes

E = html.escape

CSS = r"""
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:1080px;height:1920px;overflow:hidden;background:var(--red);
  font-family:"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif;
  color:var(--cream);-webkit-font-smoothing:antialiased}
.phone{position:relative;width:1080px;height:1920px;overflow:hidden;
  background:
    radial-gradient(ellipse 900px 600px at 50% 260px,rgba(var(--gold-rgb),.14),transparent 70%),
    linear-gradient(180deg,var(--red) 0%,var(--red-dark) 100%)}
.grid{position:absolute;inset:0;opacity:.09;pointer-events:none;
  background-image:linear-gradient(rgba(var(--cream-rgb),.5) 1px,transparent 1px),
                   linear-gradient(90deg,rgba(var(--cream-rgb),.5) 1px,transparent 1px);
  background-size:60px 60px}
.status{position:absolute;left:0;top:0;width:1080px;height:72px;
  display:flex;align-items:center;justify-content:space-between;
  padding:0 54px;font-size:24px;font-weight:700;color:var(--cream);opacity:.85}
.st-bars{display:flex;gap:8px;align-items:flex-end}
.st-bars i{display:block;width:6px;background:var(--cream);border-radius:2px}
.st-bars i:nth-child(1){height:10px}.st-bars i:nth-child(2){height:15px}
.st-bars i:nth-child(3){height:20px}.st-bars i:nth-child(4){height:26px}
.st-bat{width:44px;height:22px;border:2px solid var(--cream);border-radius:6px;
  position:relative;padding:2px}.st-bat b{display:block;height:100%;width:78%;background:var(--cream);border-radius:2px}
.appbar{position:absolute;left:0;top:72px;width:1080px;height:120px;
  padding:18px 54px 0;background:rgba(0,0,0,.18);border-bottom:1px solid rgba(var(--gold-rgb),.24)}
.app-title{font-size:38px;font-weight:800;letter-spacing:2px}
.app-sub{font-size:22px;color:var(--gold);margin-top:6px;opacity:.9}
.prog{position:absolute;left:0;bottom:0;height:5px;width:0;background:var(--gold);
  box-shadow:0 0 14px rgba(var(--gold-rgb),.7)}

/* ---------- 链路图 ---------- */
.graph{position:absolute;left:0;top:192px;width:1080px;height:628px}
.g-head{display:flex;align-items:center;justify-content:space-between;
  padding:0 54px 10px;font-size:22px;letter-spacing:2px;color:var(--gold)}
.g-head .pill{font-size:19px;padding:5px 16px;border-radius:20px;
  border:1px solid rgba(var(--gold-rgb),.45);background:rgba(var(--gold-rgb),.10)}
.g-canvas{position:relative;width:972px;height:560px;margin:0 auto}
.g-svg{position:absolute;inset:0;width:972px;height:560px;overflow:visible}
.g-svg path{fill:none;stroke:var(--gold);stroke-width:3;
  stroke-linecap:round;stroke-dasharray:1000;stroke-dashoffset:1000;opacity:.9}
.g-svg path.dash{stroke-dasharray:10 10;stroke-dashoffset:0;opacity:0}
.g-svg circle{opacity:0}
.node{position:absolute;background:rgba(var(--cream-rgb),.07);
  border:2px solid rgba(var(--gold-rgb),.22);border-radius:18px;
  padding:14px 20px;opacity:.32;transform:scale(.96);
  transition:none;text-align:center}
.node .n-tag{font-size:19px;color:var(--gold);letter-spacing:1px}
.node .n-main{font-size:31px;font-weight:800;color:var(--cream);margin-top:5px;line-height:1.25}
.node .n-sub{font-size:19px;color:var(--cream);opacity:.72;margin-top:5px}
.node.hit{opacity:1;border-color:rgba(var(--gold-rgb),.85);
  background:rgba(var(--cream-rgb),.12);box-shadow:0 0 34px rgba(var(--gold-rgb),.20)}
.node.subject{border-color:rgba(var(--hit-rgb),.9);background:rgba(var(--hit-rgb),.16)}
.node.subject .n-main{color:var(--gold);font-size:38px}
.edge-lab{position:absolute;font-size:19px;font-weight:700;color:var(--gold);
  background:var(--red-dark);padding:4px 12px;border-radius:12px;
  border:1px solid rgba(var(--gold-rgb),.35);opacity:0;white-space:nowrap}
.edge-lab.hit{opacity:1}

/* ---------- 弹窗流 ---------- */
.feed-wrap{position:absolute;left:0;top:820px;width:1080px;height:900px;overflow:hidden;
  -webkit-mask-image:linear-gradient(180deg,transparent 0%,#000 9%,#000 91%,transparent 100%)}
.feed{position:absolute;left:54px;top:0;width:972px}
.pop{width:972px;height:820px;padding:34px 40px;margin-bottom:52px;
  background:linear-gradient(180deg,rgba(var(--cream-rgb),.11),rgba(var(--cream-rgb),.04));
  border:2px solid rgba(var(--gold-rgb),.28);border-radius:26px;
  box-shadow:0 20px 55px rgba(0,0,0,.28);display:flex;flex-direction:column}
.pop.active{border-color:rgba(var(--gold-rgb),.78);
  box-shadow:0 24px 65px rgba(0,0,0,.42),0 0 0 2px rgba(var(--gold-rgb),.12)}
.pop-top{display:flex;align-items:center;justify-content:space-between}
.pop-no{font-size:22px;font-weight:800;color:var(--red-dark);background:var(--gold);
  border-radius:12px;padding:5px 16px}
.pop-tag{font-size:22px;color:var(--gold);letter-spacing:2px}
.pop-title{font-size:46px;font-weight:800;margin-top:22px;line-height:1.28;color:var(--cream)}
.pop-line{font-size:27px;color:var(--cream);opacity:.86;margin-top:14px;line-height:1.5}
.pop-line b{color:var(--gold);font-weight:800}
.thinking{margin-top:24px;padding:20px 24px;border-radius:16px;
  background:rgba(0,0,0,.24);border:1px solid rgba(var(--gold-rgb),.22);
  min-height:170px}
.th-head{font-size:21px;color:var(--gold);letter-spacing:2px;margin-bottom:12px}
.th-body{font-size:28px;line-height:1.55;color:var(--cream);min-height:88px}
.th-body .cur{display:inline-block;width:14px;height:30px;background:var(--gold);
  vertical-align:-4px;margin-left:4px;animation:blink .8s steps(2,start) infinite}
@keyframes blink{50%{opacity:0}}
.hitbar{margin-top:22px;padding:18px 24px;border-radius:14px;
  background:rgba(var(--hit-rgb),.20);border:2px solid rgba(var(--hit-rgb),.75);
  font-size:31px;font-weight:800;color:var(--cream);opacity:0;transform:translateY(14px)}
.hitbar .mark{color:var(--gold);margin-right:10px}
.linknote{margin-top:16px;font-size:24px;color:var(--gold);opacity:0;line-height:1.45}
.simtag{position:absolute;right:34px;bottom:26px;font-size:19px;color:var(--cream);
  opacity:.55;border:1px solid rgba(var(--cream-rgb),.25);padding:3px 12px;border-radius:10px}

/* ---------- 封面 ---------- */
.cover{position:absolute;left:0;top:192px;width:1080px;height:1548px;z-index:30;
  background:linear-gradient(180deg,var(--red) 0%,var(--red-dark) 100%);
  display:flex;flex-direction:column;justify-content:center;padding:0 64px}
.cv-tag{display:inline-block;align-self:flex-start;font-size:24px;letter-spacing:3px;
  color:var(--gold);border:1px solid rgba(var(--gold-rgb),.55);border-radius:14px;
  padding:8px 20px;margin-bottom:46px}
.cv-lines{display:flex;flex-direction:column;align-items:flex-start}
.cv-l{font-weight:900;line-height:1.22;letter-spacing:2px;white-space:nowrap}
.cv-l.tone-white{color:var(--cream)}.cv-l.tone-gold{color:var(--gold)}
.cv-l.tone-dim{color:var(--cream);opacity:.62}
.cv-foot{margin-top:68px;font-size:24px;color:var(--cream);opacity:.72;line-height:1.7;white-space:pre-line}

/* ---------- 底栏 ---------- */
.footer{position:absolute;left:0;top:1720px;width:1080px;height:200px;
  background:rgba(0,0,0,.30);border-top:1px solid rgba(var(--gold-rgb),.25);
  padding:26px 54px;display:flex;flex-direction:column;justify-content:center;gap:12px}
.ft{font-size:21px;color:var(--cream);opacity:.82;line-height:1.4}
.ft b{color:var(--gold);font-weight:700}
"""

# ---------------------------------------------------------------------------
# Node / link geometry for the chain graph (972 x 560 canvas)
# ---------------------------------------------------------------------------
NODES = [
    ("payer",    20,  30, 268, 132),
    ("account",  352, 30, 300, 132),
    ("subject",  716, 30, 236, 132),
    ("venue",    20,  300, 440, 134),
    ("banquet",  512, 300, 440, 134),
    ("gift",     266, 450, 440, 100),
]
LINKS = [
    ("payer", "account", "M288 96 C320 96, 322 96, 352 96",           "¥50万 · 模拟", 240, 170),
    ("account", "subject", "M652 96 C682 96, 686 96, 716 96",         "比对确认", 626, 170),
    ("account", "venue", "M460 162 C410 230, 250 230, 240 300",       "", 0, 0),
    ("account", "banquet", "M540 162 C600 230, 730 230, 732 300",     "", 0, 0),
    ("venue", "subject", "M460 367 C680 367, 834 240, 834 162",       "", 0, 0),
    ("banquet", "subject", "M732 300 C780 240, 834 230, 834 162",     "", 0, 0),
    ("gift", "subject", "M706 450 C860 450, 900 300, 900 162",        "", 0, 0),
]


def E2(s):
    return html.escape(str(s), quote=True)


def build(cfg):
    total = float(cfg.get("total", 48.0))
    steps = cfg["steps"]
    cover_hold = float(cfg.get("cover_hold", 3.0))

    # Assign explicit start/end if not provided, ending at total.
    span = total - cover_hold
    weights = [float(s.get("weight", 1.0)) for s in steps]
    wsum = sum(weights)
    cur = cover_hold
    for s, w in zip(steps, weights):
        s["start"] = round(cur, 3)
        cur += span * w / wsum
        s["end"] = round(cur, 3)

    # ---- cover lines ----
    cv = []
    for ln in cfg.get("cover_lines", []):
        cv.append('<div class="cv-l tone-%s" style="font-size:%dpx;margin-top:%dpx">%s</div>' % (
            E2(ln.get("tone", "white")), int(ln.get("size", 80)),
            int(ln.get("gap", 10)), E2(ln["text"])))
    cover_html = (
        '<div class="cover" id="cover">'
        '<div class="cv-tag">%s</div><div class="cv-lines">%s</div>'
        '<div class="cv-foot">%s</div></div>'
    ) % (E2(cfg.get("cover_tag", "真实通报 · 模拟推演")), "".join(cv),
         E2(cfg.get("cover_foot", "")))

    # ---- graph nodes / links ----
    nodes = cfg.get("nodes", {})
    node_html = []
    for key, x, y, w, h in NODES:
        d = nodes.get(key, {})
        sub = ('<div class="n-sub">%s</div>' % E2(d["sub"])) if d.get("sub") else ""
        cls = "node subject" if key == "subject" else "node"
        node_html.append(
            '<div class="%s" id="nd-%s" style="left:%dpx;top:%dpx;width:%dpx;height:%dpx">'
            '<div class="n-tag">%s</div><div class="n-main">%s</div>%s</div>'
            % (cls, key, x, y, w, h, E2(d.get("tag", "")),
               E2(d.get("main", "")), sub))
    link_html = []
    lab_html = []
    for i, (a, b, dpath, lab, lx, ly) in enumerate(LINKS):
        link_html.append('<path id="lk-%d" d="%s"/>' % (i, dpath))
        if lab:
            lab_html.append('<div class="edge-lab" id="el-%d" style="left:%dpx;top:%dpx">%s</div>'
                            % (i, lx, ly, E2(lab)))

    # ---- popups ----
    pops = []
    for i, s in enumerate(steps):
        lines = "".join('<div class="pop-line">%s</div>' % t for t in s.get("lines", []))
        sim = ('<div class="simtag">%s</div>' % E2(s["sim"])) if s.get("sim") else ""
        pops.append(
            '<div class="pop" id="pop-%d" data-i="%d">'
            '<div class="pop-top"><span class="pop-no">%02d</span><span class="pop-tag">%s</span></div>'
            '<div class="pop-title">%s</div>%s'
            '<div class="thinking"><div class="th-head">▸ 深度思考 · 逐项比对</div>'
            '<div class="th-body"><span id="th-%d"></span><span class="cur"></span></div></div>'
            '<div class="hitbar" id="hb-%d"><span class="mark">●</span>%s</div>'
            '<div class="linknote" id="ln-%d">%s</div>%s</div>'
            % (i, i, i + 1, E2(s.get("tag", "线索比对")), E2(s.get("title", "")),
               lines, i, i, E2(s.get("hit", "")), i, E2(s.get("link", "")), sim))
    feed_html = "".join(pops)

    # ---- JS timeline data ----
    js_steps = []
    for i, s in enumerate(steps):
        js_steps.append({
            "start": s["start"], "end": s["end"],
            "thought": s.get("thought", ""),
            "hit_at": round(s["start"] + float(s.get("hit_delay", 2.6)), 3),
            "link_at": round(s["start"] + float(s.get("link_delay", 3.4)), 3),
            "nodes": s.get("nodes", []),
            "links": s.get("links", []),
            "labs": s.get("labs", []),
        })

    payload = {
        "total": total, "cover_hold": cover_hold,
        "slot": 872, "move": 2.4, "steps": js_steps,
        "link_paths": [p for _, _, p, _, _, _ in LINKS],
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")

    js = r"""
(function(){
  var D = JSON.parse(document.getElementById('storyData').textContent);
  var T = D.total, H = D.cover_hold, ST = D.steps, N = ST.length;
  var manual = false, rafId = 0, t0 = performance.now();

  function clamp(v,a,b){return v<a?a:(v>b?b:v)}
  function ease(x){x=clamp(x,0,1);return x*x*(3-2*x)}
  function $(id){return document.getElementById(id)}

  function seek(t){
    t = clamp(t, 0, T);
    // progress bar
    $('prog').style.width = (100*t/T).toFixed(3)+'%';
    // cover fade out in the last 0.8s of cover_hold
    var cov = $('cover');
    cov.style.opacity = (t < H-0.8 ? 1 : clamp((H-t)/0.8,0,1)).toFixed(3);
    cov.style.display = t >= H ? 'none' : 'flex';

    // determine active step & slow stepped popup scroll
    var idx = -1;
    for(var i=0;i<N;i++){ if(t >= ST[i].start){ idx=i; } }
    var scroll = 0;
    if(idx >= 0){
      var s = ST[idx];
      var prev = idx===0 ? 0 : idx*D.slot;
      var cur  = idx*D.slot;
      var p = ease((t - s.start)/D.move);
      scroll = prev + (cur-prev)*p;
    } else {
      scroll = 0;
    }
    $('feed').style.transform = 'translate3d(0,'+(-scroll).toFixed(2)+'px,0)';

    // per-step thought typewriter, hit, link, popup active
    for(var j=0;j<N;j++){
      var st = ST[j], pop = $('pop-'+j);
      var active = (j===idx);
      pop.className = active ? 'pop active' : 'pop';
      var th = $('th-'+j);
      var n = st.thought.length;
      var frac = clamp((t - (st.start+0.45))/2.1, 0, 1);
      th.textContent = st.thought.slice(0, Math.floor(n*frac));
      $('hb-'+j).style.opacity = t >= st.hit_at ? '1' : '0';
      $('hb-'+j).style.transform = t >= st.hit_at ? 'translateY(0)' : 'translateY(14px)';
      $('ln-'+j).style.opacity = t >= st.link_at ? '1' : '0';
    }

    // graph nodes & links: cumulative state from all steps whose start <= t
    var nodeOn = {}, linkOn = {}, labOn = {};
    for(var k=0;k<=idx;k++){
      var sk = ST[k];
      var p2 = ease((t - sk.start)/1.5);
      for(var a=0;a<sk.nodes.length;a++) nodeOn[sk.nodes[a]] = Math.max(nodeOn[sk.nodes[a]]||0, p2);
      for(var b=0;b<sk.links.length;b++){
        var li = sk.links[b];
        var lp = ease((t - sk.start - b*0.45)/1.5);
        linkOn[li] = Math.max(linkOn[li]||0, lp);
      }
      for(var c=0;c<sk.labs.length;c++){
        var lp2 = ease((t - sk.start - 0.9)/0.7);
        labOn[sk.labs[c]] = Math.max(labOn[sk.labs[c]]||0, lp2);
      }
    }
    var keys = Object.keys(nodeOn);
    for(var u=0;u<keys.length;u++){
      var el = $('nd-'+keys[u]);
      if(!el) continue;
      var v = nodeOn[keys[u]];
      el.style.opacity = (0.32 + 0.68*v).toFixed(3);
      el.style.transform = 'scale('+(0.96+0.04*v).toFixed(3)+')';
      if(v>0.6) el.classList.add('hit'); else el.classList.remove('hit');
    }
    var lk = Object.keys(linkOn);
    for(var q=0;q<lk.length;q++){
      var pe = $('lk-'+lk[q]);
      if(pe) pe.style.strokeDashoffset = (1000*(1-linkOn[lk[q]])).toFixed(1);
    }
    var lb = Object.keys(labOn);
    for(var r=0;r<lb.length;r++){
      var le = $('el-'+lb[r]);
      if(le) le.style.opacity = labOn[lb[r]].toFixed(3);
    }
  }

  window.__wbSeek = function(t){ manual=true; if(rafId) cancelAnimationFrame(rafId); seek(t); };
  function loop(now){
    if(manual) return;
    seek((now-t0)/1000);
    if((now-t0)/1000 < T) rafId = requestAnimationFrame(loop);
  }
  seek(0);
  rafId = requestAnimationFrame(loop);
})();
"""

    doc = (
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<title>%s</title><style>%s</style></head>'
        '<body data-total="%.2f">'
        '<div class="phone"><div class="grid"></div>'
        '<div class="status"><span>20:26</span>'
        '<span class="st-bars"><i></i><i></i><i></i><i></i></span>'
        '<span class="st-bat"><b></b></span></div>'
        '<div class="appbar"><div class="app-title">%s</div>'
        '<div class="app-sub">%s</div><div class="prog" id="prog"></div></div>'
        '<div class="graph"><div class="g-head"><span>资金与行为关联链路</span>'
        '<span class="pill">模拟推演 · 非真实办案系统</span></div>'
        '<div class="g-canvas"><svg class="g-svg" viewBox="0 0 972 560">%s</svg>%s%s</div></div>'
        '<div class="feed-wrap"><div class="feed" id="feed">%s</div></div>'
        '%s'
        '<div class="footer"><div class="ft"><b>真实案例来源：</b>%s</div>'
        '<div class="ft"><b>画面为模拟演示 · 非真实办案画面</b>（金额与账户为脱敏演示数据）</div></div>'
        '</div>'
        '<script type="application/json" id="storyData">%s</script>'
        '<script>%s</script></body></html>'
    ) % (
        E2(cfg.get("page_title", "廉政线索推演 · 模拟演示")), CSS, total,
        E2(cfg.get("app_title", "廉政线索智能推演")),
        E2(cfg.get("app_sub", "模拟演示 · 非真实办案系统")),
        "".join(link_html), "".join(lab_html), "".join(node_html),
        feed_html, cover_html,
        E2(cfg.get("case_source", "官方公开通报（已脱敏）")),
        data_json, js,
    )
    return doc, total


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--output", required=True)
    themes.add_theme_arg(ap)
    a = ap.parse_args()
    cfg = json.loads(pathlib.Path(a.config).read_text(encoding="utf-8"))
    doc, total = build(cfg)
    doc = themes.apply_theme(doc, a.theme)
    out = pathlib.Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    print("wrote %s (%.2fs, %d steps)" % (out, total, len(cfg["steps"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
