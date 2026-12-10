# DELEGATION.md

Claude Code 把任务派给 agy CLI（`~/.local/bin/agy`）时的流程：Claude 负责计划和验收，agy 负责执行。执行方要遵守的规则写在 [AGENTS.md](AGENTS.md)，agy 会自动读取。

## 什么时候派发

- 适合派发：边界清楚的实现任务，例如照 EXTENDING.md 的套路新增武器、圣遗物、机制简单的角色，或补测试；也适合独立核对，例如对照 gcsim 查数值、ICD、帧数，或审一遍已有实现。
- 不派发：需要改引擎核心（`battle/`、`models/` 等多个模块联动）的设计性工作、困难排查、只需几次工具调用就能完成的小事。这些由 Claude 自己做。
- 多个任务互不相干时可以并行派发；会改同一批文件的任务要排队。

## 模型

模型名自带思考强度，不再单独传 `--effort`。

| 用途 | 模型 |
|---|---|
| 实现任务（默认） | `gemini-4-hydrogen-medium`；效果不好再用 `gemini-4-hydrogen-high`；小任务可用 `claude-sonnet-5-5-medium` |
| 独立核对、第二意见 | `gemini-4-hydrogen-medium`；效果不好再用 `gemini-4-hydrogen-high` |

- 不用 xhigh 档，也不用 Orchestrator 系列（规划由 Claude 负责）。
- 实测（2026-12-04，赛诺）：agy 里 Claude 模型的额度很小，`claude-sonnet-5-5-high` 只生成了骨架，就耗尽了 5 小时窗口，还用掉了一半的周额度；`gemini-4-hydrogen-medium` 完成整个角色外加一轮返工，只用了约 2% 的 Gemini 周额度，质量也能通过验收。所以完整角色这类大任务默认用 `gemini-4-hydrogen-medium`，Claude 模型只留给小任务。
- Gemini 和 Claude/GPT 是两个独立的额度池，派发前可以用 `~/.local/bin/agy usage` 看剩余。Gemini 额度紧张时，核对任务改用 Claude 模型，并在汇报里告诉用户。

## 流程

用 [scripts/agy_task.sh](scripts/agy_task.sh) 完成各步：

1. **计划**：先读相关代码和文档，把需求拆成小任务。每个任务写一份说明文件，放在 scratchpad 里，不放进仓库。
2. **建 worktree**：`scripts/agy_task.sh new <任务名>`，在 `../GI-simulator-agy-<任务名>` 建立分支 `agy/<任务名>`，并链接 gitignore 的 `assets/`、`.cache/`。
   - worktree 从当前已提交的 HEAD 建出，主目录里没提交的改动不会带过去。任务依赖这些改动时，先和用户确认如何处理。
3. **派发**：`scripts/agy_task.sh run <任务名> <说明文件> [模型]`。
   - 耗时长，用 Bash 的后台模式运行，结束时会自动通知，不要轮询。
   - 输出是 JSON，记下其中的 `conversation_id`，返工时要用。
   - 如果出现 `denied_actions`，说明它尝试了放行列表以外的命令。查看它想做什么，必要时由 Claude 代为执行。
4. **验收**：见下节。不合格时，把具体问题写进新的说明文件，用 `scripts/agy_task.sh resume <任务名> <conversation_id> <说明文件>` 续上原对话返工。同一任务返工两次仍不合格，就由 Claude 接手完成，或者换更高档的模型，并在汇报里告诉用户。
5. **合并**：验收通过后，在 worktree 里提交到 `agy/<任务名>`，提交信息按仓库惯例写；再在主目录 `git cherry-pick` 到当前分支。最后 `scripts/agy_task.sh clean <任务名>`。不 push。

### 权限

agy 以 `--mode accept-edits` 运行，可以改 worktree 里的文件。headless 模式无法弹窗确认，所以命令只放行脚本里 `ALLOWED` 列出的几类：py312 的 python（跑 pytest、`scripts/`、`examples/`），常用只读命令（pwd、ls、cat、grep、sed 等），以及只读的 git 子命令。`find` 不放行，因为它能 `-exec`、`-delete`。组合命令按每一段分别匹配，每段都必须在列表里。gcsim 目录通过 `--add-dir ../gcsim` 加入，供它查阅。

命令被拒绝时，agy 会直接结束本轮。脚本发现 `denied_actions` 时会自动续上原对话，提示它换一种做法，最多重试 5 次；每次重试都在 stderr 打一行提示。确实需要放行新命令时，改 `ALLOWED`，并同步 AGENTS.md 里的列表。

- **AGENTS.md 必须先提交**：worktree 从 HEAD 建出，AGENTS.md 有未提交的修改时，agy 读到的是旧版本。

不使用 `--dangerously-skip-permissions`，除非用户明确同意。

### 任务说明要写清

- 目标，以及要遵循的文档章节（如 EXTENDING.md 第几节）；
- 允许修改的文件清单；
- 数值和机制的来源：本地数据的位置，或 gcsim 的具体文件；
- 完成标准：要通过的测试、要跑的 examples 脚本和预期输出；
- 提醒它用绝对路径 `/Users/zhuze/miniconda3/envs/py312/bin/python` 运行 Python（放行规则按这个路径匹配），并按 AGENTS.md 的格式汇报。

## 验收清单

不能只看 agy 的汇报，要逐项检查：

- `git -C <worktree> diff` 和 `git -C <worktree> status`：确认只改了说明里允许的文件，没有无关改动，没有调试残留。
- 在 worktree 里跑全量测试：`~/miniconda3/envs/py312/bin/python -m pytest -q`。
- 在 worktree 里跑对应的 examples：`PYTHONPATH=src ~/miniconda3/envs/py312/bin/python -m examples.<名字>`；不加 `PYTHONPATH` 会导入主仓库的代码。
- 按 EXTENDING.md 等文档的约定检查实现方式；抽查关键数值是否与本地数据或 gcsim 一致；查不到而使用默认值的地方要有注释。
- 需要时更新 GCSIM.md 的对照记录、TODO.md 的勾选。这两件事由 Claude 在合并时完成，不交给 agy。
- 告诉用户时，说清楚哪些是 agy 做的、验收发现并修正了什么、还有什么没有验证。
