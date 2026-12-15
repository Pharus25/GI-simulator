"""无垠蔚蓝之歌：在场普攻/重击命中叠层提升普攻与重击伤害（命中时实时读取）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_KEY,
    BUFF_SECONDS,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    TRIGGER_DAMAGE_TYPES,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active or state.stacks <= 0:
        return []
    meta, _, _, (normal_per_stack, charged_per_stack) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    stacks = state.stacks
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
                damage_bonus=normal_per_stack * stacks,
                damage_types=['normal'],
            ),
            SOURCE, 'stacks', owner_id=identity,
        ),
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
                damage_bonus=charged_per_stack * stacks,
                damage_types=['charged'],
            ),
            SOURCE, 'stacks', owner_id=identity,
        ),
    ]


def on_weapon_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        observe(SOURCE, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.reaction_damage is not None or skill.damage_type not in TRIGGER_DAMAGE_TYPES:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()

    base_stacks = state.stacks if state.active else 0
    stacks = min(MAX_STACKS, base_stacks + 1)
    new_state = state.model_copy(update={'stacks': stacks, 'active': True, 'icd_ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks, duration=BUFF_SECONDS, cooldown=ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
        state.stacks = 0
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Ballad of the Boundless Blue window: {key}')


def expire_ballad_of_the_boundless_blue(request, source_id, window='buff', *, explanation=None):
    """显式接口：``window`` 为 'buff' 或 'icd'；返回新请求。"""
    key = {'buff': BUFF_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Ballad of the Boundless Blue', explanation=explanation, window=window,
    )


class BalladOfTheBoundlessBlue(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_weapon_hit(context, request, skill, result, hit_context)
