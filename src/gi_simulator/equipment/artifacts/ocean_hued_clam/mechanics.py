"""海染砗磲：四件套海染泡沫的记录与爆炸；二件套由 ARTIFACT_RULES 收集。

按 gcsim：泡沫冷却期间的治疗仍计入记录，留给下一个泡沫；未模拟多名装备者共用一个泡沫的限制。
"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain
from .definition import (SOURCE, KEY, BUBBLE_DURATION, BUBBLE_INTERVAL, DAMAGE_RATIO, MAX_RECORD, FOAM_NAME,
                         BUBBLE_KEY, ICD_KEY)


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def record_healing(context, request, healings):
    if not four_pieces(context) or not healings:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    amount = sum(h.healing.amount for h in healings)
    update = {'recorded': min(MAX_RECORD, state.recorded + amount)}
    effects = EquipmentEffects()
    if state.ready and not state.bubble:
        update.update(bubble=True, ready=False)
        effects.state_events += [
            StateEvent(source_id=identity, key=BUBBLE_KEY, operation='refresh', duration=BUBBLE_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=BUBBLE_INTERVAL)]
        explain(SOURCE, 'record', owner_id=identity, bubble='created', duration=BUBBLE_DURATION)
    explain(SOURCE, 'record', owner_id=identity, healing=amount, recorded=update['recorded'])
    effects.state_changes.append(StateChange(identity, SOURCE, state.model_copy(update=update)))
    return effects


def foam_damage(recorded):
    """泡沫爆炸的一次伤害：记录量的 90%，物理，只受抗性影响。"""
    return Skill(name=f'海染砗磲·{FOAM_NAME}', multiplier=0, element=Element.NONE,
                 fixed_damage=recorded * DAMAGE_RATIO / 100)


def pop_in_place(state):
    """泡沫结束：返回爆炸伤害（没有记录时为 None）并清空记录。"""
    damage = foam_damage(state.recorded) if state.bubble and state.recorded else None
    state.bubble, state.recorded = False, 0
    return damage


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.ready = True
        return None
    if key == BUBBLE_KEY:
        return pop_in_place(state)
    raise ValueError(f'Unknown Ocean-Hued Clam window: {key}')


def pop_bubble(request, source_id, *, explanation=None):
    """显式接口：泡沫持续时间结束；返回 ``(新请求, 爆炸伤害 Skill 或 None)``，伤害由调用方结算。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.equipment.models import EquipmentState
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.artifacts is None or member.artifacts.sets.get(KEY, 0) < 4:
            raise ValueError('Ocean-Hued Clam requires a four-piece holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        damage = pop_in_place(state)
        explain(SOURCE, 'burst', owner_id=source_id, damage=damage.fixed_damage if damage else 0)
        return updated, damage


def expire_icd(request, source_id):
    """显式接口：3.5 秒产生间隔结束；返回新请求。"""
    from gi_simulator.equipment.models import EquipmentState
    from gi_simulator.catalog.references import resolve_character_id
    source_id = resolve_character_id(source_id)
    updated = request.model_copy(deep=True)
    expire_in_place(updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE), ICD_KEY)
    return updated


class OceanHuedClam(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集；四件套泡沫在这里实现。"""

    def after_healing(self, context, request, healings):
        return record_healing(context, request, healings)
