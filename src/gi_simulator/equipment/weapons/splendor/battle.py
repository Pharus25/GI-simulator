"""Clock inputs and stack expiry for the existing weapon mechanics."""
from gi_simulator.battle.hooks import BattleAdapter
from .models import SplendorTriggers
from .mechanics import expire_window_in_place
from .definition import TRIGGER_INTERVAL


def prepare_inputs(ctx, execution):
    ctx.world.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = SplendorTriggers(
        self_ready=ctx.ready('splendor.skill_stacks'), teammate_ready=ctx.ready('splendor.hp_stacks'))


def state_event(ctx, event):
    if event.key.startswith('splendor.') and event.operation in ('activate', 'refresh'):
        ctx.gate(event.key, TRIGGER_INTERVAL * 60, inclusive=True)
    return False


def expire_state(ctx, key, target):
    window = {'splendor.skill_stacks': 'skill', 'splendor.hp_stacks': 'hp'}.get(key)
    if window is None: return False
    expire_window_in_place(ctx.equipment_state(), window)
    return True


def battle_adapter():
    return BattleAdapter(prepare_inputs=prepare_inputs, state_event=state_event, expire_state=expire_state)
