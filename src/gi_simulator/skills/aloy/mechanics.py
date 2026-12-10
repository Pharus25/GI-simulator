"""埃洛伊：快速射击、冰尘雪野（线圈 / 冰驰）、曙光预言与突破天赋；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/aloy.json、constellations/aloy.json；时序按 gcsim。
敌方攻击力降低（不模拟敌方伤害）、瞄准弱点必暴（同其余弓角色）以及突破三大世界不惊动小动物不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import NORMAL_KEYS
from .definition import (
    A1_DURATION,
    A1_NAME,
    A1_PARTY_ATK,
    A1_SELF_ATK,
    A4_CRYO_PER_STACK,
    A4_MAX_STACKS,
    A4_NAME,
    AIM_PARAMS,
    BURST_NAME,
    CHARACTER_ID,
    COIL_ICD,
    COIL_TERM,
    COIL_TRIGGER_STACKS,
    DEFAULT_BOMB_DELAY,
    DEFAULT_BOMBLET_COUNT,
    DEFAULT_SKILL_TRAVEL,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    RUSHING_ICE_DURATION,
    RUSHING_ICE_TERM,
    SKILL_NAME,
    SKILL_PARAMS,
)
from .models import AloyState

ID = CHARACTER_ID
SOURCE = 'character:aloy'
NORMALS = {f'normal_attack_{step}': (step, keys) for step, keys in NORMAL_KEYS.items()}
NORMAL_HITS = frozenset(key for keys in NORMAL_KEYS.values() for key in keys)
SKILL_HITS = frozenset(('freeze_bomb', 'chillwater_bomblet'))
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
EXPIRY_KEYS = ('coil_icd', 'coils', 'rushing_ice')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> AloyState | None:
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = AloyState()


def parse_travel(params) -> int:
    unknown = set(params) - NORMAL_PARAMS
    if unknown:
        raise ValueError(f'Aloy normal/aimed attack does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', DEFAULT_TRAVEL)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Aloy travel param must be a non-negative integer, got {travel!r}')
    return travel


def parse_aim_params(params) -> tuple[int, int]:
    """瞄准蓄力参数：``(hold, travel)``，默认 ``(1, 10)``。"""
    unknown = set(params) - AIM_PARAMS
    if unknown:
        raise ValueError(f'Aloy charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 1)
    travel = params.get('travel', DEFAULT_TRAVEL)
    if type(hold) is not int or hold not in (0, 1):
        raise ValueError(f'Aloy hold param must be 0 or 1, got {hold!r}')
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Aloy travel param must be a non-negative integer, got {travel!r}')
    return hold, travel


def parse_skill_params(params) -> tuple[int, int, int]:
    """元素战技参数：``(travel, bomblets, bomb_delay)``，默认 ``(5, 2, 0)``。"""
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Aloy skill does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', DEFAULT_SKILL_TRAVEL)
    bomblets = params.get('bomblets', DEFAULT_BOMBLET_COUNT)
    bomb_delay = params.get('bomb_delay', DEFAULT_BOMB_DELAY)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Aloy skill travel param must be a non-negative integer, got {travel!r}')
    if type(bomblets) is not int or bomblets < 0:
        raise ValueError(f'Aloy skill bomblets param must be a non-negative integer, got {bomblets!r}')
    if type(bomb_delay) is not int or bomb_delay < 0:
        raise ValueError(f'Aloy skill bomb_delay param must be a non-negative integer, got {bomb_delay!r}')
    return travel, bomblets, bomb_delay


def _skill_level(request: ActionRequest, member, state: AloyState) -> int:
    if state.skill_level is not None:
        return state.skill_level
    from gi_simulator.skills import team_skill_bonus
    base = member.talents.skill if member.talents is not None else 10
    return DEFINITION.talent_level('combat2', base, cons_of(member), 'base', team_bonus=team_skill_bonus(request))


def _a1_effects(request: ActionRequest, own_idx: int) -> list[AppliedEffect]:
    """突破一：获得线圈效果时，埃洛伊攻击力 +16%、其他队友攻击力 +8%，持续 10 秒。"""
    return [
        AppliedEffect(
            effect_id='aloy.a1', source_id=ID, target='member', target_index=i,
            duration=A1_DURATION, origin=origin('a1'),
            buff=_buff('a1', name=A1_NAME, attack_percent=A1_SELF_ATK if i == own_idx else A1_PARTY_ATK),
        )
        for i in range(len(request.party))
    ]


def advance_a4_stack(state: AloyState) -> bool:
    """冰驰期间每 1 秒提升 1 层突破四（至多 10 层 / 35% 冰元素伤害加成）。"""
    if not state.rushing_ice_active or state.a4_stacks >= A4_MAX_STACKS:
        return False
    state.a4_stacks += 1
    record_rule('a4', True, f'{A4_NAME}：冰元素伤害加成叠层',
                stacks=state.a4_stacks, bonus=A4_CRYO_PER_STACK * state.a4_stacks)
    return True


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    state = state_of(request)
    if state is None:
        state = AloyState()
        request.character_states[ID] = state

    if key in NORMALS:
        parse_travel(params)
        _, hit_keys = NORMALS[key]
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in hit_keys])

    if key == 'aimed_shot':
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage('aimed_shot', level, 'final')])

    if key == 'charged_attack':
        hold, _ = parse_aim_params(params)
        level = DEFINITION.action_level(request, 'combat1')
        comp = 'aimed_shot' if hold == 0 else 'charged_attack'
        return ActionEffects(damages=[DEFINITION.damage(comp, level, 'final')])

    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])

    if key == 'skill':
        _, bomblets, _ = parse_skill_params(params)
        skill_level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = skill_level
        damages = [DEFINITION.damage('freeze_bomb', skill_level, 'final')]
        damages.extend(DEFINITION.damage('chillwater_bomblet', skill_level, 'final') for _ in range(bomblets))
        record_rule('skill', True, f'施放{SKILL_NAME}', bomblets=bomblets, skill_level=skill_level)
        return ActionEffects(damages=damages)

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        record_rule('burst', True, f'施放{BURST_NAME}', burst_level=burst_level)
        return ActionEffects(damages=[DEFINITION.damage('burst', burst_level, 'final')])

    raise ValueError(f'Unknown Aloy action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """线圈 / 冰驰的普通攻击伤害加成（实时读取）与突破四的冰元素伤害加成（可锁面板）。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None or index != own_idx:
        return []
    buffs: list[Buff] = []
    skill_level = _skill_level(request, member, state)
    if state.rushing_ice_active:
        bonus = DEFINITION.named_parameter('rushing_ice_na_bonus', skill_level) * 100.0
        buffs.append(_buff('rushing_ice', name=f'{RUSHING_ICE_TERM}·普通攻击',
                           damage_bonus=bonus, damage_types=['normal']))
        if member.character.ascension >= 4 and state.a4_stacks > 0:
            cryo_bonus = A4_CRYO_PER_STACK * state.a4_stacks
            buffs.append(_buff('a4', name=f'{A4_NAME}×{state.a4_stacks}',
                               elemental_damage_bonus={Element.CRYO: cryo_bonus}))
    elif state.coils > 0:
        bonus = DEFINITION.named_parameter(f'coil_na_bonus_{state.coils}', skill_level) * 100.0
        buffs.append(_buff('coil', name=f'{COIL_TERM}×{state.coils}',
                           damage_bonus=bonus, damage_types=['normal']))
    return buffs


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """冰驰期间将埃洛伊的普通攻击伤害转为冰元素伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in NORMAL_HITS:
        return
    state = state_of(request)
    if state is None:
        return
    hit_input = context.character_inputs.get(ID)
    if hit_input is not None and hit_input.rushing_ice is not None:
        rushing = hit_input.rushing_ice
    else:
        rushing = state.rushing_ice_active
    if not rushing:
        return
    resolution.skill = resolution.skill.model_copy(update={
        'element': Element.CRYO,
        'name': f'{resolution.skill.name}（{RUSHING_ICE_TERM}）',
    })
    record_rule('rushing_ice', True, f'{RUSHING_ICE_TERM}：普通攻击转为冰元素伤害')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """冰尘弹或冷冻炸弹命中赋予 1 层线圈（0.1 秒间隔，冰驰期间不获得）、触发突破一，集满 4 层进入冰驰。"""
    if not context.hit:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in SKILL_HITS:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    if state.rushing_ice_active:
        record_rule('coil', False, f'处于{RUSHING_ICE_TERM}状态，无法获得{COIL_TERM}')
        return
    if not state.coil_icd_ready:
        record_rule('coil', False, f'{COIL_TERM}获取冷却中')
        return

    state.coil_icd_ready = False
    effects.state_events.append(StateEvent(
        source_id=ID, key='aloy.coil_icd', operation='refresh', duration=COIL_ICD,
    ))

    if member.character.ascension >= 1:
        effects.applied_effects.extend(_a1_effects(request, own_idx))
        record_rule('a1', True, f'{A1_NAME}：获得{COIL_TERM}，全队攻击力提高',
                    self_atk=A1_SELF_ATK, party_atk=A1_PARTY_ATK, duration=A1_DURATION)

    if state.coils + 1 >= COIL_TRIGGER_STACKS:
        state.coils = 0
        state.rushing_ice_active = True
        state.a4_stacks = 1 if member.character.ascension >= 4 else 0
        effects.state_events.append(StateEvent(
            source_id=ID, key='aloy.rushing_ice', operation='refresh', duration=RUSHING_ICE_DURATION,
        ))
        record_rule('coil', True, f'集满 {COIL_TRIGGER_STACKS} 层{COIL_TERM}，进入{RUSHING_ICE_TERM}',
                    duration=RUSHING_ICE_DURATION)
        if state.a4_stacks > 0:
            record_rule('a4', True, f'{A4_NAME}：进入{RUSHING_ICE_TERM}获得初始层数',
                        stacks=state.a4_stacks, bonus=A4_CRYO_PER_STACK)
    else:
        state.coils += 1
        record_rule('coil', True, f'获得{COIL_TERM}', stacks=state.coils)


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'coil_icd':
        state.coil_icd_ready = True
    elif window == 'coils':
        state.coils = 0
    elif window == 'rushing_ice':
        state.rushing_ice_active = False
        state.a4_stacks = 0
    else:
        raise ValueError(f'Unknown Aloy expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Aloy expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
