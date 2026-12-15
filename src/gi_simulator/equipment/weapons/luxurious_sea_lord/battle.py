"""衔珠海皇：15 秒限频冷却、触发帧锁面板与 1 帧延迟大鲔冲击伤害。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import COOLDOWN_KEY, DAMAGE_DELAY_FRAMES
from .mechanics import expire_in_place, proc_damage


def state_event(ctx, event):
    if event.key == COOLDOWN_KEY and event.operation in ('activate', 'refresh'):
        damage = proc_damage(ctx.member.weapon)
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(damage, snapshot=snapshot))
    return False


def expire_state(ctx, key, target):
    if key != COOLDOWN_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
