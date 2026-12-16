# weapon:halberd 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:halberd.proc`<br>沉重 | hit | 装备者的普通攻击命中敌人且不在 10 秒冷却中（与 gcsim 一致，不检查装备者是否在场、无概率；普攻附魔转元素后仍为普通攻击，不处理反应伤害；卡肉不延长冷却） | 触发当帧锁面板、1 帧后造成 160%/200%/240%/280%/320% 攻击力的物理伤害，并进入 10 秒冷却 | [trigger_proc](../../src/gi_simulator/equipment/weapons/halberd/mechanics.py) |
