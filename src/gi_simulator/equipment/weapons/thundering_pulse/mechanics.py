"""飞雷之弦振：攻击力提升与飞雷之巴印；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind, energy_not_full
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, EMBLEM_NAME, NORMAL_DURATION, SKILL_DURATION, NORMAL_KEY, SKILL_KEY


def collect_passive_buffs(context):
    meta, _, _, (attack, *tiers) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=meta['name'], attack_percent=attack), SOURCE, 'attack', owner_id=identity)]
    state = context.state.effect(SOURCE)
    count = state.normal + state.skill + energy_not_full(context, SOURCE)
    if count:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{EMBLEM_NAME}×{count}', damage_bonus=tiers[count - 1],
                                    damage_types=['normal']), SOURCE, 'emblem', owner_id=identity))
    return buffs


def window(context, name, key, duration):
    identity = context.character.id
    explain(SOURCE, 'emblem', owner_id=identity, emblem=name, duration=duration)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, context.state.effect(SOURCE).model_copy(update={name: True}))],
        state_events=[StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)])


def on_hit(context, request, skill, result, hit_context):
    """普通攻击造成伤害（物理亦可，不含重击）时获得 5 秒巴印；伤害为 0 不计（gcsim）。"""
    if skill.damage_type != 'normal' or not hit_context.hit or not result.expected:
        return EquipmentEffects()
    return window(context, 'normal', NORMAL_KEY, NORMAL_DURATION)


def on_cast(context, request):
    if cast_kind(request) != 'skill' or request.followup is not None or context.off_field:
        return EquipmentEffects()
    return window(context, 'skill', SKILL_KEY, SKILL_DURATION)


def expire_in_place(state, key):
    if key not in (NORMAL_KEY, SKILL_KEY):
        raise ValueError(f'Unknown Thundering Pulse window: {key}')
    setattr(state, 'normal' if key == NORMAL_KEY else 'skill', False)


def expire_thundering_pulse(request, source_id, window_name, *, explanation=None):
    """显式接口：``window_name`` 为 'normal'（普攻巴印）或 'skill'（战技巴印）；返回新请求。"""
    key = {'normal': NORMAL_KEY, 'skill': SKILL_KEY}.get(window_name, window_name)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Thundering Pulse', explanation=explanation, window=window_name)


class ThunderingPulse(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_hit(context, request, skill, result, hit_context)

    def on_cast(self, context, request):
        return on_cast(context, request)
