"""Timed expiry delegates to the same state operations as explicit expiry."""
from gi_simulator.battle.hooks import BattleAdapter
from .mechanics import expire_effect_in_place


def expire_state(ctx, key, target):
    if not key.startswith('vodyanitsa.'): return False
    name = key.split('.', 1)[1]
    if name == 'radiance_extension':
        ctx.assume('Radiance extension is reported as an external duration modifier; no unsupported Radiance actor is simulated.')
    elif name.startswith('c4.') and name[3:].isdigit():
        expire_effect_in_place(ctx.world, 'c4', layer_id=int(name[3:]))
    else:
        expire_effect_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, expire_state=expire_state)
