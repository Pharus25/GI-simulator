"""水仙之梦：按攻击类型独立计时的镜中水仙；二件套由 ARTIFACT_RULES 收集。"""
from enka.enums.gi import Element
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.engine.action_log import trace_scope
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, KEY, NYMPH_NAME, STACK_DURATION, ATTACK_TIERS, HYDRO_TIERS, SOURCES, STACK_KEYS


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    return [collected(Buff(name=f'水仙之梦·{NYMPH_NAME}×{stacks}', attack_percent=ATTACK_TIERS[stacks - 1],
                           elemental_damage_bonus={Element.HYDRO: HYDRO_TIERS[stacks - 1]}),
                      SOURCE, 'bonus', owner_id=context.character.id)]


def gain_stack(context, request, skill, result, hit_context):
    """装备者在场时自己的普攻 / 重击 / 下落 / 战技 / 爆发命中：对应来源的一层开启或刷新 8 秒。"""
    field = SOURCES.get(skill.damage_type)
    identity = context.character.id
    if field is None or not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'stack', owner_id=identity, attack=field, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={field: True}))],
        state_events=[StateEvent(source_id=identity, key=STACK_KEYS[field], operation='refresh',
                                 duration=STACK_DURATION)])


def expire_in_place(state, key):
    field = next((f for f, k in STACK_KEYS.items() if k == key), None)
    if field is None:
        raise ValueError(f"Unknown Nymph's Dream window: {key}")
    setattr(state, field, False)


def expire_nymphs_dream(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'normal' / 'charged' / 'plunge' / 'skill' / 'burst'，移除该来源的一层；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError("Nymph's Dream expiry requires a four-piece holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, STACK_KEYS.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window)
        return updated


class NymphsDream(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现镜中水仙。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
