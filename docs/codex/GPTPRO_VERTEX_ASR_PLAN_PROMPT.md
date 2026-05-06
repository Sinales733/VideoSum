# GPT Pro Prompt: VideoSum Vertex/Gemini ASR Plan

把下面整段发给 GPT Pro。这个版本只依赖 GitHub 仓库和公开官方文档，不要求 GPT Pro 读取任何本地文件。

```text
你是 GPT Pro。请审阅两个 GitHub 仓库，并为 VideoSum 设计一份“添加 ASR 语音转文字能力”的可执行技术计划。

请只做分析和计划，不要直接写代码。

## 必须审阅的仓库

1. VideoSum 主项目
   - https://github.com/Sinales733/VideoSum

2. Vertex/OpenClaw Bridge
   - https://github.com/gedyrione-ux/Vertex-OpenClaw-Bridge

重要要求：
- 你看不到我的本地磁盘，所以不要引用本地路径作为证据。
- 你的所有仓库证据都必须来自上面两个 GitHub 仓库。
- 引用证据时请写 GitHub 仓库名、分支/提交信息（如果可见）、仓库相对路径、相关函数/类/配置名。
- 如果仓库无法访问、文件不存在、分支为空、内容与预期不符，请直接说明，不要假装已经审阅。
- 如果你需要判断 Google/Vertex 当前能力，请优先使用 Google 官方文档，而不是只凭记忆。

## 背景目标

VideoSum 是一个以 Codex 为核心的视频总结工具。目标是让它不仅能用关键帧/画面字幕总结视频，还能先提取音频并生成带时间戳的转写文本，再把转写内容按 segment 注入分析流程。

我已经有一个 Vertex/OpenClaw Bridge 仓库。它用于把 OpenAI-compatible 请求转到 Google Vertex AI / Gemini / Imagen / Veo / Cloud Text-to-Speech 等 Google 能力。现在需要判断：这个 Bridge 是否已经能复用来做语音转文字；如果不能，应该如何扩展它，或是否应该让 VideoSum 直接接入 Google 的语音能力。

## 请先在仓库中自行确认的重点

请在 VideoSum 仓库中确认：
- 当前 CLI 命令结构是什么。
- 当前视频处理流水线如何做 ffprobe、分段、抽帧、segment package、分析与合并。
- 是否已经存在 ASR provider 抽象。
- 是否已有 faster-whisper、字幕文件读取、transcript/srt/vtt 相关代码。
- transcript 是否已经进入 segment package、metadata、prompt、schema 和最终合并流程。
- 当前测试结构、fixtures、fake provider、doctor/smoke test 是怎样的。
- `.gitignore` 是否已经排除真实视频、音频、转写、runs、outputs、token/config 等敏感或大型产物。

请在 Vertex/OpenClaw Bridge 仓库中确认：
- 当前 README 声称支持哪些 Google/Vertex 能力。
- 当前暴露了哪些 HTTP endpoint，尤其是否存在 `/v1/audio/transcriptions`、`/bridge/audio/transcriptions` 或类似 ASR endpoint。
- 当前是否只有 Text-to-Speech，而没有 Speech-to-Text。
- 当前是否有 `google-cloud-speech`、`google.cloud.speech_v2`、`SpeechClient`、`RecognizeRequest`、`BatchRecognizeRequest`、Gemini audio parts、GCS audio URI 等相关实现。
- 当前 model registry 是否包含 ASR/STT model，是否把 TTS voice 与 STT model 区分清楚。
- 当前 OpenAI-compatible chat 转 Vertex content 的兼容层是否支持 audio input、inline audio、GCS `fileData.fileUri`、audio MIME types。
- 当前认证方式、环境变量、service detection、health check 是否覆盖 `speech.googleapis.com`、Vertex Gemini audio understanding、ADC/API key 等路径。
- 当前测试结构是否足够覆盖新增 ASR endpoint/provider。

这些不是结论，而是请你在 GitHub 仓库中验证的审阅清单。

## 需要结合的官方方向

请基于官方文档判断，不要只凭模型记忆。至少考虑这两类路线：

1. Vertex AI Gemini audio understanding
   - 官方文档入口：https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/audio-understanding
   - 重点确认：
     - 哪些 Gemini on Vertex 模型支持 audio understanding/transcription。
     - 支持哪些 audio MIME types。
     - 是否支持 `audioTimestamp` 或等价时间戳能力。
     - 本地短音频是否能用 inline/base64。
     - 长音频是否需要 GCS `fileData.fileUri`。
     - 输出如何约束为带时间戳的 JSON/SRT/VTT。

2. Cloud Speech-to-Text V2
   - 官方文档入口：https://docs.cloud.google.com/speech-to-text/docs/transcription-model
   - 重点确认：
     - `chirp_3`、`chirp_2`、`telephony` 等模型适用场景。
     - synchronous recognition、batch recognition、streaming recognition 的边界。
     - Python SDK 是否需要 `google-cloud-speech`。
     - 是否需要启用 `speech.googleapis.com`。
     - ADC/project/location/recognizer 配置方式。
     - 多语言、中文、英文、混合语音、自动标点、时间戳支持方式。

## 核心判断问题

请明确回答：

1. 当前 Vertex/OpenClaw Bridge 仓库是否已经可以直接做 ASR？
2. 如果不能，缺少的是 endpoint、provider、依赖、认证、兼容层、model registry、测试，还是这些都缺？
3. 对 VideoSum 来说，优先路线应该是哪一种：
   - A. 扩展 Bridge，新增 `/v1/audio/transcriptions` 或 `/bridge/audio/transcriptions`，让 VideoSum 调 Bridge。
   - B. VideoSum 直接接入 Cloud Speech-to-Text V2。
   - C. VideoSum 直接或经 Bridge 接入 Vertex Gemini audio understanding。
   - D. 保留本地 faster-whisper 作为离线可选路径，同时新增 Vertex/Gemini/Google STT provider。
4. 这几条路线在实现成本、稳定性、时间戳质量、长视频支持、隐私/上传边界、认证复杂度、测试难度上的排序是什么？
5. 最小 MVP 应该选哪条路线，为什么？
6. 哪些能力必须先用一个 30-60 秒短视频做 live smoke test，不能只靠静态代码审查？

## 设计重点

请把计划设计到 Codex 后续可以直接实施的粒度。

### Bridge 侧

如果建议扩展 Bridge，请设计：
- 新 endpoint 命名与请求/响应格式。
- 是否兼容 OpenAI `/v1/audio/transcriptions`，以及与原生 `/bridge/audio/transcriptions` 的关系。
- ASR provider 接口。
- Gemini audio understanding provider 方案。
- Cloud Speech-to-Text V2 provider 方案。
- 短音频 inline 与长音频 GCS URI 的分界。
- 音频 MIME type、大小限制、超时、重试、错误码。
- 认证与 service detection。
- model registry 是否需要区分 `tts_voice`、`asr_model`、`chat_model`。
- health check/doctor 输出。
- 单元测试、fake provider、live smoke test。

### VideoSum 侧

请设计：
- CLI 命令与参数，例如：
  - `vcsum transcribe videos/x.mp4 --run runs/x --asr vertex-gemini`
  - `vcsum transcribe videos/x.mp4 --run runs/x --asr google-stt`
  - `vcsum all videos/x.mp4 --run runs/x --asr vertex-gemini --codex`
- 音频抽取流程：ffmpeg 输出 wav/mp3/m4a 的选择依据。
- transcript 缓存策略：hash 应覆盖视频、音频、ASR provider、model、language、prompt/config。
- 输出文件格式：
  - `transcript.json`
  - `transcript.srt`
  - `transcript.vtt`
  - 每个 segment 的 `transcript.txt`
- 如何按 segment 时间范围切分转写文本。
- 如何把 transcript 注入 `segment_input.md`、`metadata.json`、schema、segment prompt、merger prompt。
- ASR 失败时是否允许继续做视觉总结，如何在最终报告中标记缺口。
- 如何保留本地 faster-whisper/offline fallback。
- 如何避免把真实视频、音频、转写、runs、outputs、token、`.env`、ADC token 提交进 git。

## 输出格式

请输出一份中文技术计划，结构必须包含：

1. 总判断
   - 当前 Bridge 是否已经支持 ASR。
   - 证据来自哪个 GitHub 仓库和哪些相对路径。

2. 仓库证据表
   - 表格列：仓库、相对路径、观察点、它支持的结论、仍需验证的地方。

3. 官方能力判断
   - Gemini audio understanding 能做什么、不能确认什么。
   - Cloud Speech-to-Text V2 能做什么、不能确认什么。

4. 路线对比
   - A/B/C/D 四条路线分别分析。
   - 给出推荐优先级。
   - 说明什么条件下推荐会反转。

5. MVP 方案
   - 只做下一版必须可用的最小集合。
   - 不要把完整云端队列、批处理平台、复杂 UI 都塞进 MVP。

6. Bridge 改造计划
   - 文件范围。
   - 新接口。
   - provider 设计。
   - 认证和配置。
   - 测试和 live smoke。

7. VideoSum 改造计划
   - 文件范围。
   - CLI。
   - 数据流。
   - 缓存。
   - segment package。
   - schema/prompt/merger 调整。
   - 测试和 live smoke。

8. 分阶段任务表
   - 每个任务包含：目标、文件范围、验收标准、测试命令、不能做的事。

9. 风险与待验证项
   - 必须区分：
     - GitHub 仓库静态证据已经支持的判断。
     - 官方文档支持的判断。
     - 仍需要 live smoke 才能确认的判断。

10. 给 Codex 的后续实施提示词
    - 写一段可以直接给 Codex 的中文提示词，让 Codex 根据你的计划在 VideoSum 仓库中实现第一阶段。
    - 如果你的推荐路线需要同时改 Bridge，也请写清楚两个仓库的修改顺序和边界。

## 重要约束

- 不要要求读取或粘贴 `.env`、API key、token、ADC token。
- 不要建议把真实视频、音频、transcript、runs、outputs 提交进 git。
- 不要把 Text-to-Speech 的 Chirp HD voice 和 Speech-to-Text 的 Chirp model 混为一谈。
- 不要假设 Vertex API key Express Mode 一定支持 Gemini audio；需要把它列为 live smoke 待验证项。
- 不要假设 Bridge 已经支持 ASR；必须从 GitHub 代码证明。
- 不要建议直接把原始 mp4 交给 Codex 做总结。VideoSum 仍应先本地抽音频/抽帧/分段/生成结构化输入。
- 不要给泛泛功能列表。请输出能让 Codex 后续按任务表无人值守执行的计划。
```
