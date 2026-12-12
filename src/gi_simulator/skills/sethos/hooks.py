"""赛索斯：引擎阶段委托给命名规则。"""
from . import mechanics

# 瞑弦矢的雷元素转化无法被附魔覆盖，且须早于按伤害类型判断的命中前修正。
HOOK_ORDER = {"before_hit": 1}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(order=HOOK_ORDER, initialize=mechanics.initialize_state, buffs=mechanics.collect_buffs,
                          before_hit=mechanics.before_hit, after_hit=mechanics.after_hit, on_event=mechanics.on_event)
