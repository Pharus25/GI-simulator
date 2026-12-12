"""夏洛蒂的引擎 Hook 委托。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import a4_buffs, apply_c2_after_hit, apply_c4_after_hit, apply_c4_before_hit, apply_mark_after_hit, initialize_state


def collect_buffs(request, index):
    return a4_buffs(request, index)


def before_hit(request, resolution, context, effects):
    apply_c4_before_hit(request, resolution)


def after_hit(request, resolution, context, effects, health_events):
    apply_mark_after_hit(request, context, effects)
    apply_c2_after_hit(request, context, effects)
    apply_c4_after_hit(request, context, effects)


def combat_hooks():
    return CharacterHooks(
        initialize=initialize_state,
        buffs=collect_buffs,
        before_hit=before_hit,
        after_hit=after_hit,
    )
