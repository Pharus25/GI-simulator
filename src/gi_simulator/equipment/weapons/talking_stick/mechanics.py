"""聊聊棒：承受火元素附着后攻击力提升，承受水冰雷草元素附着后全元素伤害加成提升（各自 12 秒限频）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import SelfAuraEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ATTACK_ICD_KEY,
    ATTACK_WINDOW_KEY,
    BUFF_DURATION,
    ELEMENTAL_ICD_KEY,
    ELEMENTAL_WINDOW_KEY,
    ICD_DURATION,
    KEY,
    OTHER_ELEMENTS,
    PYRO_ELEMENTS,
    SOURCE,
)

# 效果名 -> (触发元素, 状态字段前缀, 增益窗口键, 限频键)
EFFECTS = {
    'attack': (PYRO_ELEMENTS, 'attack', ATTACK_WINDOW_KEY, ATTACK_ICD_KEY),
    'elemental': (OTHER_ELEMENTS, 'elemental', ELEMENTAL_WINDOW_KEY, ELEMENTAL_ICD_KEY),
}


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, (attack_percent, elemental_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.attack_active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·火元素', attack_percent=attack_percent),
                               SOURCE, 'attack', owner_id=identity))
    if state.elemental_active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·水冰雷草元素', all_elemental_damage_bonus=elemental_bonus),
                               SOURCE, 'elemental', owner_id=identity))
    return buffs


def on_self_aura(context, request, event):
    identity = context.character.id
    if not isinstance(event, SelfAuraEvent) or event.target_id != identity:
        return EquipmentEffects()
    name = next((n for n, e in EFFECTS.items() if event.element in e[0]), None)
    if name is None:
        return EquipmentEffects()
    _, prefix, window_key, icd_key = EFFECTS[name]
    state = context.state.effect(SOURCE)
    if not getattr(state, f'{prefix}_ready'):
        observe(SOURCE, name, owner_id=identity, reason='cooldown_not_ready', element=event.element)
        return EquipmentEffects()
    new_state = state.model_copy(update={f'{prefix}_active': True, f'{prefix}_ready': False})
    explain(SOURCE, name, owner_id=identity, element=event.element, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=window_key, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=icd_key, operation='refresh', duration=ICD_DURATION),
        ],
    )


def expire_in_place(state, key):
    for _, prefix, window_key, icd_key in EFFECTS.values():
        if key == window_key:
            setattr(state, f'{prefix}_active', False)
            return
        if key == icd_key:
            setattr(state, f'{prefix}_ready', True)
            return
    raise ValueError(f'Unknown Talking Stick window: {key}')


WINDOWS = {
    'attack': ATTACK_WINDOW_KEY, 'attack_icd': ATTACK_ICD_KEY,
    'elemental': ELEMENTAL_WINDOW_KEY, 'elemental_icd': ELEMENTAL_ICD_KEY,
}


def expire_talking_stick(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'attack'、'attack_icd'、'elemental' 或 'elemental_icd'；返回新请求。"""
    key = WINDOWS.get(window, window)
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Talking Stick', explanation=explanation, window=window)


class TalkingStick(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_self_aura(context, request, event)
