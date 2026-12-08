"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def after_direct_hit(request, resolution, context, effects, health_events):
    return mechanics.after_direct_hit(request, resolution, context, effects, health_events)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        before_hit=before_hit,
        after_direct_hit=after_direct_hit,
        reaction_capabilities=mechanics.reaction_capabilities,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
        on_reaction_state=mechanics.reaction_state,
    )
