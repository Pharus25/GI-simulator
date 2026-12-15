"""竭泽：15 秒沿洄、12 秒冷却、2 秒伤害间隔到期与 1 帧延迟物理伤害调度。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import (
    DMG_ICD_FRAMES,
    DMG_ICD_KEY,
    EFFECT_FRAMES,
    EFFECT_ICD_FRAMES,
    EFFECT_ICD_KEY,
    EFFECT_WINDOW_KEY,
    PROC_DELAY_FRAMES,
    PROC_EVENT_KEY,
)
from .mechanics import expire_in_place, flowrider_proc_damage

_WINDOW_FRAMES = {
    EFFECT_WINDOW_KEY: EFFECT_FRAMES,
    EFFECT_ICD_KEY: EFFECT_ICD_FRAMES,
    DMG_ICD_KEY: DMG_ICD_FRAMES,
}


def state_event(ctx, event):
    if event.key == PROC_EVENT_KEY:
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        damage = flowrider_proc_damage(ctx.member.weapon)
        ctx.schedule(
            ctx.frame + PROC_DELAY_FRAMES,
            lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
        )
        return True

    frames = _WINDOW_FRAMES.get(event.key)
    if frames is None:
        return False

    if event.operation == 'clear':
        ctx.version(event.key)
        return True

    version = ctx.version(event.key)

    def expire(key=event.key, ver=version):
        if not ctx.current(key, ver):
            return
        expire_in_place(ctx.equipment_state(), key)
        ctx.log('state_expire', key=key)

    # gcsim Expiry() < f：到期那一帧仍生效，第 frames + 1 帧起失效。
    ctx.schedule(ctx.frame + frames + 1, expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
