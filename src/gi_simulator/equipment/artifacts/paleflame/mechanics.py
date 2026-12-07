"""苍白之火：战技命中叠层，层数提供攻击力、满层时物理伤害翻倍；二件套由 ARTIFACT_RULES 收集。

gcsim 在 ``OnEnemyDamage`` 时检查：攻击者是装备者、装备者在场、攻击为元素战技、0.3 秒冷却就绪；之后层数加一并把 7 秒
的增益整体刷新（到期后从 0 层重新叠）。增益在本次伤害之后加入，因此从下一次命中起生效，对应本项目的 ``on_hit``。
"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, PHYSICAL_BONUS, STACK_ATTACK, MAX_STACKS, STACK_DURATION, INTERVAL

STACK_KEY = 'paleflame.stacks'
ICD_KEY = 'paleflame.icd'


def collect_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    bonus = {Element.NONE: PHYSICAL_BONUS} if stacks == MAX_STACKS else {}
    return [collected(Buff(name=f'苍白之火×{stacks}', attack_percent=STACK_ATTACK * stacks, elemental_damage_bonus=bonus),
                      SOURCE, 'bonus', owner_id=context.character.id)]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    if skill.damage_type != 'skill' or not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=STACK_DURATION),
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Pale Flame window: {key}')


class PaleFlame(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
