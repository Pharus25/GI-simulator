"""焚光、限频与延长限频的按帧到期；夜魂加持期间装备者在后台时焚光暂停计时。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.events import StateEvent
from .mechanics import BUFF_KEY, ICD_KEY, EXTEND_KEY, expire_in_place, in_blessing

PAUSE_TICK = 18  # gcsim：退场后每 0.3 秒，若处于夜魂加持则把焚光延长 0.3 秒


def before_switch(ctx):
    """装备者退场时焚光仍在：之后每 18 帧检查一次，处于夜魂加持就把焚光延长 18 帧，直到回到场上或焚光结束。"""
    if not ctx.equipment_state().active:
        return
    version = ctx.version('pause')

    def tick():
        if not ctx.current('pause', version) or ctx.active_id == ctx.owner or not ctx.equipment_state().active:
            return
        if in_blessing(ctx.world, ctx.owner):
            ctx.state_event(StateEvent(source_id=ctx.owner, key=BUFF_KEY, operation='extend', duration=PAUSE_TICK / 60))
        ctx.schedule(ctx.frame + PAUSE_TICK, tick)
    ctx.schedule(ctx.frame + PAUSE_TICK, tick)


def after_switch(ctx):
    ctx.version('pause')


def expire_state(ctx, key, target):
    if key not in (BUFF_KEY, ICD_KEY, EXTEND_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(before_switch=before_switch, after_switch=after_switch, expire_state=expire_state)
