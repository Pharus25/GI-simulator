"""引擎阶段委托给命名角色规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def before_hit(request, resolution, context, effects):
    return mechanics.apply_hit_modifiers(request, resolution, context, effects)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(initialize=initialize, buffs=buffs, before_hit=before_hit, on_event=on_event,
                          reaction_capabilities=mechanics.reaction_capabilities,
                          prepare_reaction_damage=mechanics.prepare_reaction_damage,
                          on_reaction_damage=mechanics.on_reaction_damage,
                          reaction_extra_hit=mechanics.reaction_extra_hit)
