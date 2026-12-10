"""引擎阶段委托给凯亚命名规则；条件与效果由规则自身记录。"""
from . import mechanics


def initialize(request):
    return mechanics.initialize_state(request)


def before_hit(request, resolution, context, effects):
    return mechanics.before_hit(request, resolution, context, effects)


def after_hit(request, resolution, context, effects, health_events):
    return mechanics.after_hit(request, resolution, context, effects, health_events)


def on_health_events(request, events, effects):
    return mechanics.on_health_events(request, events, effects)


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks(
        initialize=initialize,
        before_hit=before_hit,
        after_hit=after_hit,
        on_health_events=on_health_events,
    )
