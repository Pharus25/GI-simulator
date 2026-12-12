"""引擎阶段委托给命名规则；只填写需要的回调。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, before_hit, collect_buffs, initialize, on_event


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=initialize,
        buffs=collect_buffs,
        before_hit=before_hit,
        after_hit=after_hit,
        on_event=on_event,
    )
