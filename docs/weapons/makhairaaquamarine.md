# weapon:makhairaaquamarine 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:makhairaaquamarine.atk_buff`<br>沙上楼阁 | battle | 战斗开始时立即生效，此后每 10 秒生效一次（装备者任务，切人与后台均生效） | 按装备者此刻不含额外加成（NonExtraStat）的元素精通的 24%/30%/36%/42%/48% 提升装备者攻击力（Extra 类固定攻击力加成），并为队伍中其他角色提升该数值的 30%，持续 12 秒；多把同名武器可叠加 | [apply_aquamarine_effects](../../src/gi_simulator/equipment/weapons/makhaira_aquamarine/mechanics.py) |
