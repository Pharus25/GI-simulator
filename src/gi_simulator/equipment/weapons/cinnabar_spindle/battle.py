"""辰砂之纺锤：0.1 秒加成窗口与 1.5 秒限频的按帧调度。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import StateEvent
from .definition import ICD_KEY, INTERVAL, WINDOW_KEY
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key == WINDOW_KEY:
        expire_in_place(ctx.equipment_state(), key)
        ctx.state_event(StateEvent(source_id=ctx.owner, key=ICD_KEY, operation='refresh', duration=INTERVAL))
        return True
    if key == ICD_KEY:
        expire_in_place(ctx.equipment_state(), key)
        return True
    return False


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
