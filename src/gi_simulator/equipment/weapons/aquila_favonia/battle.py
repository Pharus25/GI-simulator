"""风鹰剑的按帧结算：触发当帧锁定装备者面板并治疗当前场上角色，1 帧后造成物理伤害；冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import COOLDOWN_KEY, DAMAGE_DELAY_FRAMES
from .mechanics import expire_in_place, trigger_effects


def state_event(ctx, event):
    if event.key != COOLDOWN_KEY or event.operation != 'activate':
        return False
    heal, damage = trigger_effects(ctx.member.weapon)
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    ctx.run_effects(heal, damage.name, snapshot=snapshot)
    ctx.schedule(ctx.frame + DAMAGE_DELAY_FRAMES, lambda: ctx.start_action(damage, snapshot=snapshot))
    return False  # 照常登记冷却到期


def expire_state(ctx, key, target):
    if key != COOLDOWN_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
