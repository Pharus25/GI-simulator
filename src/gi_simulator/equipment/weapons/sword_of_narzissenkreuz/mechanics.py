"""水仙十字之剑：无始基力角色前台普攻/重击/下落命中触发延迟物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...common import has_arkhe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ICD_KEY, INTERVAL, KEY, PASSIVE_NAME, PROC_KEY, SOURCE

TRIGGER_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def energy_blast_damage(weapon):
    """能量冲击触发的一次物理伤害：攻击力倍率，不属于普攻、重击或下落。"""
    meta, _, _, (ratio,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=ratio, element=Element.NONE)


def trigger_energy_blast(context, request, skill, result, hit_context):
    identity = context.character.id
    if has_arkhe(context.character):
        observe(SOURCE, 'proc', owner_id=identity, reason='has_arkhe')
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'proc', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'proc', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in TRIGGER_DAMAGE_TYPES:
        observe(SOURCE, 'proc', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'proc', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    ratio = resolve_weapon_properties(context.weapon)[3][0]
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'proc', owner_id=identity, multiplier=ratio, cooldown=INTERVAL)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
            StateEvent(source_id=identity, key=PROC_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Sword of Narzissenkreuz window: {key}')
    state.ready = True


def expire_sword_of_narzissenkreuz(request, source_id, *, explanation=None):
    """显式接口：12 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
        label='Sword of Narzissenkreuz', explanation=explanation, window='icd',
    )


class SwordOfNarzissenkreuz(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_energy_blast(context, request, skill, result, hit_context)
