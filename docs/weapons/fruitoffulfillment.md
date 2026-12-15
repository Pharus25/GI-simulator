# weapon:fruitoffulfillment 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `weapon:fruitoffulfillment.stacks`<br>圆满之相 | collect / event | 装备者触发任意元素反应后（后台也能触发；含超绽放/烈绽放，不含燃烧持续），且不在 0.3 秒（18 帧）间隔内 | 获得 1 层「盈缺」（至多 5 层）：每层元素精通 +24～36、攻击力 -5%（普通属性，非 Extra），并刷新 6 秒（360 帧）失层计时 | [on_reaction](../../src/gi_simulator/equipment/weapons/fruit_of_fulfillment/mechanics.py) |
| `weapon:fruitoffulfillment.expiry`<br>逐层消退 | expiry | 自最后一次获得层数起每经过 6 秒（360 帧）未再获得层数 | 失去 1 层「盈缺」，若仍有剩余层数则继续每 6 秒失去 1 层直到 0 层 | [expire_fruit_of_fulfillment](../../src/gi_simulator/equipment/weapons/fruit_of_fulfillment/mechanics.py) |
