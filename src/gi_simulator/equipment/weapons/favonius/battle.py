"""Only sample probability and provide the clock; mechanics emits the particles."""
from gi_simulator.battle.hooks import BattleAdapter
from .models import FavoniusInputs
from ..builds import resolve_weapon_properties


def roll_hit(ctx, execution, skill, hit):
    probability = resolve_weapon_properties(ctx.member.weapon)[3][0] / 100
    ready = ctx.ready('favonius.cooldown')
    on_field = ctx.world.caster_index == ctx.world.active_index
    if ctx.member.weapon.always_proc:
        proc = ready and on_field
    else:
        proc = ctx.random() < probability if hit.critical and ready and on_field else False
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = FavoniusInputs(ready=ready, proc=proc)


def state_event(ctx, event):
    if event.key == 'favonius.cooldown' and event.operation in ('activate', 'refresh'):
        ctx.gate(event.key, event.duration * 60, inclusive=True)
    return False


def expire_state(ctx, key, target): return key == 'favonius.cooldown'


def battle_adapter():
    return BattleAdapter(roll_hit=roll_hit, state_event=state_event, expire_state=expire_state)
