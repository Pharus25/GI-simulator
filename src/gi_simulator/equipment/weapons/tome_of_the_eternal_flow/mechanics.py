"""万世流涌大典：生命值提升；在场时生命值变化叠加重击增伤，叠满时回能。返回描述，不修改调用方状态。

按 gcsim：只在装备者为当前场上角色时触发，各层共用 4 秒持续时间并刷新。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, DURATION, INTERVAL, MAX_STACKS, ENERGY_INTERVAL

STACK_KEY = 'tomeoftheeternalflow.stacks'
ICD_KEY = 'tomeoftheeternalflow.icd'
ENERGY_KEY = 'tomeoftheeternalflow.energy_icd'


def collect_passive_buffs(context):
    meta, _, _, (hp, bonus, _) = resolve_weapon_properties(context.weapon)
    stacks = context.state.effect(SOURCE).stacks
    buffs = [collected(Buff(name=meta['name'], hp_percent=hp), SOURCE, 'hp', owner_id=context.character.id)]
    if stacks:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{stacks}层', damage_bonus=bonus * stacks,
                                    damage_types=['charged']), SOURCE, 'stacks', owner_id=context.character.id))
    return buffs


def on_health_events(context, request, events):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (request.party[request.active_index].character.id != identity or not state.ready
            or not any(e.target_id == identity and e.after != e.before for e in events)):
        return EquipmentEffects()
    _, _, _, (_, _, energy) = resolve_weapon_properties(context.weapon)
    stacks = min(MAX_STACKS, state.stacks + 1)
    update = {'stacks': stacks, 'ready': False}
    events_out = [StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION),
                  StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)]
    energy_events = []
    if stacks == MAX_STACKS and state.energy_ready:
        update['energy_ready'] = False
        events_out.append(StateEvent(source_id=identity, key=ENERGY_KEY, operation='refresh', duration=ENERGY_INTERVAL))
        energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=energy,
                                         reason='万世流涌大典'))
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
                            state_events=events_out, energy_events=energy_events)


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    elif key == ENERGY_KEY:
        state.energy_ready = True
    else:
        raise ValueError(f'Unknown Tome of the Eternal Flow window: {key}')


class TomeOfTheEternalFlow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_health_events(self, context, request, events):
        return on_health_events(context, request, events)
