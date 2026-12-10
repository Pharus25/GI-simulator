"""和璞鸢：层数到期与叠层间隔恢复。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, STACKS_KEY
from .mechanics import expire_in_place


def battle_adapter():
    def expire_state(ctx, window_key, target):
        if window_key not in (STACKS_KEY, ICD_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(expire_state=expire_state)
