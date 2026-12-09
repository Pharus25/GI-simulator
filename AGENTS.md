# AGENTS.md

本文件是所有在本仓库工作的 agent（Claude Code、agy 等）共用的项目规则。

## 通用规则

- 回复与说明使用中文。
- 新增或修改角色、武器、圣遗物前，先读 [EXTENDING.md](EXTENDING.md)；战斗配置读 [BATTLE.md](BATTLE.md)，附着与反应读 [REACTIONS.md](REACTIONS.md)，与 gcsim 对照读 [GCSIM.md](GCSIM.md)（对照结果也记在这里）。
- 本地 genshin-db 数据找不到的机制，先参考同级目录的 gcsim 模拟器（`../gcsim`）；附着、ICD、产球再查 [ellen.wiki](https://ellen.wiki/#/characters)（与 gcsim 冲突时以 gcsim 为准）；技能描述里超链接的「规则术语」（资源上限、持续时间、消耗规则等，本地数据没有）查 [nanoka.cc](https://gi.nanoka.cc/character)；最后联网参考 KQM Library 等网站。上游已有的数值以本地数据为准；查到的数值直接使用，不需要记录出处或单独补测试；查不到就在代码里注释说明并使用默认值（细则见 EXTENDING.md 第 3 节）。
- 系统自带的 `python` 版本过低，运行测试和脚本请用 `~/miniconda3/envs/py312/bin/python`，例如 `~/miniconda3/envs/py312/bin/python -m pytest -q`。

## 被分派任务时（agy 等执行方）

由 Claude Code 计划和验收、你负责执行时，另外遵守：

- 只修改任务说明里列出的文件；确实需要改其他文件时，不要改，在汇报里说明原因。
- 不要 `git commit`、`git push`、切换分支或改 git 配置；提交由验收方负责。
- 不要改 `AGENTS.md`、`CLAUDE.md`、`DELEGATION.md`、`TODO.md`，除非任务明确要求。
- 不要为了让测试通过而修改或删除与任务无关的测试。
- 你可能在 git worktree 里工作，路径不是主仓库目录。运行 `examples/` 脚本时加 `PYTHONPATH=src`，否则会导入主仓库的代码：`PYTHONPATH=src ~/miniconda3/envs/py312/bin/python -m examples.<名字>`（pytest 已在 pyproject 里配置了 `pythonpath`，不需要加）。
- 非交互运行时只有部分命令被放行：
  - py312 的 python，请用绝对路径 `/Users/zhuze/miniconda3/envs/py312/bin/python`；
  - `pwd cd echo ls cat head tail wc grep rg sed sort uniq cut tr diff file stat which`；
  - 只读 git 命令：`status diff log show ls-files grep branch rev-parse`。

  组合命令（`;`、`&&`、`|`）里每一段都必须在列表中，否则整条被拒。`find` 不放行。找文件和读文件优先用你自带的工具。命令被拒绝时，不要停下，换一种做法继续，并在汇报里说明。
- 结束时按以下格式汇报：
  1. 改了哪些文件，各做了什么；
  2. 跑了哪些测试和脚本，结果如何（失败就贴输出）；
  3. 数值和机制的来源，以及查不到而使用默认值的地方；
  4. 不确定、没做完或需要验收方决定的点。
