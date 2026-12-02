# CLAUDE.md

- 回复与说明使用中文。

- 新增或修改角色、武器、圣遗物前，先读 [EXTENDING.md](EXTENDING.md)；战斗配置读 [BATTLE.md](BATTLE.md)，附着与反应读 [REACTIONS.md](REACTIONS.md)，与 gcsim 对照读 [GCSIM.md](GCSIM.md)（对照结果也记在这里）。
- 本地 genshin-db 数据找不到的机制，先参考同级目录的 gcsim 模拟器（`../gcsim`）；附着、ICD、产球再查 [ellen.wiki](https://ellen.wiki/#/characters)（与 gcsim 冲突时以 gcsim 为准）；最后联网参考 KQM Library 等网站。上游已有的数值以本地数据为准；查到的数值直接使用，不需要记录出处或单独补测试；查不到就在代码里注释说明并使用默认值（细则见 EXTENDING.md 第 3 节）。
- 系统自带的 `python` 版本过低，运行测试和脚本请用 `~/miniconda3/envs/py312/bin/python`，例如 `~/miniconda3/envs/py312/bin/python -m pytest -q`。
