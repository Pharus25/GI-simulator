"""Timed trigger inputs for the existing artifact effect."""
from gi_simulator.battle.hooks import BattleAdapter
from .models import TenacityInputs


def prepare_hit(ctx, execution, hit):
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = TenacityInputs(ready=ctx.ready('tenacity.cooldown'))


def state_event(ctx, event):
    if event.key == 'tenacity.cooldown' and event.operation in ('activate', 'refresh'):
        ctx.gate(event.key, event.duration * 60, inclusive=True)
    return False


def expire_state(ctx, key, target): return key == 'tenacity.cooldown'


def battle_adapter():
    return BattleAdapter(prepare_hit=prepare_hit, state_event=state_event, expire_state=expire_state)
