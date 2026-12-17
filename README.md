# 视频号继承爆款技能（wechat-channel-viral-series）

一套为微信视频号「AI + 纪检监督」内容量身的自动化技能：从账号历史爆款数据中提炼规律，每次先给出 5 个候选主题供选择，选定后自动生成 **9:16 竖屏 HTML 录制页** 并渲染成 **MP4 成片**。

本仓库既是可安装的 WorkBuddy 技能包，也是一套可直接运行的独立脚本工具。

## 效果预览

视频结构：**红色党政风格封面 → 白底模拟后台预警页（主体）→ 红色片尾角标**。

![后台预警页示例](examples/frames/后台预警页-示例.png)

- 第 1 期（已发布，44.5万播放 / 7630转发）——一把手注意：这3类异常出行轨迹已自动预警
  - 成片：[examples/ep01-成片.mp4](examples/ep01-成片.mp4) · 录制页：[examples/ep01-录制页.html](examples/ep01-录制页.html) · 配置：[examples/ep01-配置.json](examples/ep01-配置.json)
- 第 2 期——年轻干部注意：这3类饭局围猎已自动预警
  - 成片：[examples/ep02-成片.mp4](examples/ep02-成片.mp4) · 录制页：[examples/ep02-录制页.html](examples/ep02-录制页.html) · 配置：[examples/ep02-配置.json](examples/ep02-配置.json) · 封面图：[examples/ep02-封面.png](examples/ep02-封面.png) · 发布文案：[examples/ep02-发布文案.md](examples/ep02-发布文案.md)

封面从第一帧就完整显示（无渐显），可直接截视频首帧当封面，或上传随片导出的封面 PNG，无需另做封面。每期还同时产出一份发布文案——主标题、2 个备选标题、话题标签和可直接粘贴的发布正文。

## 核心思路

1. **继承自己账号的爆款**：不套用通用模板，而是基于本账号历史播放数据（见 `skill/references/account-and-research.md`），锁定真正跑出 10万+ 的内容形态。
2. **每次先选主题**：生成视频前，先从候选池（`skill/references/topic-candidates.md`）挑 5 个主题给用户选，选定后才渲染。
3. **警示三要素**：后台预警页必须有「指向性（脱敏主体+时间+规则）、命中标记（红色命中章+锁定框）、后果推进（预警命中→线索登记→核查中）」。
4. **后台为主、曲线为辅**：中间主体是一张白底系统截图风格的后台页，轨迹曲线缩小到次要位置。
5. **合规底线**：姓名脱敏、系统名用自有品牌（智策Ai纪检利器）、绝不出现真实机关名称或真实案例，全程保留「模拟演示 · 非真实案例」水印。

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

也可直接安装打包 zip：把本仓库 release 里的 `wechat-channel-viral-series.zip` 解压到 `~/.workbuddy/skills/`。

### 作为独立脚本使用

需要 Python 3.10+，并安装两个依赖：

```bash
pip install websocket-client
```

另外需要本机有 Edge 或 Chrome 浏览器，以及 ffmpeg（脚本会自动探测常见安装路径，找不到时用 `--browser` / `--ffmpeg` 手动指定）。

## 用法

### 1. 准备配置 JSON

参考 `examples/ep01-配置.json`。一个配置包含封面文案、系统栏文案和三条预警记录：

```json
{
  "episode": 1,
  "title_main": "一把手注意",
  "title_highlight": "3类异常出行轨迹",
  "title_sub": "已自动预警",
  "lead": "AI监督系列 · 第 1 期",
  "cta": "让数据说话，让监督有力",
  "system_name": "智策Ai纪检利器 · 智能预警平台",
  "system_meta": "已接入 16 类数据源 · 每 30 秒刷新 · 数据自动留痕",
  "alerts": [
    {
      "tag": "预警 01 / 03",
      "title": "非工作时段频繁出入同一场所",
      "detail": "同一地点 3 次出现，均不在报备行程内",
      "who": "李**",
      "time": "21:42",
      "rule": "非工作时段重复到访",
      "metric": "3",
      "unit": "次命中",
      "hint": "轨迹碰撞：非工作时段重复到访",
      "risk": "高危 96%",
      "path": "M120,320 C260,300 300,180 460,190 S680,140 760,90",
      "others": [{ "who": "张**", "time": "03:17", "rule": "公务卡异地消费预警" }]
    }
  ]
}
```

字段说明：

| 字段 | 含义 |
|------|------|
| `episode` | 期数，用于片尾「AI监督系列 第 X 期」角标 |
| `title_main` / `title_highlight` / `title_sub` | 封面三行大字（主标题 / 金色强调 / 副标题） |
| `system_name` / `system_meta` | 后台页顶部系统栏名称与说明 |
| `alerts[]` | 三段预警场景，每段 6 秒 |
| `alerts[].who` | 脱敏姓名，如 `李**` |
| `alerts[].time` / `rule` | 命中时间、命中规则 |
| `alerts[].metric` / `unit` | 大数字指标，如 `3` / `次命中` |
| `alerts[].risk` | 风险等级文案，如 `高危 96%` |
| `alerts[].line_type` | 轨迹图形类型，按异常类型选：`gather`（多点汇聚，饭局/到访）、`fund`（双线汇合，资金代付）、`spike`（突刺折线，单次触发事件）、`bars`（柱状图，需配 `bars` 数值数组）、`area`（面积趋势）。三段必须各不相同，不要都用同一条上扬曲线 |
| `alerts[].path` | 仅 `line_type` 为默认 `curve` 时需要的 SVG path |
| `alerts[].others` | 对比用的次要记录（压暗显示），保持焦点唯一 |
| `verdict`（可选） | 三段之后的"综合研判·高危预警"弹窗，把三条命中汇总到一个干部。含 `who`（脱敏姓名）、`lines`（三条命中摘要数组）、`score`（综合风险百分比数字）。弹窗停留 8 秒，不配则跳过 |

### 2. 生成 HTML 录制页

```bash
python skill/scripts/render_episode.py \
  --config examples/ep01-配置.json \
  --output my-episode.html
```

产出一个**完全离线、无外部依赖**的 9:16 竖屏网页。浏览器打开后可手动录屏：

- `F` 全屏
- `空格` 暂停/继续
- `R` 重播
- `H` 显示/隐藏操作提示（默认隐藏，不会拍进画面）

### 3. 渲染 MP4 成片

```bash
pip install websocket-client
python skill/scripts/render_video.py \
  --html my-episode.html \
  --output my-episode.mp4 \
  --fps 12
```

脚本通过浏览器调试协议把 CSS 动画逐帧定格截图（默认 1080×1920），再用 ffmpeg 编码成 H.264 MP4。时长从配置自动读取（封面 3.5s + 每段 6s + 片尾 6s）。

## 目录结构

```
.
├── README.md                      本说明
├── LICENSE                        MIT 许可证
├── skill/                         可安装的 WorkBuddy 技能
│   ├── SKILL.md                   技能定义与使用流程
│   ├── assets/
│   │   ├── video-template.html    9:16 竖屏动画模板
│   │   └── episode-01.json        配置样例
│   ├── references/
│   │   ├── account-and-research.md   账号属性与爆款调研
│   │   ├── topic-candidates.md       五主题候选池
│   │   └── caption-guide.md          标题与话题生成规范
│   └── scripts/
│       ├── render_episode.py      配置 → HTML + 发布文案
│       └── render_video.py        HTML → MP4
└── examples/                      第 1 期完整范例
    ├── ep01-配置.json
    ├── ep01-录制页.html
    ├── ep01-成片.mp4
    └── frames/后台预警页-示例.png
```

## 合规声明

本项目为自媒体内容创作工具，所有预警数据、人物姓名、单位名称均为**模拟演示**，不代表任何真实案件或真实系统。使用者不得将生成内容冒充为真实执纪执法机关的系统界面或真实案例，发布时应保留「模拟演示 · 非真实案例」标识并自行承担相应责任。

## License

MIT
