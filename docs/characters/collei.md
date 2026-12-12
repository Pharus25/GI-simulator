# character:collei 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:collei.aimed_shot`<br>瞄准射击 | build_effects / battle_adapter | 进行未蓄力（hold=0）或满蓄力（hold=1）瞄准射击 | 未蓄力造成物理重击伤害；满蓄力造成 1U 草元素无 ICD 重击伤害，出手帧锁面板 | [build_effects](../../src/gi_simulator/skills/collei/mechanics.py) |
| `character:collei.skill`<br>拂花偈叶 | build_effects / battle_adapter | 施放元素战技投掷飞叶轮 | 第 34、138 帧两段 1U 草元素无 ICD 战技伤害（均在第 20 帧锁面板），切人或取消后仍命中；首次命中产生 3 个草微粒 | [build_effects](../../src/gi_simulator/skills/collei/mechanics.py) |
| `character:collei.a1`<br>飞叶迴斜（突破一） | battle_adapter / on_event | 解锁突破一，飞叶轮掷出至返回前（第 20～157 帧）队伍触发燃烧/原激化/超激化/蔓激化/绽放/超绽放/烈绽放/月绽放 | 第 157 帧返回时快照并赋予「新叶」状态 3 秒，第 86、175 帧造成 40% 攻击力草元素战技伤害（独立标准 ICD）；再次产生时旧效果失效（单目标模型默认在身边可命中） | [battle_adapter](../../src/gi_simulator/skills/collei/battle.py) |
| `character:collei.burst`<br>猫猫秘宝 | build_effects / battle_adapter | 施放元素爆发，第 7 帧消耗 60 能量 | 第 25 帧造成爆发伤害并展开柯里安巴领域（沿用 gcsim 378 帧使无延长时 12 跳），第 68 帧起每 30 帧造成跃动伤害（第 25 帧锁面板），爆发与跃动共用 3 秒仅首击附着组 | [battle_adapter](../../src/gi_simulator/skills/collei/battle.py) |
| `character:collei.a4`<br>徐如旷林（突破四） | battle_adapter / on_event | 解锁突破四，领域每 30 帧给场上角色施加 60 帧标记；持有标记的角色触发上述指定反应 | 领域持续时间延长 1 秒，每次猫猫秘宝至多延长 3 次（本地描述每次爆发独立计数；gcsim 未清零） | [battle_adapter](../../src/gi_simulator/skills/collei/battle.py) |
| `character:collei.c1`<br>巡护深林（一命） | buffs | 解锁一命且柯莱处于队伍后台 | 元素充能效率提升 20%，切上场时立即失去 | [collect_buffs](../../src/gi_simulator/skills/collei/hooks.py) |
| `character:collei.c2`<br>漫行山薮（二命） | battle_adapter / on_event | 解锁二命与突破一，飞叶轮返回时必定赋予新叶；从施放战技（第 0 帧）至新叶结束前队伍触发指定反应 | 使本次新叶持续时间延长 3 秒（至多一次；返回前已触发则赋予时直接持续 6 秒） | [battle_adapter](../../src/gi_simulator/skills/collei/battle.py) |
| `character:collei.c4`<br>骞林馈遗（四命） | build_effects | 解锁四命并施放元素爆发 | 除柯莱外全队角色元素精通提升 60 点，持续 12 秒 | [build_effects](../../src/gi_simulator/skills/collei/mechanics.py) |
| `character:collei.c6`<br>坠镞为林（六命） | battle_adapter / resolved | 解锁六命且飞叶轮首次命中敌人 | 命中时快照，22 帧后造成 200% 攻击力草元素伤害（无 ICD，不属于任何天赋伤害类型），每次战技至多一次 | [battle_adapter](../../src/gi_simulator/skills/collei/battle.py) |
