"""狼牙：元素战技与元素爆发增伤、各自的暴击率叠层；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, STACK_DURATION, MAX_STACKS, STACK_INTERVAL, KEYS

LABELS = {'skill': '元素战技', 'burst': '元素爆发'}


def hit_buffs(context, request, skill, hit_context):
    kind = skill.damage_type
    if kind not in KEYS:
        return []
    meta, _, _, (bonus, skill_crit, burst_crit) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = [collected(Buff(name=f'{meta["name"]}·{LABELS[kind]}增伤', damage_bonus=bonus, damage_types=[kind]),
                       SOURCE, 'damage', owner_id=identity)]
    stacks = getattr(context.state.effect(SOURCE), kind)
    if stacks:
        per_stack = skill_crit if kind == 'skill' else burst_crit
        buffs.append(collected(Buff(name=f'{meta["name"]}·{LABELS[kind]}暴击率', crit_rate=per_stack * stacks,
                                    damage_types=[kind]), SOURCE, 'stacks', owner_id=identity))
    return buffs


def gain_stack(context, request, skill, result, hit_context):
    kind = skill.damage_type
    identity = context.character.id
    if kind not in KEYS or not hit_context.hit or context.off_field:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not getattr(state, f'{kind}_ready'):
        return EquipmentEffects()
    stacks_key, icd_key = KEYS[kind]
    new = state.model_copy(update={kind: min(MAX_STACKS, getattr(state, kind) + 1), f'{kind}_ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, damage_type=kind, stacks=getattr(new, kind))
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=stacks_key, operation='refresh', duration=STACK_DURATION),
                      StateEvent(source_id=identity, key=icd_key, operation='refresh', duration=STACK_INTERVAL)])


def expire_in_place(state, key):
    for kind, (stacks_key, icd_key) in KEYS.items():
        if key == stacks_key:
            setattr(state, kind, 0)
            return
        if key == icd_key:
            setattr(state, f'{kind}_ready', True)
            return
    raise ValueError(f'Unknown Wolf-Fang window: {key}')


def expire_wolf_fang(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'skill' / 'burst'（层数结束）或 'skill_icd' / 'burst_icd'（叠层间隔结束）；返回新请求。"""
    key = f'wolffang.{window}'
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key), label='Wolf-Fang',
                         explanation=explanation, window=window)


class WolfFang(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return hit_buffs(context, request, skill, hit_context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
