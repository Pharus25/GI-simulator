"""温迪：高天之歌、风神之诗与元素转化、暴风之眼及命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/venti.json、constellations/venti.json；时序按 gcsim。
本地描述为原版技能（不含 7.2 飓风箭等改动）。单目标下聚怪、击飞滞空额外降抗（二命）、突破一上升气流与
突破三滑翔体力不模拟（同 gcsim）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .actions import NORMAL_KEYS
from .definition import (CHARACTER_ID, DEFINITION, ABSORB_ELEMENTS, SKILL_NAME, BURST_NAME, A4_NAME,
                         C1_NAME, C2_NAME, C4_NAME, C6_NAME, BURST_DURATION, A4_ENERGY, C1_RATIO,
                         C1_EXTRA_ARROWS, C2_SHRED, C2_DURATION, C4_ANEMO_BONUS, C4_DURATION,
                         C6_SHRED, C6_DURATION, DEFAULT_TRAVEL)
from .models import VentiState

ID = CHARACTER_ID
SOURCE = 'character:venti'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
EXPIRY_KEYS = ('burst', 'c4')
ELEMENT_MAP = {'pyro': Element.PYRO, 'hydro': Element.HYDRO, 'electro': Element.ELECTRO, 'cryo': Element.CRYO}
ELEMENT_LABELS = {'pyro': '火', 'hydro': '水', 'electro': '雷', 'cryo': '冰'}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def state_of(request):
    return request.character_states.get(ID)


def record_rule(mechanism, triggered, reason, **details):
    emit_trace(mechanism, SOURCE, status='triggered' if triggered else 'skipped', reason=reason,
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def initialize_state(request):
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = VentiState()


def parse_hold(params, *, default=0) -> bool:
    value = params.get('hold', default)
    if value not in (0, 1):
        raise ValueError(f'venti hold param must be 0 or 1, got {value!r}')
    return bool(value)


def parse_travel(params) -> int:
    value = params.get('travel', DEFAULT_TRAVEL)
    if not isinstance(value, int) or value < 0:
        raise ValueError(f'venti travel param must be a non-negative integer, got {value!r}')
    return value


def absorb_in_place(state: VentiState, element: str) -> bool:
    if element not in ABSORB_ELEMENTS:
        raise ValueError(f'Venti burst absorption must be one of {ABSORB_ELEMENTS}, got {element!r}')
    if not state.burst_active or state.burst_absorb is not None:
        return False
    state.burst_absorb = element
    record_rule('burst', True, f'{BURST_NAME}发生元素转化', element=element)
    return True


def absorb_element(request: ActionRequest, element: str) -> ActionRequest:
    updated = request.model_copy(deep=True)
    initialize_state(updated)
    absorb_in_place(updated.character_states[ID], element)
    return updated


def a4_energy_events(request: ActionRequest) -> list[EnergyEvent]:
    _, member = owner(request)
    state = state_of(request)
    if member is None or member.character.ascension < 4:
        return []
    events = [EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=A4_ENERGY, reason=A4_NAME)]
    absorbed = state.burst_absorb if state is not None else None
    if absorbed is not None:
        target_elem = ELEMENT_MAP[absorbed]
        for m in request.party:
            if m.character.id != ID and m.character.element == target_elem:
                events.append(EnergyEvent(
                    kind='direct_energy', source_id=ID, target_id=m.character.id, amount=A4_ENERGY, reason=A4_NAME))
    record_rule('a4', True, f'{A4_NAME}：暴风之眼结束恢复元素能量', absorbed=absorbed,
                recipients=[e.target_id for e in events])
    return events


def c2_effect() -> AppliedEffect:
    buff = register_buff_source(
        Buff(name=C2_NAME, elemental_resistance_shred={Element.ANEMO: C2_SHRED, Element.NONE: C2_SHRED}),
        SOURCE, f'{SOURCE}.c2', owner_id=ID)
    return AppliedEffect(effect_id='venti.c2', source_id=ID, target='enemy', buff=buff, duration=C2_DURATION)


def c6_effect(element: Element, suffix: str) -> AppliedEffect:
    label = '风' if element == Element.ANEMO else ELEMENT_LABELS.get(suffix, suffix)
    buff = register_buff_source(
        Buff(name=f'{C6_NAME}·{label}', elemental_resistance_shred={element: C6_SHRED}),
        SOURCE, f'{SOURCE}.c6', owner_id=ID)
    return AppliedEffect(effect_id=f'venti.c6.{suffix}', source_id=ID, target='enemy', buff=buff, duration=C6_DURATION)


def _c1_arrows(comp: str, level: int, mode: str, cons: int):
    primary = DEFINITION.damage(comp, level, mode)
    if cons < 1:
        return [primary]
    record_rule('c1', True, f'{C1_NAME}：额外发射两枚分裂箭', ratio=C1_RATIO)
    return [primary, *(DEFINITION.damage(f'{comp}_c1', level, mode) for _ in range(C1_EXTRA_ARROWS))]


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, level, mode, params = action.key, action.level, action.level_mode, action.params
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = state_of(request)
    if state is None:
        state = VentiState()
        request.character_states[ID] = state
    if key in NORMALS:
        parse_travel(params)
        return ActionEffects(damages=[DEFINITION.damage(name, level, mode) for name in NORMALS[key]])
    if key == 'aimed_shot':
        parse_travel(params)
        return ActionEffects(damages=_c1_arrows('aimed_shot', level, mode, cons))
    if key == 'charged_attack':
        parse_travel(params)
        comp = 'charged_attack' if parse_hold(params, default=1) else 'aimed_shot'
        return ActionEffects(damages=_c1_arrows(comp, level, mode, cons))
    if key in PLUNGES:
        return ActionEffects(damages=[DEFINITION.damage(key, level, mode)])
    if key == 'skill':
        comp = 'skill_hold' if parse_hold(params, default=0) else 'skill'
        record_rule('skill', True, f'{SKILL_NAME}（{"长按" if comp == "skill_hold" else "点按"}）')
        return ActionEffects(damages=[DEFINITION.damage(comp, level, mode)])
    if key == 'skill_hold':
        record_rule('skill', True, f'{SKILL_NAME}（长按）')
        return ActionEffects(damages=[DEFINITION.damage('skill_hold', level, mode)])
    if key == 'burst':
        state.burst_active = True
        state.burst_absorb = None
        record_rule('burst', True, f'施放{BURST_NAME}', duration=BURST_DURATION)
        return ActionEffects(
            state_events=[StateEvent(source_id=ID, key='venti.burst', operation='refresh', duration=BURST_DURATION)])
    if key == 'burst_dot':
        return ActionEffects(damages=[DEFINITION.damage('burst_dot', level, mode)])
    if key == 'burst_absorb':
        if state.burst_absorb is None:
            raise ValueError('Venti burst_absorb requires an absorbed element on VentiState.burst_absorb')
        dmg = DEFINITION.damage('burst_absorb', level, mode).model_copy(update={'element': ELEMENT_MAP[state.burst_absorb]})
        return ActionEffects(damages=[dmg])
    raise ValueError(f'Unknown Venti action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """四命：温迪在场上获取元素微粒或晶球后，获得 25% 风元素伤害加成，持续 10 秒。"""
    if request.party[index].character.id != ID:
        return []
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or cons_of(member) < 4 or not state.c4_active:
        return []
    return [register_buff_source(
        Buff(name=C4_NAME, elemental_damage_bonus={Element.ANEMO: C4_ANEMO_BONUS}),
        SOURCE, f'{SOURCE}.c4', owner_id=ID)]


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if not context.hit:
        return
    _, member = owner(request)
    if member is None:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    cons = cons_of(member)
    if source.key in ('skill', 'skill_hold') and cons >= 2:
        effects.applied_effects.append(c2_effect())
        record_rule('c2', True, f'{C2_NAME}：降低敌人风元素与物理抗性', shred=C2_SHRED, duration=C2_DURATION)
    elif source.key == 'burst_dot' and cons >= 6:
        effects.applied_effects.append(c6_effect(Element.ANEMO, 'anemo'))
        record_rule('c6', True, f'{C6_NAME}：降低敌人风元素抗性', shred=C6_SHRED, duration=C6_DURATION)
    elif source.key == 'burst_absorb' and cons >= 6:
        elem = resolution.skill.element
        suffix = elem.name.lower()
        effects.applied_effects.append(c6_effect(elem, suffix))
        record_rule('c6', True, f'{C6_NAME}：降低敌人转化元素抗性', element=suffix, shred=C6_SHRED, duration=C6_DURATION)


def trigger_c4(request: ActionRequest) -> ActionRequest:
    updated = request.model_copy(deep=True)
    initialize_state(updated)
    updated.character_states[ID].c4_active = True
    return updated


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'burst':
        state.burst_active = False
    elif window == 'c4':
        state.c4_active = False
    else:
        raise ValueError(f'Unknown Venti expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Venti expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
