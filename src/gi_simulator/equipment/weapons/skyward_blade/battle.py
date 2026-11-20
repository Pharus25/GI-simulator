"""破空之势的按帧额外伤害与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import SOURCE, WINDOW_KEY
from .mechanics import expire_in_place, extra_damage


def resolved(ctx, execution, skill):
    """装备者的普通攻击或重击命中：一帧后造成一次额外物理伤害（gcsim 同）。"""
    if skill.damage_type not in ('normal', 'charged'):
        return
    if not ctx.equipment_state().window:
        return
    member = ctx.member
    damage = extra_damage(member.weapon)
    explain(SOURCE, 'extra_damage', owner_id=ctx.owner, multiplier=damage.multiplier)
    ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(damage))


def expire_state(ctx, key, target):
    if key != WINDOW_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(resolved=resolved, expire_state=expire_state)
