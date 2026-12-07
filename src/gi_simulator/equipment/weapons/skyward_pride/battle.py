"""天空之傲：真空刃的按帧触发与窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import SOURCE, WINDOW_KEY
from .mechanics import expire_in_place, vacuum_blade_damage


def resolved(ctx, execution, skill):
    """装备者的普通攻击或重击命中：消耗 1 次次数，一帧后造成一次真空刃物理伤害（gcsim 同）。"""
    if skill.damage_type not in ('normal', 'charged'):
        return
    state = ctx.equipment_state()
    if not state.window or state.blades_left <= 0:
        return
    state.blades_left -= 1
    if state.blades_left == 0:
        state.window = False
    damage = vacuum_blade_damage(ctx.member.weapon)
    explain(SOURCE, 'vacuum_blade', owner_id=ctx.owner, multiplier=damage.multiplier, remaining=state.blades_left)
    ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(damage))


def expire_state(ctx, key, target):
    if key != WINDOW_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(resolved=resolved, expire_state=expire_state)
