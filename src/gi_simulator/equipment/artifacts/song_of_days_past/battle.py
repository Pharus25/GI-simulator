"""渴盼到期转为彼时的浪潮（安排其十秒到期），彼时的浪潮到期移除。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import StateEvent
from .definition import YEARNING_KEY, WAVES_KEY, WAVES_DURATION
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (YEARNING_KEY, WAVES_KEY):
        return False
    if expire_in_place(ctx.equipment_state(), key):
        ctx.state_event(StateEvent(source_id=ctx.owner, key=WAVES_KEY, operation='refresh', duration=WAVES_DURATION))
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
