# artifact:echoesofanoffering 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `artifact:echoesofanoffering.static_2pc`<br>2件套常驻属性 | collect | 至少装备2件 | 攻击力 +18% | [artifact_buffs](../../src/gi_simulator/equipment/artifacts/stats.py) |
| `artifact:echoesofanoffering.roll`<br>幽谷祝祀判定 | hit | 至少装备4件，装备者在场时自己的普通攻击命中，不在幽谷祝祀 0.05 秒内且 0.2 秒判定间隔就绪 | 按当前概率判定：成功则本次命中追加伤害并开启 0.05 秒窗口，概率恢复 36%；失败则概率 +20%；两种结果都开始 0.2 秒间隔 | [echoes_hit](../../src/gi_simulator/equipment/artifacts/echoesofanoffering/mechanics.py) |
| `artifact:echoesofanoffering.damage`<br>幽谷祝祀追加伤害 | hit | 判定成功的这次命中，以及 0.05 秒窗口内装备者的其他普通攻击命中（不再判定） | 追加攻击力 70% 的基础伤害（按命中时的攻击力，gcsim 同） | [echoes_hit](../../src/gi_simulator/equipment/artifacts/echoesofanoffering/mechanics.py) |
