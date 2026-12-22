#!/usr/bin/env python3
"""Render the "three-scene narrative" variant of a 9:16 WeChat Channels video.

Template B (dramatic three-screen story), as opposed to the default template A
(three evidence scenes + verdict). The three scenes are:

  Scene 1  Alert popup on a realistic dark backend UI, with an auto-moving
           mouse cursor that clicks "查询" (query) and a query feedback line.
  Scene 2  Backend alert detail: rows light up one by one, hit row stamped,
           then a relation finding pops in.
  Scene 3  High-risk verdict: big gold exclamation + 高危 + 建议立案 +
           decision basis + composite risk score.

All motion is CSS animation (render_video.py freezes CSS animations frame by
frame); never use JS timers. Config fields: the usual episode fields plus
`story` = {backdrop, popup, warning, highrisk, durations?}. See
assets/episode-05-three-scene.json for a complete example.

Usage:
  python scripts/render_three_scene.py --config <config.json> --output <output.html>
"""
import argparse
import html
import pathlib
import re
import sys

import render_episode

NEW_CSS = """
  .mapscan { display: none; }

  /* ===== 屏1 后台系统界面背景（让弹窗更像真实系统弹出） ===== */
  .pw-backdrop { position: absolute; inset: 0; z-index: 0; background: #0e1622; color: #c8d2e0;
    display: flex; flex-direction: column; overflow: hidden; }
  .bd-top { height: 96px; flex: none; display: flex; align-items: center; justify-content: space-between;
    padding: 0 34px; background: #131e2e; border-bottom: 2px solid #26364d; }
  .bd-brand { display: flex; align-items: center; gap: 16px; font-size: 30px; color: #e8eef7; letter-spacing: 2px; font-weight: 500; }
  .bd-logo { width: 28px; height: 28px; border: 3px solid var(--gold); transform: rotate(45deg); flex: none; }
  .bd-clock { display: flex; align-items: center; gap: 18px; font-size: 24px; color: #7d8ba3; font-variant-numeric: tabular-nums; }
  .bd-online { display: flex; align-items: center; gap: 8px; color: #5fd0a0; }
  .bd-online i { width: 14px; height: 14px; border-radius: 50%; background: #5fd0a0; animation: pulse 1.1s ease-in-out infinite; }
  .bd-mainrow { flex: 1; display: flex; min-height: 0; }
  .bd-side { width: 250px; flex: none; background: #101a28; border-right: 2px solid #26364d; padding: 28px 0; }
  .bd-menu { padding: 22px 24px; font-size: 26px; color: #8896ad; display: flex; align-items: center; gap: 14px; }
  .bd-menu.on { color: #fff; background: #1c2c42; border-left: 5px solid var(--hit-red); }
  .bd-ico { width: 18px; height: 18px; border: 2px solid currentColor; opacity: .8; flex: none; }
  .bd-content { flex: 1; padding: 30px 28px; min-width: 0; display: flex; flex-direction: column; }
  .bd-ctitle { font-size: 34px; color: #e8eef7; font-weight: 500; margin-bottom: 8px; }
  .bd-csub { font-size: 24px; color: #6f7e96; margin-bottom: 24px; }
  .bd-table { border: 2px solid #26364d; background: #121e2e; }
  .bd-th, .bd-tr { display: flex; align-items: center; padding: 0 16px; }
  .bd-th { height: 58px; background: #18263a; font-size: 22px; color: #7d8ba3; border-bottom: 2px solid #26364d; }
  .bd-tr { height: 72px; font-size: 25px; color: #aab8cc; border-bottom: 1px solid #1e2c3f; }
  .bd-tr.hot { background: rgba(198,40,40,.16); color: #fff; }
  .bd-c1 { width: 18%; } .bd-c2 { width: 30%; } .bd-c3 { width: 16%; } .bd-c4 { width: 20%; } .bd-c5 { width: 16%; }
  .bd-tr.hot .bd-c3 { color: #ff6b6b; font-weight: 700; }
  .bd-tag { font-size: 20px; padding: 4px 12px; border: 1px solid #3a4b64; color: #8fa0b8; }
  .bd-tr.hot .bd-tag { border-color: var(--hit-red); color: #ff8a8a; background: rgba(198,40,40,.25); }
  .bd-foot { height: 62px; flex: none; display: flex; align-items: center; justify-content: space-between;
    padding: 0 34px; background: #131e2e; border-top: 2px solid #26364d; font-size: 22px; color: #6f7e96; }
  .bd-veil { position: absolute; inset: 0; z-index: 1; background: rgba(6,10,16,.44); pointer-events: none; }

  /* ===== 屏1 预警弹窗 + 鼠标自动点击 ===== */
  .pw-frame { justify-content: center; align-items: center; }
  .pw-card { z-index: 2; }
  .pw-card {
    width: 88%; background: var(--paper); border: 4px solid var(--hit-red);
    box-shadow: 0 26px 90px rgba(0,0,0,.45); padding: 0; position: relative;
    opacity: 0; animation: pwPop .55s cubic-bezier(.2,1.35,.4,1) calc(var(--delay,0s) + .25s) both;
  }
  @keyframes pwPop { from { opacity: 0; transform: translateY(60px) scale(.86); } to { opacity: 1; transform: translateY(0) scale(1); } }
  .pw-top { display: flex; align-items: center; gap: 16px; background: var(--hit-red); color: #fff; padding: 26px 34px; font-size: 34px; letter-spacing: 3px; }
  .pw-dot { width: 22px; height: 22px; border-radius: 50%; background: #fff; flex: none; animation: pulse 1.1s ease-in-out infinite; }
  .pw-body { padding: 50px 40px 44px; }
  .pw-who { font-size: 96px; font-weight: 900; color: var(--ink); line-height: 1.1; opacity: 0;
    animation: pwFade .45s ease-out calc(var(--delay,0s) + .9s) both; }
  .pw-behavior { display: inline-block; margin-top: 20px; font-size: 40px; color: var(--paper); background: var(--ink-2); padding: 10px 26px; letter-spacing: 4px;
    opacity: 0; animation: pwFade .45s ease-out calc(var(--delay,0s) + 1.3s) both; }
  .pw-susp { margin-top: 34px; font-size: 40px; color: var(--ink-2); }
  .pw-susp b { font-size: 100px; color: var(--hit-red); font-weight: 900; vertical-align: -6px; margin: 0 8px;
    opacity: 0; animation: pwPop .5s cubic-bezier(.2,1.4,.4,1) calc(var(--delay,0s) + 1.7s) both; }
  .pw-action { margin-top: 44px; display: flex; justify-content: flex-end; position: relative; min-height: 96px; }
  .pw-btn { font-size: 40px; font-weight: 500; color: #fff; background: var(--hit-red); padding: 20px 52px; letter-spacing: 6px;
    opacity: 0; animation: pwFade .4s ease-out calc(var(--delay,0s) + 2.2s) both, btnGray .01s linear calc(var(--delay,0s) + 4.2s) forwards; }
  @keyframes btnGray { to { background: var(--ink-2); } }
  .pw-cursor { position: absolute; right: 90px; bottom: -30px; width: 62px; height: 76px; z-index: 6; pointer-events: none;
    opacity: 0; animation: cursorMove 2.6s cubic-bezier(.3,.05,.2,1) calc(var(--delay,0s) + 2.4s) both; }
  @keyframes cursorMove {
    0%   { opacity: 0; transform: translate(230px, 150px) rotate(-12deg); }
    12%  { opacity: 1; }
    62%  { opacity: 1; transform: translate(0, 0) rotate(-12deg); }
    70%  { transform: translate(4px, 6px) rotate(-12deg) scale(.84); }
    78%  { transform: translate(0, 0) rotate(-12deg) scale(1); }
    100% { opacity: 1; transform: translate(0, 0) rotate(-12deg); }
  }
  .pw-wave { position: absolute; right: 40px; bottom: 6px; width: 60px; height: 60px; border-radius: 50%; border: 4px solid var(--hit-red);
    opacity: 0; animation: waveOut 1s ease-out calc(var(--delay,0s) + 4.2s) forwards; }
  @keyframes waveOut { 0% { opacity: .9; transform: scale(.4); } 100% { opacity: 0; transform: scale(2.2); } }
  .pw-after { margin-top: 26px; font-size: 30px; color: var(--hit-red); letter-spacing: 2px; text-align: right;
    opacity: 0; animation: pwFade .45s ease-out calc(var(--delay,0s) + 4.6s) both; }
  @keyframes pwFade { from { opacity: 0; } to { opacity: 1; } }

  /* ===== 屏2 后台预警详情 ===== */
  .wn-row { display: flex; align-items: center; gap: 20px; padding: 20px 26px; border: 2px solid var(--paper-line); background: var(--paper-2);
    font-size: 34px; color: var(--ink-2); margin-bottom: 12px;
    opacity: 0; animation: pwFade .4s ease-out calc(var(--delay,0s) + var(--i,0) * .5s + .5s) both; }
  .wn-row .k { width: 230px; flex: none; color: var(--ink-2); }
  .wn-row .v { flex: 1; color: var(--ink); font-weight: 500; }
  .wn-row.hot { background: #fff2f0; border-color: var(--hit-red); }
  .wn-row.hot .v { color: var(--hit-red); }
  .wn-row.hot .stamp { margin-left: auto; font-size: 26px; color: #fff; background: var(--hit-red); padding: 6px 16px; letter-spacing: 2px; }
  .wn-finding { margin-top: 14px; border: 3px solid var(--hit-red); background: #fff2f0; color: var(--hit-red); font-size: 30px; padding: 18px 22px;
    opacity: 0; animation: pwPop .5s cubic-bezier(.2,1.35,.4,1) calc(var(--delay,0s) + 4.2s) both; }

  /* ===== 屏3 高危判定 ===== */
  .hr-frame { justify-content: center; align-items: center; }
  .hr-mark { width: 240px; height: 240px; border-radius: 50%; border: 14px solid var(--gold); color: var(--gold);
    display: flex; align-items: center; justify-content: center; font-size: 190px; font-weight: 900; line-height: 1;
    opacity: 0; animation: hrMark .6s cubic-bezier(.2,1.5,.4,1) calc(var(--delay,0s) + .3s) both; }
  @keyframes hrMark { from { opacity: 0; transform: scale(.2) rotate(-25deg); } to { opacity: 1; transform: scale(1) rotate(0); } }
  .hr-level { margin-top: 34px; font-size: 140px; font-weight: 900; color: var(--paper); letter-spacing: 16px;
    opacity: 0; animation: hrUp .5s ease-out calc(var(--delay,0s) + 1.1s) both; }
  .hr-headline { margin-top: 14px; font-size: 80px; font-weight: 900; color: var(--paper); background: var(--hit-red); border: 3px solid var(--gold); padding: 14px 60px; letter-spacing: 12px;
    opacity: 0; animation: hrUp .5s ease-out calc(var(--delay,0s) + 1.7s) both; }
  @keyframes hrUp { from { opacity: 0; transform: translateY(30px); } to { opacity: 1; transform: translateY(0); } }
  .hr-lines { margin-top: 40px; width: 88%; display: flex; flex-direction: column; gap: 12px; }
  .hr-line { font-size: 32px; color: var(--cream); padding: 14px 22px; background: rgba(0,0,0,.42); border-left: 6px solid var(--gold);
    opacity: 0; animation: hrUp .45s ease-out calc(var(--delay,0s) + 2.3s + var(--i,0) * .45s) both; }
  .hr-score { margin-top: 34px; font-size: 34px; color: var(--gold); letter-spacing: 3px;
    opacity: 0; animation: pwFade .5s ease-out calc(var(--delay,0s) + 4.2s) both; }
  .hr-score b { font-size: 84px; color: var(--gold); font-weight: 900; vertical-align: -4px; margin: 0 6px; }

  /* ===== 案例来源 + 模拟推演双标注（真实通报案例专用，左下角常驻） ===== */
  .case-note { position: absolute; left: 20px; bottom: 20px; z-index: 7; max-width: 92%;
    display: flex; flex-direction: column; gap: 6px; pointer-events: none; }
  .case-note .src { font-size: 22px; color: rgba(255,246,230,.92); letter-spacing: 1px;
    background: rgba(8,14,24,.55); padding: 8px 14px; border-left: 4px solid var(--gold); }
  .case-note .sim { font-size: 20px; color: rgba(255,246,230,.78); letter-spacing: 1px;
    background: rgba(8,14,24,.45); padding: 6px 14px; }
  .case-note.on-red .src { color: #fff6e6; background: rgba(110,10,10,.55); }
  .case-note.on-red .sim { color: #ffe9c9; background: rgba(110,10,10,.4); }
  /* 有案例双标注时，隐藏屏1后台底栏，避免与左下角双标注重叠 */
  .with-case-note .bd-foot { visibility: hidden; }
"""

NEW_STORY_JS = """  const story = cfg.story || {};
  const durs = story.durations || {};
  const popDur = durs.popup || 7, warnDur = durs.warning || 7, hrDur = durs.highrisk || 6.5;
  const coverDur = 3.5;
  const sysName = cfg.system_name || '智策Ai纪检利器 · 智能研判平台';
  const sysMeta = cfg.system_meta || '已接入 16 类数据源 · 每 30 秒刷新 · 数据自动留痕';

  /* ----- 屏1 预警弹窗 ----- */
  const p1 = story.popup || {};
  const popDelay = coverDur.toFixed(1);
  const s1 = document.createElement('section');
  s1.className = 'frame scene pw-frame';
  s1.style.setProperty('--delay', popDelay + 's');
  s1.style.setProperty('--dur', popDur + 's');

  /* 后台系统界面背景：菜单 + 预警数据表，命中行高亮，营造"弹窗从真实后台弹出"的质感 */
  const bd = story.backdrop || {};
  const bdMenus = bd.menus || ['数据总览','预警中心','核查台账','关系图谱','资金穿透','系统设置'];
  const bdMenuHtml = bdMenus.map(function (m, i) {
    return '<div class="bd-menu' + (i === 1 ? ' on' : '') + '"><i class="bd-ico"></i>' + esc(m) + '</div>';
  }).join('');
  const bdRows = bd.rows || [
    ['王**','违规宴请','31%','已归档','19:02'],
    ['李**','网络打赏','92%','待核查','21:14'],
    ['陈**','异常出行','44%','核查中','20:47'],
    ['张**','亲属牟利','67%','核查中','18:30'],
    ['周**','高频消费','28%','已归档','17:55']
  ];
  const bdHot = (typeof bd.hot === 'number') ? bd.hot : 1;
  const bdRowHtml = bdRows.map(function (r, i) {
    return '<div class="bd-tr' + (i === bdHot ? ' hot' : '') + '">' +
      '<span class="bd-c1">' + esc(r[0]) + '</span>' +
      '<span class="bd-c2">' + esc(r[1]) + '</span>' +
      '<span class="bd-c3">' + esc(r[2]) + '</span>' +
      '<span class="bd-c4"><span class="bd-tag">' + esc(r[3]) + '</span></span>' +
      '<span class="bd-c5">' + esc(r[4]) + '</span></div>';
  }).join('');

  s1.innerHTML =
    '<div class="pw-backdrop">' +
      '<div class="bd-top">' +
        '<span class="bd-brand"><i class="bd-logo"></i>' + esc(sysName) + '</span>' +
        '<span class="bd-clock">' + esc(bd.clock || '2026-12-20 21:14:08') +
          ' <span class="bd-online"><i></i>在线</span></span>' +
      '</div>' +
      '<div class="bd-mainrow">' +
        '<div class="bd-side">' + bdMenuHtml + '</div>' +
        '<div class="bd-content">' +
          '<div class="bd-ctitle">' + esc(bd.title || '实时预警中心') + '</div>' +
          '<div class="bd-csub">' + esc(bd.subtitle || '智能研判引擎 · 自动识别 · 全量数据留痕') + '</div>' +
          '<div class="bd-table">' +
            '<div class="bd-th">' +
              '<span class="bd-c1">主体</span><span class="bd-c2">命中行为</span><span class="bd-c3">可疑度</span>' +
              '<span class="bd-c4">状态</span><span class="bd-c5">时间</span>' +
            '</div>' + bdRowHtml +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="bd-foot"><span>数据源 16 类 · 已接入</span><span>智策Ai · 模拟演示</span></div>' +
      '<div class="bd-veil"></div>' +
    '</div>' +
    '<div class="pw-card" style="--delay:' + popDelay + 's">' +
      '<div class="pw-top"><span class="pw-dot"></span><span>' + esc(p1.label || '实时预警推送') + '</span></div>' +
      '<div class="pw-body">' +
        '<div class="pw-who" style="--delay:' + popDelay + 's">' + esc(p1.who || '李**') + '</div>' +
        '<div class="pw-behavior" style="--delay:' + popDelay + 's">' + esc(p1.behavior || '网络打赏') + '</div>' +
        '<div class="pw-susp" style="--delay:' + popDelay + 's">可疑度 <b>' + esc(p1.suspicion || '92') + '</b>%</div>' +
        '<div class="pw-action" style="--delay:' + popDelay + 's">' +
          '<span class="pw-btn" style="--delay:' + popDelay + 's">' + esc(p1.btn || '查询') + ' ›</span>' +
          '<span class="pw-wave" style="--delay:' + popDelay + 's"></span>' +
          '<svg class="pw-cursor" style="--delay:' + popDelay + 's" viewBox="0 0 62 76">' +
            '<path d="M6 4 L6 60 L20 46 L30 70 L42 64 L32 41 L52 40 Z" fill="#fff" stroke="#1a2230" stroke-width="4" stroke-linejoin="round"/>' +
          '</svg>' +
        '</div>' +
        '<div class="pw-after" style="--delay:' + popDelay + 's">' + esc(p1.after || '已调取后台数据') + '</div>' +
      '</div>' +
    '</div>';
  scenes.appendChild(s1);

  /* ----- 屏2 后台预警详情 ----- */
  const w2 = story.warning || {};
  const warnDelay = (coverDur + popDur).toFixed(1);
  const s2 = document.createElement('section');
  s2.className = 'frame scene';
  s2.style.setProperty('--delay', warnDelay + 's');
  s2.style.setProperty('--dur', warnDur + 's');
  const wRows = (w2.rows || []).map(function (r, i) {
    const hot = String(r[1]).indexOf('%') >= 0 || i === (w2.rows.length - 1);
    return '<div class="wn-row' + (hot ? ' hot' : '') + '" style="--delay:' + warnDelay + 's;--i:' + i + '">' +
      '<span class="k">' + esc(r[0]) + '</span><span class="v">' + esc(r[1]) + '</span>' +
      (hot ? '<span class="stamp">命中</span>' : '') + '</div>';
  }).join('');
  const wFlow = (w2.flow || []).map(function (f, i) {
    const cls = i === 0 ? 'now' : '';
    return '<span class="step ' + cls + '">' + esc(f) + '</span>' + (i < (w2.flow.length - 1) ? '<span class="arrow">›</span>' : '');
  }).join('');
  s2.innerHTML =
    '<div class="dash">' +
      '<div class="sysbar"><span class="sysname">' + esc(sysName) + '</span>' +
        '<span class="live"><i class="live-dot"></i>实时预警</span></div>' +
      '<div class="sysmeta">' + esc(sysMeta) + '</div>' +
      '<div class="dhead"><div class="scene-tag">' + esc(w2.tag || '预警详情') + '</div>' +
        '<div class="scene-title">' + esc(w2.title || '异常预警') + '</div></div>' +
      '<div class="list" style="padding-top:8px">' + wRows + '</div>' +
      '<div class="wn-finding" style="--delay:' + warnDelay + 's">' + esc(w2.finding || '') + '</div>' +
      '<div class="flow">' + wFlow + '<span class="risk">全程留痕</span></div>' +
    '</div>';
  scenes.appendChild(s2);

  /* ----- 屏3 高危判定 ----- */
  const h3 = story.highrisk || {};
  const hrDelay = (coverDur + popDur + warnDur).toFixed(1);
  const s3 = document.createElement('section');
  s3.className = 'frame scene hr-frame';
  s3.style.setProperty('--delay', hrDelay + 's');
  s3.style.setProperty('--dur', hrDur + 's');
  s3.innerHTML =
    '<div class="hr-mark" style="--delay:' + hrDelay + 's">!</div>' +
    '<div class="hr-level" style="--delay:' + hrDelay + 's">' + esc(h3.level || '高危') + '</div>' +
    '<div class="hr-headline" style="--delay:' + hrDelay + 's">' + esc(h3.headline || '建议立案') + '</div>' +
    '<div class="hr-lines">' +
      (h3.lines || []).map(function (ln, i) {
        return '<div class="hr-line" style="--delay:' + hrDelay + 's;--i:' + i + '">' + esc(ln) + '</div>';
      }).join('') +
    '</div>' +
    '<div class="hr-score" style="--delay:' + hrDelay + 's">综合风险 <b>' + esc(h3.score || '96') + '</b>%</div>';
  scenes.appendChild(s3);

  /* 案例来源 + 模拟推演双标注：真实通报案例专用。有 case_source 时隐藏默认水印并显示双标注。
     深色半透明底 + 浅色字，在红底（封面/片尾）和白底（预警屏）上均可读。 */
  const caseSource = cfg.case_source || '';
  const simNotice = cfg.sim_notice || '画面为模拟推演 · 非真实办案画面';
  if (caseSource) {
    const wm = document.querySelector('.watermark');
    if (wm) wm.style.display = 'none';
    const notes = document.createElement('div');
    notes.className = 'case-note';
    notes.innerHTML = '<span class="src">' + esc(caseSource) + '</span>' +
      '<span class="sim">' + esc(simNotice) + '</span>';
    document.getElementById('stage').appendChild(notes);
    document.getElementById('stage').classList.add('with-case-note');
  }

  const finalDelay = (coverDur + popDur + warnDur + hrDur).toFixed(1);
  document.getElementById('final').style.setProperty('--delay', finalDelay + 's');
  const total = coverDur + popDur + warnDur + hrDur + 6;
  stage.style.setProperty('--total', total + 's');
  document.body.setAttribute('data-total', String(total));

"""

# 封面三行按文本实际宽度自适应，避免长标题超框（nowrap）
COVER_FIT = """  (function () {
    const avail = 920;
    const initial = { titleMain: 112, titleHl: 118, titleSub: 84 };
    const textWidth = function (el) {
      const r = document.createRange();
      r.selectNodeContents(el);
      return r.getBoundingClientRect().width;
    };
    Object.keys(initial).forEach(function (id) {
      const el = document.getElementById(id);
      if (!el) return;
      let size = initial[id];
      el.style.fontSize = size + 'px';
      let guard = 0;
      while (textWidth(el) > avail && guard++ < 60 && size > 32) {
        size -= 3;
        el.style.fontSize = size + 'px';
      }
    });
  })();
"""


def render(cfg: dict) -> str:
    """Build the final three-scene HTML from a config dict."""
    # 1) base HTML from the shared template (fills config + cover + final badge)
    s = render_episode.render(cfg)

    # 1b) optional series label: override the hardcoded "AI监督系列" on cover eyebrow and final badge
    series = cfg.get("series")
    if series:
        s = s.replace('<div class="badge-top">AI监督系列</div>',
                      '<div class="badge-top">' + html.escape(str(series)) + '</div>', 1)

    # 2) inject scene CSS
    s = s.replace("</style>", NEW_CSS + "</style>", 1)

    # 3) replace the scene-generation JS (from sysName through data-total)
    start = s.index("  const sysName = cfg.system_name")
    end_marker = "  document.body.setAttribute('data-total', String(total));"
    end = s.index(end_marker, start) + len(end_marker)
    s = s[:start] + NEW_STORY_JS + s[end:]

    # 4) total duration is read from the STATIC <body data-total> by render_video.py;
    #    the JS runtime value alone is not enough. Sync it here.
    durs = (cfg.get("story") or {}).get("durations") or {}
    total = 3.5 + (durs.get("popup") or 7) + (durs.get("warning") or 7) + (durs.get("highrisk") or 6.5) + 6
    s = re.sub(r'(<body[^>]*data-total=")[0-9.]+(")', r'\g<1>%s\g<2>' % total, s, count=1)

    # 5) cover title auto-fit (long titles otherwise overflow, nowrap)
    anchor = "  document.getElementById('cta').textContent = cfg.cta || '';"
    assert anchor in s, "cta anchor not found"
    s = s.replace(anchor, anchor + "\n" + COVER_FIT, 1)
    return s


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, help="path to episode JSON config")
    parser.add_argument("--output", required=True, help="path to output HTML file")
    parser.add_argument("--caption", default=None,
                        help="path to output caption markdown (default: alongside HTML)")
    args = parser.parse_args()
    try:
        cfg = render_episode.load_config(pathlib.Path(args.config))
        out = pathlib.Path(args.output)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render(cfg), encoding="utf-8")
        caption_path = pathlib.Path(args.caption) if args.caption else out.with_name("ep%02d-发布文案.md" % int(cfg["episode"]))
        caption_path.parent.mkdir(parents=True, exist_ok=True)
        caption_path.write_text(render_episode.caption_text(cfg), encoding="utf-8")
    except Exception as exc:
        print("render failed: " + str(exc), file=sys.stderr)
        return 1
    print(str(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
