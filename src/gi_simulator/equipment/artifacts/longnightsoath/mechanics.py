"""长夜之誓：下落攻击 / 重击 / 元素战技命中叠永照的流辉，每层提升下落攻击伤害；二件套由 ARTIFACT_RULES 收集。

gcsim ``OnEnemyDamage``：攻击者为装备者且在场，按攻击类型取 1 / 2 / 2 层与各自的 1 秒冷却；层数为 5 个独立计时的
槽位，满时替换开始最早的一层。层数在伤害之后加入，从下一次命中起生效，对应本项目的 ``on_hit``。
所有层持续时间相同，按获得顺序轮换槽位即等于替换最早的一层。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, STACK_BONUS, MAX_STACKS, STACK_DURATION, INTERVAL, STACKS_BY_TYPE, EFFECT_NAME

STACK_PREFIX = 'longnightsoath.stack'
ICD_PREFIX = 'longnightsoath.icd.'


def slot_key(slot):
    return f'{STACK_PREFIX}{slot}'


def collect_buffs(context):
    stacks = sum(context.state.effect(SOURCE).slots)
    if not stacks:
        return []
    return [collected(Buff(name=f'长夜之誓·{EFFECT_NAME}×{stacks}', damage_bonus=STACK_BONUS * stacks,
                           damage_types=['plunge']), SOURCE, 'bonus', owner_id=context.character.id)]


def gain_stacks(context, request, skill, result, hit_context):
    identity = context.character.id
    count = STACKS_BY_TYPE.get(skill.damage_type)
    if count is None or not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    ready = f'{skill.damage_type}_ready'
    if not getattr(state, ready):
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='cooldown_not_ready',
                attack=skill.damage_type)
        return EquipmentEffects()
    slots, slot = list(state.slots), state.next_slot
    events = [StateEvent(source_id=identity, key=ICD_PREFIX + skill.damage_type, operation='refresh', duration=INTERVAL)]
    for _ in range(count):
        slots[slot] = True
        events.append(StateEvent(source_id=identity, key=slot_key(slot), operation='refresh', duration=STACK_DURATION))
        slot = (slot + 1) % MAX_STACKS
    explain(SOURCE, 'stacks', owner_id=identity, attack=skill.damage_type, gained=count, stacks=sum(slots))
    new = state.model_copy(update={'slots': slots, 'next_slot': slot, ready: False})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events)


def expire_in_place(state, key):
    if key.startswith(ICD_PREFIX):
        setattr(state, f'{key.removeprefix(ICD_PREFIX)}_ready', True)
    elif key.startswith(STACK_PREFIX):
        slots = list(state.slots)
        slots[int(key.removeprefix(STACK_PREFIX))] = False
        state.slots = slots
    else:
        raise ValueError(f"Unknown Long Night's Oath window: {key}")


class LongNightsOath(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stacks(context, request, skill, result, hit_context)
