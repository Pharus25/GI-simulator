"""「一心传」名刀：1 帧延迟物理伤害、触发帧治疗与 8 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import HEAL_KEYS, ICD_KEY, PROC_DELAY_FRAMES, PROC_KEY
from .mechanics import cursed_spirit_damage, expire_in_place, heal_effect


def state_event(ctx, event):
    if event.key == PROC_KEY and event.operation == 'activate':
        weapon = ctx.member.weapon
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        if weapon.key in HEAL_KEYS:
            effects = heal_effect(weapon)
            ctx.run_effects(effects, effects.healings[0].healing.name, snapshot=snapshot)
        damage = cursed_spirit_damage(weapon)
        ctx.schedule(ctx.frame + PROC_DELAY_FRAMES, lambda snap=snapshot: ctx.start_action(damage, snapshot=snap))
        return True
    return False


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
