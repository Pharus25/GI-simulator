"""Timed cleanup of the existing equipment state."""
from gi_simulator.battle.hooks import BattleAdapter


def expire_state(ctx, key, target):
    fields = {'finale_normal_blocked': ('normal_blocked', False), 'finale_burst_blocked': ('burst_blocked', False)}
    if key not in fields: return False
    field, value = fields[key]
    setattr(ctx.equipment_state(), field, value)
    return True


def battle_adapter():
    return BattleAdapter(expire_state=expire_state)
