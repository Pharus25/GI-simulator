"""掠食者：埃洛伊固定攻击力加成，与前台造成非零冰元素伤害后叠层提升普攻/重击伤害。"""
from enka.enums.gi import Element
from gi_simulator.catalog.characters import ALOY
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ALOY_FLAT_ATTACK,
    BUFF_DURATION,
    DAMAGE_BONUS_PER_STACK,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACKS_KEY,
)


def collect_passive_buffs(context):
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if identity == ALOY.character_id:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', flat_attack=ALOY_FLAT_ATTACK),
            SOURCE, 'aloy_atk', owner_id=identity,
        ))
    else:
        observe(SOURCE, 'aloy_atk', owner_id=identity, reason='not_aloy')

    state = context.state.effect(SOURCE)
    if state.stacks > 0:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=DAMAGE_BONUS_PER_STACK * state.stacks,
                damage_types=['normal', 'charged'],
            ),
            SOURCE, 'stacks', owner_id=identity,
        ))
    return buffs


def on_cryo_damage(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.element != Element.CRYO:
        observe(SOURCE, 'stacks', owner_id=identity, reason='element_not_cryo')
        return EquipmentEffects()
    if result.expected <= 0:
        observe(SOURCE, 'stacks', owner_id=identity, reason='zero_damage')
        return EquipmentEffects()

    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1)})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new_state.stacks, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    else:
        raise ValueError(f'Unknown Predator window: {key}')


def expire_predator(request, source_id, *, explanation=None):
    """显式接口：6 秒叠层窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, STACKS_KEY),
        label='Predator', explanation=explanation,
    )


class Predator(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_cryo_damage(context, request, skill, result, hit_context)
