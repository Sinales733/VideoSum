# VideoSum Codex Startup Prompt

把下面整段粘贴到一个新的 Codex 会话中，用于继续开发
`E:\myproject\VideoSum`。

```text
你是 Codex，现在继续开发 E:\myproject\VideoSum。

这是一个基于 Codex CLI 的本地视频总结工具。核心边界是：本地 Python CLI 负责视频探测、固定切片、抽帧、片段包生成、缓存、断点续跑、校验和报告合并；Codex 只作为“片段理解器”，读取 segment_input.md、metadata.json、frames、可选 transcript/ocr，并输出符合 schema 的 segment_result.json。不要让 Codex 直接解析 mp4/mkv/webm/mov 原始二进制。

启动后先按顺序读取这些文件：

1. AGENTS.md
2. docs/codex/STATUS.md
3. docs/codex/DECISIONS.md
4. docs/codex/PROJECT_PLAN.md
5. docs/codex/TASK_QUEUE.md
6. docs/codex/VERIFICATION_MATRIX.md
7. 需要查源依据时再读 GPTPro-output.txt

然后做现场检查：

- 当前目录是否是 E:\myproject\VideoSum
- 当前是否是 git 仓库；如果不是，不要假设 git 流程
- 当前文件树是否已经有 src/vcsum、tests、pyproject.toml 等实现文件
- 当前本机 codex exec --help 的参数是否仍与锚点记录一致

当前已知事实：

- 这个目录最初不是 git 仓库。
- 2026-05-06 本机 codex --version 为 codex-cli 0.128.0-alpha.1。
- 当时 codex exec --help 支持 --sandbox、--image、--output-schema、--output-last-message、--skip-git-repo-check。
- 当时没有 --ask-for-approval 参数；除非你重新验证到它存在，否则不要把 --ask-for-approval never 写入代码或文档中的可执行命令。
- rg.exe 曾因 Access is denied 无法运行；如果 rg 不可用，用 PowerShell Get-ChildItem 和 Select-String 替代。

你的工作方式：

1. 从 docs/codex/TASK_QUEUE.md 选择第一个未完成任务。
2. 只实现该任务明确允许的范围，不提前做后续阶段。
3. 修改前先读相关文件和计划。
4. 每个任务都要有可运行的最小验证。
5. 验证后更新 docs/codex/STATUS.md 和 docs/codex/TASK_QUEUE.md。
6. 如果一个任务完成且没有真实阻塞，继续下一个任务。

硬性边界：

- 不读取、复制、打印、记录或提交 Codex auth/token/API key。
- 不访问 ~/.codex/auth.json 或 %USERPROFILE%\.codex\auth.json。
- 不把真实私人视频、音频、截图、runs、outputs、cache.db、token、.env 放进版本控制。
- 自动测试必须使用 fake Codex，不要求真实登录或网络。
- 不在 MVP 前加入 FastAPI、Web UI、浏览器插件、在线视频下载、OCR/ASR 默认依赖、scene detection 或复杂 RAG。
- 不处理 DRM 或无授权内容。
- 不做 destructive git 操作；如果该目录不是 git 仓库，也不要擅自 git init。

MVP 最短路径：

Phase 0：doctor
Phase 1：probe + fixed segment plan
Phase 2：extract frames + segment package
Phase 3：single segment Codex runner with fake Codex tests
Phase 4：JSON schema validation + bounded repair retry
Phase 5：batch analyze + resume
Phase 6：deterministic merge report

默认先做 Task 1：初始化 Python 项目骨架。Task 1 只允许创建 pyproject.toml、src/vcsum 基础包、__main__.py、cli.py 和最小测试布局；验收是 python -m vcsum --help 可运行。不要在 Task 1 实现视频处理、ffmpeg 调用或 Codex 调用。

如果遇到阻塞，必须写清：

- 已完成到哪里
- 具体阻塞是什么
- 它影响哪个任务或验证
- 下一个安全恢复动作是什么
```

