---
name: wechat-channel-viral-series
description: This skill should be used when planning, writing, or producing the next WeChat Channels (视频号) short video for the account 智策Ai联合研发人张大树, especially for AI anti-corruption / disciplinary-supervision topics that inherit the account's proven viral formula. It carries the account profile, observed performance data, the "AI监督系列 第 X 期" badge convention, a 9:16 HTML recording-page generator, an automatic MP4 video renderer, and a five-topic shortlist workflow. Triggers include "下一个视频发什么", "视频号爆款", "AI监督系列", "做一页竖屏网页录制视频", "生成视频", "继承爆款".
agent_created: true
---

# 视频号继承爆款技能

## Overview

Produce a next-episode WeChat Channels short video for 智策Ai联合研发人张大树 by reusing the account's own proven viral pattern. Always start by offering five candidate topics for the user to choose from. After selection, generate a self-contained 9:16 HTML page and render it into a 1080x1920 MP4 video. Keep the account profile and historical findings in `references/account-and-research.md`; keep the reusable page in `assets/video-template.html`; render the page with `scripts/render_episode.py` and the video with `scripts/render_video.py`.

## When to use

- When the user asks for the next video topic, a viral topic, or "继承爆款".
- When the user wants a vertical HTML page to record instead of filming or editing a video.
- When the user mentions "AI监督系列", a cover with big text, or the series badge.
- When the user wants to revisit the account's positioning, audience, or past performance.

## Core workflow

1. Read `references/account-and-research.md` before proposing anything. Treat the account profile, audience, and performance findings there as the source of truth unless the user supplies newer data.
2. ALWAYS present five candidate topics first and ask the user to choose one, unless the user has already specified the topic. Build the shortlist from `references/topic-candidates.md` plus current policy hotspots. CRITICAL: every candidate must follow episode 1's exact cover formula — `[点名对象]注意：这3类[具体异常行为]已自动预警` — and must be translatable into a backend screenshot: list the three concrete alert records (masked name + time + rule + number + risk level) for each candidate. The tone is "系统抓到你" (system catches you), NEVER "AI帮你做事" (AI as assistant); reject subtle/helper-style topics like "AI替你看报销单" or "述职报告让AI写". Each candidate must still fit the verified lane: AI + 纪检监督 + concrete scenario with a second-person hook. Show each candidate briefly with its three alert records; do not start rendering before a choice is made.
3. Decide the episode number. The badge is always `AI监督系列 第 X 期`. If the user does not specify X, use the next integer after the last produced episode and state the assumption. Episode 1 is already published and confirmed good by the user (link in `references/account-and-research.md`); the next episode defaults to 2. Treat episode 1's published video as the positive reference for layout and information density.
4. Create a JSON config with `episode`, `title_main`, `title_highlight`, `title_sub`, `lead`, `cta`, optional `system_name` / `system_meta`, `post` (title + alt_titles + hashtags for publishing), and `alerts` (three items by default). Use `assets/episode-02.json` as the primary example (episode 1 uses the older `path`-only format and still works). Follow `references/caption-guide.md` for the `post` fields: short alarm-style title with a forward-it motive, 3–5 hashtags including the fixed brand tag. Each alert item needs: `tag`, `title`, `detail`, `metric`, `unit`, `hint`, `risk` (e.g. "高危 96%"), `line_type` (one of gather/fund/spike/bars/area), `who` (masked name like "李**"), `time`, `rule`, and `others` (one dim comparison row with `who` / `time` / `rule`). For `bars`, also provide `bars` (array of values). `path` is only needed for the default `curve` type. Keep demo metrics as the user prefers; never use real names or real agency names.
5. Render the HTML page: `python scripts/render_episode.py --config <config.json> --output <output.html>`. The script fills `assets/video-template.html` and writes a single offline file with no external dependencies. It ALSO writes a publish-caption markdown (`<episode>-发布文案.md` next to the HTML) containing the main title, two alternate titles, hashtags, and a copy-paste publish body, from the `post` config (or auto-generated if absent). Deliver this caption file with the video.
6. Render the MP4 video: `python scripts/render_video.py --html <output.html> --output <output.mp4>`. The script drives Edge via CDP, freezes CSS animations, captures each frame at 1080x1920, and encodes with ffmpeg. Ensure `websocket-client` is installed; the script locates Edge/Chrome and ffmpeg automatically, or accept `--browser` / `--ffmpeg` overrides. Default 12 fps is smooth. Duration is read from `<body data-total>` that render_episode.py writes (cover 3.5 + 6 per alert + 8 if verdict + 6 final), so new scenes are reflected automatically. Verify the output with ffmpeg before delivery.
7. Export the cover PNG: capture frame 0 of the rendered MP4 (or the frozen HTML at t=0) to `<episode>-封面.png` and deliver it with the video. Because the cover is fully visible from frame 0, this PNG is identical to the first video frame and can be uploaded directly as the WeChat Channels cover — no separate cover design needed.
8. Preview the mp4 or key frames (cover, one scene, verdict popup, final badge) and confirm layout, brand placement, and watermark. Then deliver the MP4, the HTML, and the cover PNG. The HTML can still be used for manual screen recording: F fullscreen, Space pause, R replay, H show/hide the helper (hidden by default). The page holds on the final badge.
9. When new performance data becomes available, append it to `references/account-and-research.md` rather than overwriting prior observations.

## Viral formula (summary)

- Visual identity: red party-government OUTER frame (deep red background, gold rules and accents, cream text) for cover and final badge; the middle backend page is a WHITE system-screenshot look (white card on the red frame, dark ink text, red accents) so it reads like a real screenshot pasted into the video. The brand line "智策Ai纪检利器" appears on the cover only, synchronized to the cover's timing. Keep the page clean: no scan line crossing text, no helper text visible during recording (hidden by default, toggled with H), and a small "模拟演示 · 非真实案例" watermark kept compliance-safe.
- Cover: red background with gold accents, 8–12 large characters, second-person or alarm wording, no paragraph text. Use LARGE type verified for direct reuse as the video thumbnail: title-main 112px, title-hl 118px, title-sub 84px. The cover must be fully visible from frame 0 (no fade-in — use `coverHold` animation) so any frame can be captured as the WeChat Channels cover. Export a standalone cover PNG alongside the MP4 so the user can upload it directly or grab a video frame.
- Adaptive title: the scene title auto-shrinks by character count (14 characters or fewer use 66px; longer titles scale down proportionally, floor 40px) so long titles stay on one line. Do not manually shorten config titles to fit.
- Vary the trace graphic per scene: NEVER reuse the same upward curve for all three alerts. Set `line_type` in each alert to match the anomaly type; the template renders a distinct SVG shape for each. Types: `gather` (multiple lines converging — repeated visits / gatherings), `fund` (two lines merging from both ends — money changing hands), `spike` (flat line with a sharp peak — a single triggering event such as speech), `bars` (bar chart from `bars` array — counts/amounts), `area` (filled area trend — time series). Default `curve` keeps the old single path. The shape must differ scene to scene and correspond to the anomaly's meaning; keep it secondary to the white backend page.
- Hook: 0–2 seconds of "你怕不怕 / 敢伸手就要小心 / 一把手注意".
- Body: each 6-second scene is a simulated backend alert page, not an abstract curve. The backend page is the MAIN visual and must fill most of the vertical frame — scale system bar, title, list rows, metrics to large type (verified sizes in `assets/video-template.html`). The trajectory curve is SECONDARY: keep its map at about half the frame width / 250px tall, below the alert list, as supporting evidence only. Do not shrink the page or enlarge the curve. The page must carry the three deterrent elements: (1) 指向性 — masked subject `李**`, timestamp, rule on a hit row; (2) 命中标记 — a gold "命中" stamp and a red lock box on the track; (3) 后果推进 — a flow bar `预警命中 › 线索登记 › 核查中` that advances one step per scene, plus a risk score. Only one row is highlighted per scene; keep other rows dim. Add irreversibility wording `轨迹已固化 · 不可删除`. Use "模拟演示" watermark; never use real names, real agency names, or imply a real case.
- Verdict popup (differentiator): after the three alert scenes, add a "综合研判·高危预警" modal that aggregates the three hits onto one masked cadre (`verdict` config: `who`, `lines` array of three, `score`). It must pop in over a dimmed backdrop, list the three hits, show 综合风险 <score>% and a "判定为高危" button. This gives the episode a memorable 眼前一亮 moment and a "人员视角" payoff after the three "规则视角" scenes. The popup scene lasts 8 seconds. Older episodes without `verdict` skip it.
- Close: the unified `AI监督系列 第 X 期` badge in large type plus one short line of CTA.
- Proven distribution signal: episode 1 hit 44.5万 plays with 7630 shares vs only 1437 likes — this format is SHARE-driven (people forward it to a specific someone), not like-driven. Prioritize topics that make the viewer think "this needs to be sent to [a leader / colleague / someone]". Reuse the published episode 1 as the positive baseline.
- Runtime: 6–15 seconds for pure hook clips; up to about 30 seconds for the HTML screen-recording format with three scenes.

## Compliance guardrails

- Use official, public policy language and generic/scenario-based examples only.
- Do not fabricate or assert wrongdoing by any real individual, and do not present demo data as an actual case.
- Keep the "模拟演示" watermark visible in every generated page.

## Resources

- `references/account-and-research.md` — account attributes, audience, observed view counts, winning and losing themes, current topic angles.
- `references/topic-candidates.md` — rolling pool of five-topic shortlists with hook lines and angles.
- `references/caption-guide.md` — publish title and hashtag rules (short alarm-style headline, forward motive, 3–5 tags).
- `assets/video-template.html` — offline 9:16 animated HTML template with cover, dynamic scenes, and series badge.
- `assets/episode-01.json` — example config for "一把手注意：这3类异常出行轨迹已自动预警".
- `scripts/render_episode.py` — deterministic renderer from config JSON to a standalone HTML file.
- `scripts/render_video.py` — CDP + ffmpeg renderer from the HTML to a 1080x1920 MP4.
