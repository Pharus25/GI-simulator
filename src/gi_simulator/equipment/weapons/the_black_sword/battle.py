"""黑剑：按帧触发暴击回复与 5 秒冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import COOLDOWN_KEY
from .mechanics import expire_in_place, heal_effect


def state_event(ctx, event):
    if event.key != COOLDOWN_KEY or event.operation != 'activate':
        return False
    effects = heal_effect(ctx.member.weapon)
    snapshot = getattr(ctx.world, 'stat_snapshot', None) or capture_stat_snapshot(ctx.world, ctx.index)
    ctx.run_effects(effects, effects.healings[0].healing.name, snapshot=snapshot)
    return False


def expire_state(ctx, key, target):
    if key != COOLDOWN_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
