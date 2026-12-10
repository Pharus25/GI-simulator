"""引擎阶段委托给命名规则；只填写需要的回调。"""

# 冰驰的冰元素转化须早于读取元素的命中前修正（如申鹤冰翎 45、爱可菲二命 40）执行。
HOOK_ORDER = {'before_hit': 1}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    from .mechanics import after_hit, before_hit, collect_buffs, initialize_state
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize_state,
        buffs=collect_buffs,
        before_hit=before_hit,
        after_hit=after_hit,
    )
