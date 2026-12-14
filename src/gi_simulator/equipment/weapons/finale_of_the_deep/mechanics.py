"""海渊终曲：在场施放战技提升攻击力并赋予生命之契；生命之契清零时按累计清除值提升固定攻击力。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from .definition import BOND_PERCENT, BUFF_DURATION, ICD_DURATION, PASSIVE_NAME, SOURCE

ICD_KEY = 'finaleofthedeep.icd'
MIN_DEBT_EPS = 1e-4


def _holder_index(request, identity):
    return next(i for i, m in enumerate(request.party) if m.character.id == identity)


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = _holder_index(request, identity)
    if request.active_index != index:
        observe(SOURCE, 'skill_atk_and_bond', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'skill_atk_and_bond', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    meta, _, _, (atk_percent, _, _) = resolve_weapon_properties(context.weapon)
    health_changes = []
    bond_amount = 0.0
    if identity in request.health_states:
        bond_amount = BOND_PERCENT / 100 * request.health_states[identity].maximum
        health_changes.append(HealthChange(source_id=identity, target_id=identity, amount=bond_amount, reason='bond'))
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'skill_atk_and_bond', owner_id=identity, attack_percent=atk_percent, bond=bond_amount,
            duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION)],
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'skill_atk_and_bond', identity),
                effect_id='finaleofthedeep.atk_percent',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
                    SOURCE,
                    'skill_atk_and_bond',
                    owner_id=identity,
                ),
            )
        ],
        health_changes=health_changes,
    )


def on_bond_change(context, request, events):
    identity = context.character.id
    relevant = [e for e in events if e.target_id == identity and (e.bond_before != e.bond_after)]
    if not relevant:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    collected_debt = state.collected_debt
    meta, _, _, (_, ratio, cap) = resolve_weapon_properties(context.weapon)
    index = _holder_index(request, identity)
    applied = []
    for event in relevant:
        if event.bond_after < event.bond_before:
            collected_debt += event.bond_before - event.bond_after
        if event.bond_after <= 0 and collected_debt >= MIN_DEBT_EPS:
            flat_atk = min(cap, collected_debt * ratio / 100)
            explain(SOURCE, 'bond_clear_attack', owner_id=identity, cleared_debt=collected_debt,
                    flat_attack=flat_atk, duration=BUFF_DURATION)
            collected_debt = 0.0
            applied = [
                AppliedEffect(
                    origin=effect_origin(SOURCE, 'bond_clear_attack', identity),
                    effect_id='finaleofthedeep.flat_atk',
                    source_id=identity,
                    target='member',
                    target_index=index,
                    duration=BUFF_DURATION,
                    buff=collected(
                        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}·生命之契清除', flat_attack=flat_atk),
                        SOURCE,
                        'bond_clear_attack',
                        owner_id=identity,
                    ),
                )
            ]
    if collected_debt == state.collected_debt and not applied:
        return EquipmentEffects()
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'collected_debt': collected_debt}))],
        applied_effects=applied,
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Finale of the Deep window: {key}')
    state.ready = True


class FinaleOfTheDeep(EquipmentEffect):
    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_health_events(self, context, request, events):
        return on_bond_change(context, request, events)
