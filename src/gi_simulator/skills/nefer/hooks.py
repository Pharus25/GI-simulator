"""引擎阶段委托给命名规则；条件与效果由规则自身记录。"""
from . import mechanics

HOOK_ORDER = {'before_hit': 50}


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        order=HOOK_ORDER,
        initialize=initialize,
        before_hit=before_hit,
        reaction_capabilities=mechanics.reaction_capabilities,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        verdant_dew_speed=mechanics.verdant_dew_speed,
    )
