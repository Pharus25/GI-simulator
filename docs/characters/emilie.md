# character:emilie 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:emilie.skill`<br>撷萃调香：创造柔灯之匣 | build_effects | 施放元素战技（第 16 帧创造）；三阶存在期间只刷新品阶回落计时，不创造新的柔灯之匣 | 造成草元素范围伤害；创造一阶柔灯之匣，香韵清零，持续 22 秒 | [spawn_case](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.spiritbreath`<br>始基力：灵息之刺 | sample_cast | 施放元素战技创造柔灯之匣时，距上次灵息之刺 10 秒以上 | 施放后 62 帧降下灵息之刺，造成芒性草元素伤害（视为元素战技伤害） | [battle_adapter](../../src/gi_simulator/skills/emilie/battle.py) |
| `character:emilie.case_attack`<br>柔灯之匣：纯露芳息 | battle_adapter | 柔灯之匣一阶 / 二阶存在期间，每 1.5 秒 | 一阶发射一枚、二阶发射两枚纯露芳息（视为元素战技伤害）；命中时产生 1 个草元素微粒（2.5 秒一次） | [battle_adapter](../../src/gi_simulator/skills/emilie/battle.py) |
| `character:emilie.scent`<br>柔灯之匣：香韵 | battle_adapter | 每 0.5 秒检查：敌人处于燃烧状态且距上次产生超过 2 秒 | 产生一枚香韵，并重置 8 秒的品阶回落计时 | [generate_scent](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.collect`<br>柔灯之匣：萃集香韵与品阶 | battle_adapter | 每 0.5 秒及每次攻击时；萃集到两枚香韵 | 一阶提升为二阶；8 秒内未产生香韵时二阶回到一阶并清空香韵 | [collect_scents](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.burst`<br>香氛演绎：柔灯之匣·三阶 | build_effects | 施放元素爆发（第 96 帧创造三阶） | 收存现有柔灯之匣，三阶持续 2.8 秒，每 0.3 秒降下香露（视为元素爆发伤害；同一敌人 0.7 秒内只被选定一次，否则降在随机位置）；施放后 306 帧放回收存的柔灯之匣（无则一阶），持续时间重置 | [open_burst_case](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.a1`<br>余薰 | battle_adapter | 已解锁突破一，二阶柔灯之匣萃集两枚香韵 | 消耗两枚香韵，18 帧后清露香氛造成攻击力 600% 的草元素伤害（不视为元素战技伤害） | [collect_scents](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.a4`<br>精馏 | before_hit | 已解锁突破四；艾梅莉埃的攻击命中处于燃烧状态的敌人（按本次命中前的状态，gcsim 同） | 每 1000 点攻击力提升 15% 伤害，至多 36%（按命中时的攻击力） | [apply_hit_modifiers](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.c1`<br>淡香浸析 | before_hit / on_event | 一命；撷萃调香与清露香氛的伤害；队伍触发燃烧，或对燃烧状态的敌人造成草元素伤害（2.9 秒一次） | 撷萃调香与清露香氛造成的伤害提升 20%；额外产生一枚香韵 | [c1_scent](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.c2`<br>湖光顶调 | after_hit | 二命；撷萃调香（技能伤害、灵息之刺）、香氛演绎或清露香氛命中敌人（gcsim 不含一阶 / 二阶的纯露芳息） | 敌人草元素抗性降低 30%，持续 10 秒 | [after_hit](../../src/gi_simulator/skills/emilie/mechanics.py) |
| `character:emilie.c4`<br>柔灯心韵 | battle_adapter | 四命 | 三阶持续时间延长 2 秒，同一敌人被选定的间隔缩短为 0.4 秒 | [battle_adapter](../../src/gi_simulator/skills/emilie/battle.py) |
| `character:emilie.c6`<br>茉洁香迹：香迹留驻 | build_effects / after_hit | 六命；创造柔灯之匣或三阶时获得（12 秒一次），持续 5 秒，产生 4 枚香韵后提前结束 | 普通攻击与重击转为不能被附魔覆盖的草元素伤害，提升攻击力 300% 的伤害；施放时处于该状态的普通攻击 / 重击命中后产生一枚香韵 | [apply_trace](../../src/gi_simulator/skills/emilie/mechanics.py) |
