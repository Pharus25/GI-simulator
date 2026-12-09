"""米提亚引擎 Hook 入口：委托给 mechanics。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        before_hit=before_hit,
        reaction_capabilities=mechanics.reaction_capabilities,
        prepare_reaction_damage=mechanics.prepare_reaction_damage,
    )
