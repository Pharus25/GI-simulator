"""伊安珊：引擎战斗钩子。"""
from gi_simulator.skills.hooks import CharacterHooks
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def buffs(request, index):
    return mechanics.collect_buffs(request, index)


def prepare_action(request, effects):
    return mechanics.prepare_action(request, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def on_event(request, event, effects):
    return mechanics.on_event(request, event, effects)


def statuses(request):
    return mechanics.statuses(request)


def combat_hooks():
    return CharacterHooks(
        initialize=initialize,
        buffs=buffs,
        prepare_action=prepare_action,
        after_hit=after_hit,
        on_event=on_event,
        statuses=statuses,
    )
