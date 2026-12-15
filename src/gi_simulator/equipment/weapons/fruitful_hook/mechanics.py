"""硕果钩：下落攻击暴击率与下落攻击命中后普攻/重击/下落伤害提升。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import AFFECTED_DAMAGE_TYPES, BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE


def hit_buffs(context, request, skill, hit_context):
    meta, _, _, (plunge_crit_rate, dmg_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if skill.damage_type == 'plunge':
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                crit_rate=plunge_crit_rate,
                damage_types=['plunge'],
            ),
            SOURCE, 'plunge_crit', owner_id=identity,
        ))
    if context.state.effect(SOURCE).active and skill.damage_type in AFFECTED_DAMAGE_TYPES:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=dmg_bonus,
                damage_types=list(AFFECTED_DAMAGE_TYPES),
            ),
            SOURCE, 'plunge_hit_bonus', owner_id=identity,
        ))
    return buffs


def on_plunge_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.caster_index != index or skill.damage_type != 'plunge':
        return EquipmentEffects()
    if not hit_context.hit:
        explain(SOURCE, 'plunge_hit_bonus', owner_id=identity, triggered=False, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'plunge_hit_bonus', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(
            source_id=identity,
            key=BUFF_KEY,
            operation='refresh',
            duration=BUFF_DURATION,
        )],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Fruitful Hook window: {key}')
    state.active = False


def expire_fruitful_hook(request, source_id, *, explanation=None):
    """显式接口：10 秒增伤持续时间结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Fruitful Hook', explanation=explanation, window='buff',
    )


class FruitfulHook(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_buffs(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_plunge_hit(context, request, skill, result, hit_context)
