# FeiyangCut

面向中文口播视频的、可复现的 AI 剪辑工作流。它不是“输入一句话随机出片”，而是让 Codex/Claude Code 负责理解内容与制定方案，让 FFmpeg、Whisper 和 Remotion 负责确定性执行，并在交付前留下可检查的质量证据。

> 当前状态：`v0.1` 可运行原型。已实现素材检查、项目初始化、剪辑计划校验、本地 Whisper 转写、中文字幕生成、内容剪切、原画幅/帧率锁定、黑场/静帧/长静音/响度检查和端到端 CI 测试。

## 为什么做它

很多 AI 剪辑演示看起来很惊艳，但真正拿来做长期账号时会遇到几个问题：

- 只靠静音检测删停顿，容易把自然语气和强调一起删掉；
- Whisper 识别完直接上字幕，专有名词、数字和时间轴没人复核；
- 每次从零生成视觉风格，效果像开盲盒；
- 默认导出 1080p/30fps，悄悄改变原视频的画质和帧率；
- 最后只看几张截图，没有检查时长漂移、黑场、静帧、音轨和字幕同步。

FeiyangCut 把这些问题变成必须通过的流程门槛。

## 三层架构

```text
Agent 层       理解素材 → 选择有效表达 → 生成/修改 edit-plan.json
                     ↓
确定性执行层   Whisper → FFmpeg → Remotion / video-shotcraft
                     ↓
质量门禁层     画幅/帧率/时长 → 黑场/静帧/静音/响度 → 联系表人工复核
```

## 与常见“一句话出片”的区别

| 环节 | 常见演示流程 | FeiyangCut |
|---|---|---|
| 粗剪 | 根据静音和语气词直接删 | 先读完整语义，记录每个保留片段和原因 |
| 重复片段 | 容易漏掉不同措辞的重复表达 | 逐字稿和上下文一起判断，编辑计划可人工复核 |
| 字幕 | 一次识别后直接烧录 | 先改文本，再生成字幕；开头/中间/结尾检查漂移 |
| 画质 | 经常套固定 1080p/30fps | 默认锁定源宽高和源帧率 |
| 动效 | 每次临时生成，风格不稳定 | 使用经过调校的镜头配方，按内容选择性调用 |
| 素材 | 自动搜图但来源和相关性不稳定 | 来源清单、真实截图、显式署名，不把装饰当证据 |
| 质检 | 抽几张关键帧看看 | 自动检查媒体不变量、黑场、静帧、静音、响度并生成联系表 |

## 快速开始

要求：Python 3.10+、FFmpeg/ffprobe。Whisper 是可选依赖。

```powershell
git clone https://github.com/<your-account>/feiyangcut.git
cd feiyangcut
python -m pip install -e ".[whisper]"
```

### 1. 建立项目

```powershell
feiyangcut init "C:\video\raw.mp4" --project "edit"
```

会生成：

- `source-manifest.json`
- `media-report.json`
- `edit-plan.json`

### 2. 本地转写并生成字幕

```powershell
feiyangcut transcribe "C:\video\raw.mp4" `
  --output "edit\transcript.words.json" `
  --language zh `
  --initial-prompt "Codex, Claude Code, GitHub, Remotion"

feiyangcut captions "edit\transcript.words.json" `
  --output "edit\captions.srt" `
  --lead-ms 0
```

`lead-ms` 为正数时字幕会提前出现。只有确认整条视频存在稳定延迟时才使用；如果越到后面偏得越多，应该修时间戳，而不是继续加一个全局偏移。

### 3. 编辑并验证剪辑计划

修改 `edit/edit-plan.json` 中的 `keeps`，然后运行：

```powershell
feiyangcut validate-plan "edit\edit-plan.json"
```

### 4. 渲染和质检

```powershell
feiyangcut render "edit\edit-plan.json" --output "edit\master.mp4"

feiyangcut qa "edit\master.mp4" `
  --plan "edit\edit-plan.json" `
  --report "edit\qa-report.json" `
  --contact-sheet "edit\contact-sheet.jpg"
```

`qa-report.json` 返回 `pass`、`warn` 或 `fail`。宽高、帧率、时长和音轨等硬不变量不符合时直接失败；黑场、静帧和长静音会列出时间点供人工判断。

## Codex Skill

仓库内置 [`skills/feiyangcut`](skills/feiyangcut/SKILL.md)。安装到 Codex 后，可以直接说：

> 使用 `$feiyangcut` 把这些口播素材剪成横版视频，删除口吃和重复内容，但保留自然停顿；锁定原画质和帧率，字幕同步后再加入证据卡片与动效。

## 动效策略

FeiyangCut 不内置一套到处套用的“万能皮肤”。高级动效可接入 [video-shotcraft](https://github.com/Vincentwei1021/video-shotcraft) 的镜头卡，但只继承运动方法和调校参数，画面的字体、颜色、版式和真实截图仍由当前内容决定。

## 自动测试

每次推送到 GitHub，Actions 会：

1. 安装 FFmpeg；
2. 生成带音轨的合成测试视频；
3. 执行两段剪切和重新拼接；
4. 检查分辨率、帧率、时长和音轨是否保持；
5. 运行字幕时间偏移和计划校验测试；
6. 校验 Codex Skill 的基本结构。

## 隐私与边界

- 默认使用本地 Whisper，不要求把私人视频上传到转写服务。
- 不自动下载来历不明的素材，也不把网上截图伪装成官方证据。
- 不承诺“完全不需要人”。AI负责减少重复劳动，人负责事实、审美和最终发布判断。
- 当前版本不提供桌面时间线界面，也不会操控剪映/Premiere。复杂动效由 Remotion 工程完成。

## License

MIT

