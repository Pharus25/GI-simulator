"""纯水流华：在场施放战技提升全元素伤害并赋予生命之契；清零时按清除量提供全元素伤害加成。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from .definition import (
    BOND_PERCENT,
    BOND_UNIT,
    BUFF_DURATION,
    ICD_DURATION,
    ICD_KEY,
    PASSIVE_NAME,
    SOURCE,
)

MIN_DEBT_EPS = 1e-4


def _holder_index(request, identity):
    return next(i for i, m in enumerate(request.party) if m.character.id == identity)


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = _holder_index(request, identity)
    if request.active_index != index:
        observe(SOURCE, 'skill_eledmg_and_bond', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'skill_eledmg_and_bond', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    meta, _, _, (eledmg, _, _) = resolve_weapon_properties(context.weapon)
    health_changes = []
    bond_amount = 0.0
    if identity in request.health_states:
        bond_amount = BOND_PERCENT / 100 * request.health_states[identity].maximum
        health_changes.append(HealthChange(source_id=identity, target_id=identity, amount=bond_amount, reason='bond'))
    new_state = state.model_copy(
        update={
            'ready': False,
            'bond_active': True,
            'collected_debt': state.collected_debt if state.bond_active else 0.0,
        }
    )
    explain(
        SOURCE,
        'skill_eledmg_and_bond',
        owner_id=identity,
        all_elemental_damage_bonus=eledmg,
        bond=bond_amount,
        duration=BUFF_DURATION,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='activate', duration=ICD_DURATION)],
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'skill_eledmg_and_bond', identity),
                effect_id='flowingpurity.skill_eledmg',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', all_elemental_damage_bonus=eledmg),
                    SOURCE,
                    'skill_eledmg_and_bond',
                    owner_id=identity,
                ),
            )
        ],
        health_changes=health_changes,
    )


def on_bond_change(context, request, events):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.bond_active:
        return EquipmentEffects()
    relevant = [e for e in events if e.target_id == identity and e.bond_before != e.bond_after]
    if not relevant:
        return EquipmentEffects()

    collected_debt = state.collected_debt
    bond_active = state.bond_active
    meta, _, _, (_, per_1000, cap) = resolve_weapon_properties(context.weapon)
    index = _holder_index(request, identity)
    applied = []
    for event in relevant:
        if not bond_active:
            continue
        if event.bond_after < event.bond_before:
            collected_debt += event.bond_before - event.bond_after
        if event.bond_after <= 0:
            if collected_debt >= MIN_DEBT_EPS:
                bonus = min(cap, collected_debt / BOND_UNIT * per_1000)
                explain(
                    SOURCE,
                    'bond_clear_eledmg',
                    owner_id=identity,
                    cleared_debt=collected_debt,
                    all_elemental_damage_bonus=bonus,
                    duration=BUFF_DURATION,
                )
                applied = [
                    AppliedEffect(
                        origin=effect_origin(SOURCE, 'bond_clear_eledmg', identity),
                        effect_id='flowingpurity.bond_eledmg',
                        source_id=identity,
                        target='member',
                        target_index=index,
                        duration=BUFF_DURATION,
                        buff=collected(
                            Buff(
                                name=f'{meta["name"]}·{PASSIVE_NAME}·生命之契清除',
                                all_elemental_damage_bonus=bonus,
                            ),
                            SOURCE,
                            'bond_clear_eledmg',
                            owner_id=identity,
                        ),
                    )
                ]
            collected_debt = 0.0
            bond_active = False

    if collected_debt == state.collected_debt and bond_active == state.bond_active and not applied:
        return EquipmentEffects()
    return EquipmentEffects(
        state_changes=[
            StateChange(
                identity,
                SOURCE,
                state.model_copy(update={'collected_debt': collected_debt, 'bond_active': bond_active}),
            )
        ],
        applied_effects=applied,
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Flowing Purity window: {key}')
    state.ready = True


class FlowingPurity(EquipmentEffect):
    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_health_events(self, context, request, events):
        return on_bond_change(context, request, events)
