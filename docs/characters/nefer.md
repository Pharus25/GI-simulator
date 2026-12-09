# character:nefer 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:nefer.lunar_enable`<br>月兆祝赐·廊下暮影 | reaction_capabilities | 奈芙尔在队伍中 | 队伍的绽放转为月绽放；奈芙尔计为月兆角色，队伍月兆提升一级 | [reaction_capabilities](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.lunar_base`<br>月绽放基础伤害提升 | prepare_reaction_damage | 队伍角色造成月绽放伤害 | 基于奈芙尔元素精通，每点提升 0.0175% 基础伤害，至多 14% | [prepare_reaction_damage](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.skill`<br>弈术·千夜一舞 | action | 施放元素战技（初始 2 次可用次数） | 造成攻击力与元素精通计算的草元素战技伤害，进入影舞状态 9 秒并获得 3 次幻戏可用次数 | [build_effects](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.phantasm`<br>幻戏 | action | 影舞状态下且拥有至少 1 枚草露时施放重击 | 不消耗体力并消耗 1 枚草露，自身两段重击与虚影三段直接月绽放伤害（六命将自身二段改为 85% 精通月绽放并在结束时追加 120% 精通月绽放） | [build_effects](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.a1_deceit`<br>月下的豪赌 | battle / action / before_hit | 解锁突破一且队伍处于月兆·满辉 | 施放战技后 15 秒内将草原核转为诳言之核；重击或幻戏吸收诳言之核获得伪秘之帷（每层使幻戏伤害 +8%，上限 3 层/二命 5 层），叠至上限或刷新时精通 +100（二命 +200），持续 8 秒 | [gain_veil](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.a4_dew`<br>尘沙的女儿 | battle / on_event | 解锁突破二、影舞状态且队伍触发月绽放后 5 秒内处于蛇行状态 | 蛇行额外提供草露，精通超过 500 的部分每 100 点使该速率提升 10%，至多 +50% | [battle_adapter](../../src/gi_simulator/skills/nefer/battle.py) |
| `character:nefer.burst`<br>圣约·真眸幻戏 | action / before_hit | 施放元素爆发 | 消耗全部伪秘之帷，每层提升本次元素爆发造成的伤害，造成两段攻击力与元素精通计算的草元素爆发伤害 | [build_effects](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.c1`<br>谋篇乃成败之始 | before_hit | 解锁一命 | 幻戏造成的月绽放反应伤害基础伤害提升 60% 元素精通，并受伪秘之帷加成 | [apply_hit_modifiers](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.c2`<br>明察为筹算之先 | action / before_hit | 解锁二命且突破一可用 | 伪秘之帷持续时间延长 5 秒、上限升至 5 层（至多使幻戏造成 140% 伤害）、叠至 5 层精通改为 +200；施放战技立刻获得 2 层 | [gain_veil](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.c4`<br>眩惑入谜局之网 | action / verdant_dew_speed | 解锁四命且处于影舞状态 | 场上影舞中获取草露速度 +25%；附近敌人草元素抗性降低 20%，离开影舞 4.5 秒后移除 | [verdant_dew_speed](../../src/gi_simulator/skills/nefer/mechanics.py) |
| `character:nefer.c6`<br>决胜于逆转之时 | action / prepare_reaction_damage | 解锁六命 | 幻戏自身二段改为 85% 精通月绽放并结束时追加 120% 精通月绽放；月兆·满辉时奈芙尔的月绽放伤害擢升 15% | [prepare_reaction_damage](../../src/gi_simulator/skills/nefer/mechanics.py) |
