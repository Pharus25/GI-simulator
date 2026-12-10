"""安柏：战斗阶段 Hook。"""
from gi_simulator.skills.hooks import CharacterHooks
from .mechanics import after_hit, before_hit


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        before_hit=before_hit,
        after_hit=after_hit,
    )
