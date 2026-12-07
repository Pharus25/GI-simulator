"""华馆梦醒形骸记：「问答」层数提供防御力与岩元素伤害；二件套由 ARTIFACT_RULES 收集。

在场叠层同 gcsim ``OnEnemyDamage``：攻击者是装备者、装备者在场、岩元素、0.3 秒冷却就绪；满 4 层时仍重置损失计时。
后台每 3 秒叠层由按帧适配器（battle.py）推进；每次获得层数都把 6 秒损失计时刷新，到期损失一层并在仍有层数时再计 6 秒。
"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import (SOURCE, STACK_DEFENSE, STACK_GEO, MAX_STACKS, INTERVAL, DECAY_INTERVAL, ICD_KEY,
                         DECAY_KEY)


def collect_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    return [collected(Buff(name=f'华馆梦醒形骸记·问答×{stacks}', defense_percent=STACK_DEFENSE * stacks,
                           elemental_damage_bonus={Element.GEO: STACK_GEO * stacks}),
                      SOURCE, 'bonus', owner_id=context.character.id)]


def decay_event(identity):
    return StateEvent(source_id=identity, key=DECAY_KEY, operation='refresh', duration=DECAY_INTERVAL)


def gain_on_field(context, request, skill, result, hit_context):
    identity = context.character.id
    if skill.element != Element.GEO or not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'on_field_stack', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'on_field_stack', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'on_field_stack', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL), decay_event(identity)])


def expire_in_place(state, key):
    """ICD 到期恢复触发资格；损失计时到期失去一层，返回是否仍有层数（需要继续计时）。"""
    if key == ICD_KEY:
        state.ready = True
        return False
    if key == DECAY_KEY:
        state.stacks = max(0, state.stacks - 1)
        explain(SOURCE, 'decay', stacks=state.stacks)
        return state.stacks > 0
    raise ValueError(f'Unknown Husk of Opulent Dreams window: {key}')


class HuskOfOpulentDreams(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_on_field(context, request, skill, result, hit_context)
