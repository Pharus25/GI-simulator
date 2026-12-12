"""卡维：引擎阶段委托给命名规则。"""
from . import mechanics

# 繁绘隅穹的草元素附魔无法被附魔覆盖：先于所有附魔结算（与其他不可覆盖的自身附魔同级）。
HOOK_ORDER = {"before_hit": 1}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(order=HOOK_ORDER, initialize=mechanics.initialize_state, buffs=mechanics.collect_buffs,
                          before_hit=mechanics.before_hit, after_hit=mechanics.after_hit,
                          prepare_reaction_damage=mechanics.prepare_reaction_damage,
                          on_reaction_damage=mechanics.on_reaction_damage)
