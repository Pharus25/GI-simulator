"""流浪的晚星：开场第 0 帧及每 10 秒刷新一次，持续 12 秒（到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import StateEvent
from .definition import BUFF_FRAMES, BUFF_KEY, BUFF_SECONDS, INTERVAL_FRAMES
from .mechanics import expire_in_place, refresh_in_place


def initialize(ctx, supplied):
    def apply_once():
        state = ctx.world.equipment_states.setdefault(ctx.owner, EquipmentState()).effect(ctx.extension)
        self_atk, party_atk = refresh_in_place(ctx.world, ctx.owner, state)
        ctx.log('weapon_effect', effect='wanderingevenstar.refresh', self_attack=self_atk, party_attack=party_atk)
        return self_atk, party_atk

    def tick():
        apply_once()
        ctx.state_event(StateEvent(source_id=ctx.owner, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS))
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick)

    # 开场即生效：initialize 阶段 timeline 尚未创建，先写入数值再在 0 帧登记 12 秒到期。
    apply_once()
    ctx.schedule(
        0,
        lambda: ctx.state_event(StateEvent(source_id=ctx.owner, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)),
        priority=0,
    )
    ctx.schedule(INTERVAL_FRAMES, tick)


def state_event(ctx, event):
    if event.key != BUFF_KEY:
        return False
    version = ctx.version(BUFF_KEY)

    def on_expire(ver=version):
        if not ctx.current(BUFF_KEY, ver):
            return
        expire_in_place(ctx.equipment_state(), BUFF_KEY)
        ctx.log('state_expire', key=BUFF_KEY)

    # gcsim Expiry() < f：第 720 帧仍生效，第 721 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(initialize=initialize, state_event=state_event)
