"""以理服人：15 秒效果与 3 秒冷却的按帧到期、战技清冷却及 1 帧延迟物理伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import (
    COOLDOWN_FRAMES,
    DAMAGE_DELAY_FRAMES,
    DURATION_FRAMES,
    EFFECT_KEY,
    ICD_KEY,
    PROC_KEY,
)
from .mechanics import expire_in_place, proc_damage


def state_event(ctx, event):
    if event.key == PROC_KEY:
        damage = proc_damage(ctx.member.weapon)
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.schedule(
            ctx.frame + DAMAGE_DELAY_FRAMES,
            lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
        )
        return True

    if event.key == EFFECT_KEY:
        if event.operation == 'clear':
            ctx.version(EFFECT_KEY)
            return True
        version = ctx.version(EFFECT_KEY)

        def on_effect_end(ver=version):
            if not ctx.current(EFFECT_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), EFFECT_KEY)
            ctx.log('state_expire', key=EFFECT_KEY)

        # gcsim Expiry() < f：第 900 帧仍有效，第 901 帧失效（不模拟卡肉延长）。
        ctx.schedule(ctx.frame + DURATION_FRAMES + 1, on_effect_end, priority=0)
        return True

    if event.key == ICD_KEY:
        if event.operation == 'clear':
            ctx.version(ICD_KEY)
            ctx.equipment_state().ready = True
            return True
        version = ctx.version(ICD_KEY)

        def on_icd_end(ver=version):
            if not ctx.current(ICD_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), ICD_KEY)
            ctx.log('state_expire', key=ICD_KEY)

        # gcsim Expiry() < f：第 180 帧仍在冷却，第 181 帧就绪（不模拟卡肉延长）。
        ctx.schedule(ctx.frame + COOLDOWN_FRAMES + 1, on_icd_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(state_event=state_event)
