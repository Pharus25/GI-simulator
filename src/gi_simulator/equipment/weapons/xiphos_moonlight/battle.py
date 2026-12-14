"""西福斯的月光：开场及每 10 秒刷新一次充能效率加成，持续 12 秒。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import StateEvent
from .definition import BUFF_DURATION, INTERVAL
from .mechanics import BUFF_KEY, expire_in_place, refresh_in_place


def initialize(ctx, supplied):
    def apply_once():
        state = ctx.world.equipment_states.setdefault(ctx.owner, EquipmentState()).effect(ctx.extension)
        self_er, party_er = refresh_in_place(ctx.world, ctx.owner, state)
        ctx.log('weapon_effect', effect='xiphosmoonlight.refresh', self_er=self_er, party_er=party_er)
        return self_er, party_er

    def tick():
        apply_once()
        ctx.state_event(StateEvent(source_id=ctx.owner, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION))
        ctx.schedule(ctx.frame + INTERVAL * 60, tick)

    # 开场即生效：initialize 阶段 timeline 尚未创建，先写入数值再在 0 帧登记 12 秒到期。
    apply_once()
    ctx.schedule(
        0,
        lambda: ctx.state_event(StateEvent(source_id=ctx.owner, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)),
        priority=0,
    )
    ctx.schedule(INTERVAL * 60, tick)


def expire_state(ctx, key, target):
    if key != BUFF_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(initialize=initialize, expire_state=expire_state)
