"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics

HOOK_ORDER = {'before_hit': 40}

def prepare_action(request, effects):
    return mechanics.prepare_constellation_triggers(request, effects)

def initialize(request):
    return mechanics.initialize_state(request)

def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(order=HOOK_ORDER,
        before_hit=before_hit,
        initialize=initialize,
        prepare_action=prepare_action)
