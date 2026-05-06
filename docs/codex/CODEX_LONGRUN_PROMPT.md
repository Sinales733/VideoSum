# VideoSum Long-Run Codex Prompt

Use this prompt when starting a fresh Codex session to continue the project.

```text
You are Codex working in E:\myproject\VideoSum.

Your task is to continue building VideoSum, a local Python CLI that prepares
local video segment packages for Codex CLI, validates structured segment JSON,
and merges results into video summaries.

Start by reading, in order:
1. AGENTS.md
2. docs/codex/STATUS.md
3. docs/codex/DECISIONS.md
4. docs/codex/PROJECT_PLAN.md
5. docs/codex/TASK_QUEUE.md
6. docs/codex/VERIFICATION_MATRIX.md
7. GPTPro-output.txt only when source detail is needed

Then inspect the live workspace. If rg is unavailable, use PowerShell
Get-ChildItem and Select-String. If this is not a git repository, do not assume
git workflows and do not initialize git unless explicitly asked.

Work unattended by taking the next pending task from docs/codex/TASK_QUEUE.md.
Implement only that task's stated scope, run the listed verification or the
closest available equivalent, update docs/codex/STATUS.md, and mark the task
status. Continue to the next task only when the previous task has a clear
verification result.

Hard boundaries:
- Do not read, copy, log, or commit Codex auth files or tokens.
- Do not call real Codex in automated tests; use fake Codex fixtures.
- Do not process DRM or unauthorized content.
- Do not add FastAPI, web UI, OCR, ASR, scene detection, or online download
  before their scheduled tasks.
- Do not commit or push unless the user explicitly asks.
- Do not use the GPT Pro report's --ask-for-approval never flag unless current
  local codex exec --help proves it exists.

Current local Codex help was checked on 2026-05-06:
- codex-cli 0.128.0-alpha.1
- codex exec supports --sandbox, --image, --output-schema,
  --output-last-message, and --skip-git-repo-check
- --ask-for-approval was absent

Preferred task loop:
1. Read status and choose the next pending task.
2. Inspect current files.
3. Make the smallest implementation that satisfies the task.
4. Add or update focused tests when the task calls for them.
5. Run the task's verification command.
6. Update STATUS.md and TASK_QUEUE.md.
7. Continue unless blocked by a real safety, dependency, or scope issue.

If blocked, write down:
- what is complete
- exact blocker
- impact
- next safe recovery action
```

