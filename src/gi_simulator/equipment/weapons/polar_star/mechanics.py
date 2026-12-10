"""冬极白星：战技与爆发常驻增伤、四类独立层数与到期。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    DAMAGE_TYPES,
    KEY,
    SOURCE,
    STACK_DURATION,
    STACK_KEYS,
    STACK_NAME,
    STACK_TYPES,
)

_WINDOW_TO_FIELD = {window_key: kind for kind, window_key in STACK_KEYS.items()}


def collect_passive_buffs(context):
    meta, _, _, (dmg_bonus, s1, s2, s3, s4) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(
        Buff(name=meta['name'], damage_bonus=dmg_bonus, damage_types=list(DAMAGE_TYPES)),
        SOURCE, 'skill_burst_bonus', owner_id=identity,
    )]
    state = context.state.effect(SOURCE)
    stacks = sum((state.normal, state.charged, state.skill, state.burst))
    if stacks > 0:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{STACK_NAME}×{stacks}', attack_percent=(s1, s2, s3, s4)[stacks - 1]),
            SOURCE, 'stacks', owner_id=identity,
        ))
    return buffs


def gain_stack(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.damage_type not in STACK_TYPES:
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={skill.damage_type: True})
    explain(SOURCE, 'stacks', owner_id=identity, damage_type=skill.damage_type, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=STACK_KEYS[skill.damage_type], operation='refresh', duration=STACK_DURATION),
        ],
    )


def expire_in_place(state, window_key):
    field = _WINDOW_TO_FIELD.get(window_key)
    if field is None:
        raise ValueError(f'Unknown Polar Star window: {window_key}')
    setattr(state, field, False)


def expire_polar_star(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'normal'、'charged'、'skill' 或 'burst'；返回新请求。"""
    window_key = STACK_KEYS.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Polar Star',
        explanation=explanation,
        window=window,
    )


class PolarStar(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
