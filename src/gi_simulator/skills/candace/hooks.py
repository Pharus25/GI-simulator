"""坎蒂丝：引擎阶段委托给命名规则。"""
from . import mechanics

# 水元素附魔优先级最高：先于班尼特六命火附魔（5）、重云冰附魔（6）与角色自身可覆盖的附魔（8 起），
# 仅低于不可覆盖的自身附魔（1）。
HOOK_ORDER = {"before_hit": 3}


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks

    return CharacterHooks(order=HOOK_ORDER, initialize=mechanics.initialize_state,
                          before_hit=mechanics.before_hit, after_hit=mechanics.after_hit)
