# 视频号继承爆款技能（wechat-channel-viral-series）

一套为微信视频号「AI + 纪检监督」内容量身的自动化技能：从账号历史爆款数据中提炼规律，每次先给出 5 个候选主题供选择，选定后自动生成 **9:16 竖屏 HTML 录制页** 并渲染成 **30 秒 MP4 成片**。

本仓库既是可安装的 WorkBuddy 技能包，也是一套可直接运行的独立脚本工具；同时是**每期产品的归档仓库**——其他电脑 clone 后，打开 [`examples/INDEX.md`](examples/INDEX.md) 就知道生产到第几期，并能直接复用配置、文案和成片。

## 当前进度

**已生产 21 期**（详细链接见 [`examples/INDEX.md`](examples/INDEX.md)）：

| 阶段 | 期数 | 形态 |
| --- | --- | --- |
| 起步 | 01–02 | 模板 A · 三段证据预警页 |
| 改版 | 03–04 | 后台展示增强 / 主动投案叙事 |
| 三屏化 | 05–06 | 模板 B · 预警弹窗 → 自动查询 → 后台 → 高危；06 起为真实案例系列 |
| 清单化 | 07–08 | 模板 C · 8 页 / 7 页巡察解读，五行封面 |
| 案例复用 | 09–10 | 09 模板 B 发票案例；10 模板 D 同一案例改「查账追踪」叙事解疲劳 |
| 后台运镜 | 11 | 模板 E · 全电脑端后台 + 一镜到底推拉横移；首支正式藏蓝（navy）期 |
| 深度思考 | 12 | 模板 F · 手机竖屏慢速滚动弹窗，模拟 AI 逐条检索→比对→命中并串成线索链；48s |
| 政策金句 | 13 | 模板 H 合规版 · 中纪委「蝇贪蚁腐」原文逐行出字 + 出处落款 + 无品牌公益片尾；30s（crimson） |
| 节日节点 | 14 | 模板 H 合规版 · 2027 元旦春节正风肃纪通知逐行出字；30s（navy 配色轮换） |
| 民生领域 | 15 | 模板 H 合规版 · 紧盯医保、养老、“校园餐”、农村集体“三资”逐行出字；30s（jade 配色轮换） |
| 法条解读 | 16 | 模板 H 合规版 · 首屏原标题钩子＋第二屏《政务处分法》第十四条逐行出字＋分享引导页；30s（violet） |
| 纪律红线拆条 | 17–21 | 模板 H 警示款 · 由第 15 期拆出「三资四讲＋校园餐」5 条，点名岗位＋别碰红线＋碰了留痕；各 30s，配色轮换 |

第 10 期另有 **藏蓝（navy）配色试产版**：[成片](examples/ep10-藏蓝版-成片.mp4) · [封面](examples/ep10-藏蓝版-封面.png)；第 11 期另有 **模板 C 清单版**：[成片](examples/ep11-成片.mp4) · [封面](examples/ep11-封面.png)。

## 八套模板

- **A 三段证据屏**：`render_episode.py`，三张后台预警页 + 可选综合研判弹窗。
- **B 三屏叙事**：`render_three_scene.py`，预警弹窗 → 自动点查询 → 后台预警 → 高危建议立案；支持真实案例双标注。
- **C 清单解读**：`render_eight_scene.py`，任意页数、每页一种可视化，适合政策/巡察要点。
- **D 查账追踪**：`render_trace_scene.py`，贯穿全程的 5 步进度条（扫描→比对→溯源→穿透→研判）+ 5 种侦查可视化，适合把同一真实案例换叙事形态重做。
- **G 剧情推演（JS 驱动）**：`render_story_scene.py`，手机竖屏真实 JS 时间轴 `window.__wbSeek(t)`，把「王某某 → 6222 脱敏账户 → 比对确认 → 牵出会所/宴请/礼品 → 串回同一主体」演成一条前后关联的剧情，慢速弹窗滚动 + 打字机 + 生长中的 SVG 链路图；48s（≤50s），金额与账户标注模拟数据。
- **F 深度思考滚动**：`render_reasoning_scene.py`，手机竖屏模拟大模型 chain-of-thought，慢速滚动逐条「检索→比对→命中→关联」，最后用图谱把线索串回同一主体；纯前端 CSS 动画，默认 48s（≤50s），适合脱敏官方通报。
- **E 后台运镜（一镜到底巡屏）**：`render_console_scene.py`，整期是一张电脑端后台大画布 + 固定客户端外壳，镜头用一条 30 秒 CSS 轨道连续推拉/横移到 7 个模块、左侧导航同步高亮，适合「全后台截图 + 运镜」需求。配置样例与踩坑速查见 `skill/SKILL.md` 的「Template E 复现速查」。
- **H 政策金句逐行出字（合规发布版）**：`render_quote_scene.py`，官方原文一行一行蹦出（大字描边撞色）+ 日期/标题/来源常驻 + 满屏停留便于截图 + 无品牌「收藏对照／欢迎分享给身边做纪检、搞合规的同志」分享引导页；**默认 `mode: quote_only`，不放产品后台、不放品牌角标、不放品牌名**，避免权威政策与商业推广同框；首帧即封面，另可抽 15s 满屏金句帧作推荐封面；自动写发布文案，30s 原速配音。合规边界与踩坑速查见 `skill/SKILL.md` 的「Template H 合规边界」「Template H 复现速查」。

**配色轮换**：模板 C / D / E / F / G / H 支持 `--theme crimson|navy|jade|violet|slate`（见 `skill/SKILL.md` 的 Color theme rotation）。换色只改外框主色，白底后台卡片、五行封面、双标注、片尾徽章保持不变。同一主色不连续用两期。

**锁定时长与配音**：模板 A–E 成片固定 30.0 秒；模板 F / G 为 48.0 秒（用户要求不超过 50 秒）。内置配音 28.08 秒一律按原速播放（不做变速），不足部分补静音。

## 安装

### 作为 WorkBuddy 技能安装

把仓库里的 `skill/` 目录整个复制到用户技能目录：

```bash
# Windows
copy /E /I skill "%USERPROFILE%\.workbuddy\skills\wechat-channel-viral-series"

# macOS / Linux
cp -R skill ~/.workbuddy/skills/wechat-channel-viral-series
```

复制后重启 WorkBuddy（或在技能设置中刷新），技能即出现在技能列表。触发词：「下一个视频发什么」「视频号爆款」「AI监督系列」「生成视频」「继承爆款」。

### 作为独立脚本使用

需要 Python 3.10+，安装依赖并准备 Edge/Chrome 与 ffmpeg：

```bash
pip install websocket-client
```

## 用法

```bash
# 模板 C，墨绿主题
python skill/scripts/render_eight_scene.py --config skill/assets/episode-08-village-inspection.json --output out.html --theme jade

# 模板 D，藏蓝主题
python skill/scripts/render_trace_scene.py --config skill/assets/episode-10-trace-scene.json --output out.html --theme navy

# 模板 E，后台运镜（藏蓝主题）
python skill/scripts/render_console_scene.py --config skill/assets/episode-11-console-camera.json --output out.html --theme navy

# 模板 F，手机竖屏深度思考滚动（藏蓝主题）
python skill/scripts/render_reasoning_scene.py --config skill/assets/episode-12-reasoning-scroll.json --output out.html --theme navy

# 模板 G，JS 剧情推演（藏蓝主题）
python skill/scripts/render_story_scene.py --config skill/assets/episode-12-story-graph.json --output out.html --theme navy

# HTML → MP4（默认原速配音，30 秒）
python skill/scripts/render_video.py --html out.html --output out.mp4
```

录制页快捷键：`F` 全屏、`空格` 暂停/继续、`R` 重播、`H` 显示/隐藏操作提示。封面从第一帧就完整显示，可直接截首帧或随片导出的 PNG。

## 每期归档（重要）

每期交付后运行归档脚本，把成片、封面、录制页、配置、文案复制进 `examples/` 并更新 [`examples/INDEX.md`](examples/INDEX.md)：

```bash
python skill/scripts/archive_episode.py \
  --output-dir "C:/Users/Administrator/WorkBuddy/2026-12-19-08-04-15/output" \
  --repo-dir "C:/path/to/wechat-channel-viral-series" \
  --episode 12 --title "标题" --template F --theme navy
```

脚本只准备文件，**不会自动 git commit/push**——确认无误后由使用者手动提交推送。其他电脑 `git pull` 即可看到最新期数和素材。

## 目录结构

```
.
├── README.md                      本说明
├── LICENSE                        MIT 许可证
├── examples/                      每期产品归档
│   ├── INDEX.md                   期数索引（先看这个）
│   ├── epNN-成片.mp4 / 封面.png / 录制页.html / 配置.json / 发布文案.md
│   └── frames/                    示例帧
└── skill/                         可安装的 WorkBuddy 技能
    ├── SKILL.md                   技能定义、七模板、配色轮换、模板E/F/G复现速查、真实案例规则
    ├── assets/                    模板、配音、各期配置样例（含 episode-11-console-camera.json）
    ├── references/                账号数据、候选池、真实案例库、八小时外红线库
    └── scripts/                   七个渲染器 + 视频渲染器 + 主题库 + 归档脚本
```

## 合规声明

本项目为自媒体内容创作工具。纯演示期数的预警数据、人物姓名、单位名称均为**模拟演示**，不代表任何真实案件或真实系统。真实案例系列只采用官方公开通报，姓名脱敏、保留省市但避开可反查的区县镇村，视频全程保留「真实案例来源…」与「画面为模拟推演 · 非真实办案画面」双标注。不得将生成内容冒充为真实执纪执法机关的系统界面，发布时自行承担相应责任。

## License

MIT
