"""苍纹角杯：在场攻击命中触发基于生命值上限的物理范围伤害，15 秒冷却。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import StateEvent
from ...explanation import explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    COOLDOWN_SECONDS,
    ICD_KEY,
    KEY,
    PASSIVE_NAME,
    PROC_EVENT_KEY,
    SOURCE,
)

NON_ENEMY_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})


def horn_proc_damage(weapon):
    """「图帕克之握」物理范围伤害：基于生命值上限、武器伤害、无元素附着。"""
    meta, _, _, (hp_damage_ratio,) = resolve_weapon_properties(weapon)
    return Skill(
        name=f'{meta["name"]}·{PASSIVE_NAME}',
        scaling_stat=ScalingStat.HP,
        multiplier=hp_damage_ratio,
        element=Element.NONE,
    )


def trigger_proc(context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'proc', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'proc', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'icd_ready': False})
    explain(SOURCE, 'proc', owner_id=identity, cooldown=COOLDOWN_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=COOLDOWN_SECONDS),
            StateEvent(source_id=identity, key=PROC_EVENT_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Ash-Graven Drinking Horn window: {key}')


def expire_ash_graven_drinking_horn(request, source_id, window='icd', *, explanation=None):
    """显式接口：15 秒冷却结束；返回新请求。"""
    key = ICD_KEY if window == 'icd' else window
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Ash-Graven Drinking Horn', explanation=explanation, window=window,
    )


class AshGravenDrinkingHorn(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        if not hit_context.hit:
            observe(SOURCE, 'proc', owner_id=context.character.id, reason='hit_missed')
            return EquipmentEffects()
        return trigger_proc(context)

    def on_reaction_damage(self, context, request, event):
        if event.source_id != context.character.id:
            return EquipmentEffects()
        if event.reaction in NON_ENEMY_REACTIONS:
            return EquipmentEffects()
        return trigger_proc(context)
