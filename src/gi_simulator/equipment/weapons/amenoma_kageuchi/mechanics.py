"""天目影打刀：施放战技获得胤种，施放爆发清除胤种并延迟回能。"""
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, observe
from ..builds import resolve_weapon_properties
from .definition import SOURCE, SEED_DURATION, INTERVAL, MAX_SEEDS, ENERGY_DELAY

SEED_KEY = 'amenomakageuchi.seed'
ICD_KEY = 'amenomakageuchi.icd'
REFUND_KEY = 'amenomakageuchi.refund'


def refund_effects(request, source_id, consumed):
    """按消耗的胤种数量构造一次直接回能效果；显式接口与按帧适配器共用。"""
    if consumed <= 0:
        return ActionEffects()
    member = next(m for m in request.party if m.character.id == source_id)
    meta, _, _, (energy_per_seed,) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=source_id,
                target_id=source_id,
                amount=energy_per_seed * consumed,
                reason=f'{meta["name"]}·岩藏之胤',
            )
        ]
    )


def cast_handler(context, request):
    identity = context.character.id
    kind = cast_kind(request)
    if kind not in ('skill', 'burst') or request.followup is not None:
        return EquipmentEffects()
    if request.party[request.active_index].character.id != identity:
        observe(SOURCE, 'seeds' if kind == 'skill' else 'refund', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if kind == 'skill':
        if not state.ready:
            observe(SOURCE, 'seeds', owner_id=identity, reason='icd_not_ready')
            return EquipmentEffects()
        new = state.model_copy(update={'seeds': min(MAX_SEEDS, state.seeds + 1), 'ready': False})
        explain(SOURCE, 'seeds', owner_id=identity, seeds=new.seeds)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new)],
            state_events=[
                StateEvent(source_id=identity, key=SEED_KEY, operation='activate', duration=SEED_DURATION),
                StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
            ],
        )
    # kind == 'burst'
    consumed = state.seeds
    if consumed == 0:
        observe(SOURCE, 'refund', owner_id=identity, reason='no_seeds')
        return EquipmentEffects()
    meta, _, _, (energy_per_seed,) = resolve_weapon_properties(context.weapon)
    new = state.model_copy(update={'seeds': 0})
    explain(SOURCE, 'refund', owner_id=identity, consumed=consumed, energy=energy_per_seed * consumed,
            delay=ENERGY_DELAY)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=SEED_KEY, operation='clear'),
            StateEvent(source_id=identity, key=REFUND_KEY, operation='activate', duration=ENERGY_DELAY),
        ],
    )


def expire_in_place(state, key):
    if key == SEED_KEY:
        state.seeds = max(0, state.seeds - 1)
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Amenoma Kageuchi window: {key}')


class AmenomaKageuchi(EquipmentEffect):
    def on_cast(self, context, request):
        return cast_handler(context, request)
