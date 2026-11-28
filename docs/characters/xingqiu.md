# character:xingqiu 机制

此文件由 `python scripts/generate_mechanism_docs.py` 从各模块的 `definition.py` 生成。修改规则说明后请重新生成；`--check` 可检查是否同步。

条件与结果列用于阅读，实际执行以链接的函数为准。运行轨迹使用相同的机制标识。

| 机制标识 / 名称 | 阶段 | 条件 | 效果 | 实现 |
| --- | --- | --- | --- | --- |
| `character:xingqiu.rain_screen`<br>雨帘剑 | action | 施放元素战技，或施放元素爆发 | 生成最大数量的雨帘剑（一命多一柄）；之后的施放重新设定持续时间 | [summon_rain_swords](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.orbital`<br>雨帘剑环绕 | battle | 按帧战斗中施放元素战技或元素爆发，环绕持续期间（战技十五秒，爆发为虹剑势时长） | 每 135 帧对敌人造成一次 0 伤害的 1U 水元素命中，不受附着冷却限制，可触发命中类效果（gcsim）；首次在战技后 44 帧或爆发后 19 帧 | [start_orbital](../../src/gi_simulator/skills/xingqiu/battle.py) |
| `character:xingqiu.rain_sword_shatter`<br>雨帘剑破碎 | finalize_action | 当前场上角色本次动作受到伤害且有雨帘剑 | 按技能减伤比例与水伤加成换算的额外减伤（至多百分之二十四）降低受到的伤害；虹剑势期间数量维持不变，否则破碎一柄 | [shatter_rain_sword](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.a1_heal`<br>生水要诀 | action | 突破一，雨帘剑受击破碎或持续时间结束（每柄一次） | 基于行秋生命值上限的百分之六治疗当前场上角色 | [build_effects](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.rain_screen_expire`<br>雨帘剑到期 | expiry | 雨帘剑持续时间结束 | 移除剩余雨帘剑，按剩余柄数安排突破一治疗 | [expire_xingqiu](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.a4_hydro`<br>虚实工笔 | buffs | 突破四 | 行秋水元素伤害加成提高百分之二十 | [collect_buffs](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.burst_stance`<br>虹剑势 | action | 施放元素爆发 | 十五秒内当前场上角色普通攻击时召唤剑雨（每秒一次）；二命延长三秒 | [start_stance](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.sword_rain`<br>剑雨 | action | 虹剑势期间，调用方确认或按帧战斗中场上角色开始普通攻击（持续普攻时每 60 帧再触发） | 按 2、3 柄交替（六命 2、3、5 循环）造成水元素爆发伤害，等级取施放时的爆发等级 | [build_effects](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.c2_shred`<br>天青现虹 | after_hit | 二命，剑雨命中 | 敌人水元素抗性降低百分之十五，持续四秒 | [after_own_hit](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.c4_skill`<br>孤舟斩蛟 | before_hit | 四命，虹剑势期间元素战技命中 | 元素战技伤害提升百分之五十 | [apply_c4](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.c6_energy`<br>万文集此 | after_hit | 六命，五柄剑雨的首次命中 | 为行秋恢复三点元素能量 | [after_own_hit](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.stance_expire`<br>虹剑势结束 | expiry | 持续时间结束 | 停止剑雨 | [expire_xingqiu](../../src/gi_simulator/skills/xingqiu/mechanics.py) |
| `character:xingqiu.talent_levels`<br>命座与队伍天赋等级 | talent_bonus | 输入为基础等级；达到对应命座，或元素战技受队伍天赋加成 | 爆发在3命提升三级；战技在5命提升三级；总等级封顶十五，最终等级不重复升级 | [talent_level](../../src/gi_simulator/skills/xingqiu/definition.py) |
