# GPT Pro Prompt: VideoSum Vertex/Gemini ASR Plan

把下面整段发给 GPT Pro，让它基于当前证据生成“为 VideoSum 添加语音转文字”的技术计划。请 GPT Pro 只做分析和计划，不要直接写代码。

```text
你是 GPT Pro，请基于以下本地仓库证据与官方资料，为 VideoSum 设计一个添加 ASR 语音转文字能力的可执行开发计划。

目标项目：

- `E:\myproject\VideoSum`
- 这是一个本地 Python CLI 视频总结工具。
- 当前流程已经能：读取本地视频、ffprobe 探测、固定切片、ffmpeg 抽帧、生成 segment package、调用 Codex CLI 做视觉/字幕关键帧理解、校验 `segment_result.schema.json`、合并报告。
- 当前缺口：没有真正把视频音频转写成 `transcript.txt`，所以总结主要依赖关键帧和画面字幕，视频旁白内容会缺失。

用户已有另一个本地项目：

- `E:\googlecli\bridge`
- 这是本机 Google Vertex/OpenClaw Bridge，监听默认 `127.0.0.1:4000`，目标是把 OpenAI-compatible 请求转到 Google Vertex AI / Gemini / Imagen / Veo / Cloud Text-to-Speech。
- 用户想知道能否复用这个 Bridge 和 Google Vertex AI API 来为 VideoSum 增加 ASR。

请先做架构判断，再输出计划。不要假设当前 Bridge 已经支持 ASR；请根据证据区分：

1. 当前 Bridge 已支持什么。
2. 当前 Bridge 不支持什么。
3. 可以如何扩展 Bridge。
4. VideoSum 应如何集成该能力。
5. 哪些地方必须先做 live smoke test。

## 已确认的 Bridge 证据

`E:\googlecli\bridge\README.md`：

- Bridge 自述为 “Local OpenAI-compatible bridge for routing OpenClaw requests to Google Vertex AI / Gemini, Imagen, Veo, and Cloud Text-to-Speech.”
- 暴露的 OpenAI-compatible endpoints 包括：
  - `GET /health`
  - `GET /v1/models`
  - `POST /v1/chat/completions`
  - `POST /v1/images/generations`
  - `POST /v1/audio/speech`
- 还暴露：
  - `POST /bridge/video/generations`
  - `GET /bridge/video/generations/{id}`
  - `GET /files/videos/{filename}`
- README 只写了 Cloud Text-to-Speech，不是 Speech-to-Text。
- README 的 OpenAI-compatible behavior 明确写了 speech currently supports MP3 output only。

`E:\googlecli\bridge\app\main.py`：

- POST 路由只包含：
  - `/v1/chat/completions`
  - `/bridge/chat/sessions`
  - `/bridge/chat/sessions/{id}/messages`
  - `/v1/images/generations`
  - `/v1/audio/speech`
  - `/bridge/video/generations`
- 没有 `/v1/audio/transcriptions`。
- `_handle_speech()` 读取 JSON body 的 `input` 文本、`voice` 和 `response_format`，调用 `TTSProvider(settings).synthesize(...)`，返回 `audio/mpeg`。这是 TTS，不是 ASR。

`E:\googlecli\bridge\app\providers\tts.py`：

- 只 import `google.cloud.texttospeech`。
- 只调用 `TextToSpeechClient().synthesize_speech(...)`。
- 没有 `google.cloud.speech_v2`、`SpeechClient`、`RecognizeRequest` 或音频转写逻辑。

`E:\googlecli\bridge\app\models.py`：

- model registry 只有：
  - chat models
  - Gemini image models
  - Imagen models
  - Veo video models
  - TTS voices
- `all_model_specs()` 返回 chat/image/video，不包含 ASR/STT model。
- TTS voices 包含 `zh-CN-Chirp3-HD-*` 和 `en-US-Chirp3-HD-*`，这是语音合成 voice，不是 speech recognition model。

`E:\googlecli\bridge\app\compat\chat.py`：

- `content_to_vertex_parts()` 支持：
  - string -> `{"text": ...}`
  - OpenAI-style list item type `text`
  - OpenAI-style list item type `image_url`
- `_image_part_from_url()` 可把 data URL 或 http(s) 图片转成 Vertex `inlineData`。
- 目前不支持 `input_audio`、`audio_url`、`fileData`、本地音频上传、GCS audio URI 或 audio MIME parts。

`E:\googlecli\bridge\app\config.py`：

- enabled services 检测只过滤：
  - `aiplatform.googleapis.com`
  - `texttospeech.googleapis.com`
- 没有检测 `speech.googleapis.com`。
- 认证模式有 `vertex_api_key` 和 `vertex_adc`。
- `vertex_api_key` 走 Express Mode。
- `vertex_adc` 走标准 Vertex / ADC。

`E:\googlecli\bridge\requirements.txt`：

- 包含：
  - `httpx`
  - `requests`
  - `google-genai`
  - `google-cloud-texttospeech`
  - `google-auth`
  - `python-dotenv`
- 不包含 `google-cloud-speech`。

本轮本地运行证据：

- `E:\googlecli\bridge` 是 git 仓库，且已有未提交改动。请计划中要求未来实现者保护 dirty worktree，不要回滚用户改动。
- 当前桥服务没有运行：`http://127.0.0.1:4000/health` 连接失败。
- 因为桥没启动，本轮没有做 live ASR 或 live Vertex 调用验证。

## 已确认的 VideoSum 证据

`E:\myproject\VideoSum\src\vcsum\providers\asr.py`：

- 已有 ASR provider 抽象：
  - `ASRLine(start_sec, end_sec, text)`
  - `ASRProvider.run(audio_path) -> list[ASRLine]`
- 已有 `NoneASRProvider`。
- 已有 `FasterWhisperASRProvider`，但要求显式 `model_path`，避免隐式下载模型。
- `get_asr_provider()` 只支持 `none` 和 `faster_whisper`。
- 没有 Vertex/Gemini/Cloud Speech provider。

`E:\myproject\VideoSum\src\vcsum\providers\transcript.py`：

- 已支持 `.srt` / `.vtt` 字幕文件读取。
- 输出 `TranscriptLine(start_sec, end_sec, text)`。

`E:\myproject\VideoSum\src\vcsum\pipeline\segment_pack_builder.py`：

- 当前 `segment_input.md` 只包含视频路径、segment 时间、duration、frame count、frames 表。
- `metadata.json` 只包含 segment 和 frames 信息。
- 没有把 `transcript.txt` 或 per-segment transcript lines 写入 segment package。

当前 CLI 搜索结果：

- `cli.py` 只有 `doctor --check-asr` 这个参数痕迹。
- 主流程 `extract/all/analyze/merge` 没有 ASR 参数和转写接入。

## 官方资料证据

请基于这些官方方向分析，不要只凭记忆：

1. Vertex AI Gemini audio understanding 官方文档：
   - https://docs.cloud.google.com/vertex-ai/generative-ai/docs/multimodal/audio-understanding
   - 文档说明 Gemini on Vertex AI 支持 audio understanding，可做 audio summarization、transcription、translation。
   - 支持模型包括 Gemini 3.1 Pro preview、Gemini 3 Flash preview、Gemini 2.5 Pro、Gemini 2.5 Flash 等。
   - 文档列出音频 MIME types：mp3/m4a/mpeg/mp4/ogg/wav/webm/flac 等。
   - 文档说明 `Audio transcription` 场景，可在 `generationConfig` 中启用 `audioTimestamp`。
   - REST 示例使用 `fileData.fileUri` 指向 `gs://...` 音频，并用 `generateContent`。

2. Cloud Speech-to-Text V2 官方文档：
   - https://docs.cloud.google.com/speech-to-text/docs/transcription-model
   - 文档说明 Cloud Speech-to-Text V2 支持 `chirp_3`、`chirp_2`、`telephony` 等 transcription models。
   - 短音频（under 60 seconds）可用 synchronous recognition。
   - Python 示例使用：
     - `from google.cloud.speech_v2 import SpeechClient`
     - `RecognitionConfig(auto_decoding_config=..., language_codes=[...], model="chirp_3")`
     - `RecognizeRequest(recognizer="projects/{PROJECT_ID}/locations/global/recognizers/_", content=audio_content)`
   - 长音频建议 batch recognition 或 streaming recognition。

## 需要你回答的核心问题

请明确判断：

1. 当前 `E:\googlecli\bridge` 是否“已经可以”直接调用 Vertex 里的语音转文字模型？
2. 如果不能，最小扩展路径是什么？
3. 对 VideoSum 来说，优先用哪条路线更稳：
   - A. 扩展 Bridge，新增 `/v1/audio/transcriptions` 或 `/bridge/audio/transcriptions`，让 VideoSum 调 Bridge。
   - B. VideoSum 直接接入 Google Cloud Speech-to-Text V2 `chirp_3`。
   - C. VideoSum 直接调用 Vertex Gemini audio understanding，通过现有 Bridge 的 `VertexChatProvider`/`generateContent` 机制扩展音频 part。
   - D. 保留本地 faster-whisper 为离线/可选路径，同时新增 Vertex/Gemini provider。
4. 如果用 Gemini audio understanding，如何处理：
   - 本地视频先用 ffmpeg 抽取音频。
   - 选择 WAV/MP3/M4A 哪种中间格式。
   - 小音频是否可 inlineData base64。
   - 大音频是否需要 GCS `fileData.fileUri`。
   - `generationConfig.audioTimestamp=true` 应如何接入。
   - 输出如何约束为带时间戳的 JSON/SRT/VTT。
5. 如果用 Cloud Speech-to-Text V2，如何处理：
   - `speech.googleapis.com` 启用检测。
   - `google-cloud-speech` 依赖。
   - ADC/project/location。
   - short audio synchronous vs long audio batch。
   - `chirp_3`/`chirp_2` 模型选择。
   - 自动语言检测、中文/英文/混合字幕。
6. VideoSum 数据流该如何改：
   - `vcsum extract` 或新增 `vcsum transcribe` 的 CLI 设计。
   - 每个 run 生成 `audio.wav` 或 `audio.mp3`。
   - 全片转写后按 segment 时间范围切分 transcript。
   - 每个 segment 生成 `transcript.txt`。
   - `segment_input.md` 和 `metadata.json` 加入 transcript 引用。
   - 缓存 hash 如何包括 audio/transcript/model/prompt。
7. 安全和隐私边界：
   - 音频会上传到 Google/Vertex/GCS/Codex 哪些链路。
   - 默认是否应要求显式 `--asr vertex-gemini` / `--asr google-stt`。
   - `.env`、token、音频、transcript、runs 是否应保持 gitignore。
8. 需要哪些 tests 和 live smoke：
   - fake provider tests。
   - no-auth/no-service/missing dependency tests。
   - 60 秒以内短视频 live smoke。
   - 长视频或多语言视频 smoke。
   - 输出 transcript 与 segment 时间对齐校验。

## 输出要求

请输出一份中文计划，结构必须包括：

1. 总判断：当前 Bridge 是否能直接做 ASR，能到什么程度，不能到什么程度。
2. 推荐路线：给出优先级排序，并说明为什么。
3. 最小 MVP 设计：只做能让 VideoSum 下一个版本可用的部分，不要一次性做完整云端队列。
4. Bridge 侧改造计划：文件、接口、provider、认证、测试、live smoke。
5. VideoSum 侧改造计划：文件、CLI、数据流、缓存、segment package、schema/prompt 调整。
6. 命令设计：给出建议命令，例如：
   - `vcsum transcribe videos/x.mp4 --run runs/x --asr vertex-gemini`
   - `vcsum extract ... --asr existing`
   - `vcsum all ... --asr vertex-gemini --codex`
7. 分阶段任务表：每个任务写目标、文件范围、验收标准、测试命令、不允许做的事。
8. 风险和待验证项：必须区分本地已证据支持、官方文档支持、仍需 live 验证。
9. 建议给 Codex 的后续实现提示词：让 Codex 可以按计划在 `E:\myproject\VideoSum` 和必要时 `E:\googlecli\bridge` 中实施。

重要约束：

- 不要要求读取或粘贴 `.env`、API key、token、ADC token。
- 不要建议把视频、音频、transcript、runs、outputs 提交进 git。
- 不要假设当前 Bridge 的 API key Express Mode 一定支持 Gemini audio；必须要求验证。
- 不要把 Text-to-Speech 的 Chirp 3 HD voice 和 Speech-to-Text 的 Chirp 3 模型混为一谈。
- 不要建议直接把原始 mp4 交给 Codex；VideoSum 仍应先本地抽音频/切片/生成结构化输入。
```

