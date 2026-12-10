"""宵宫：烟火打扬、焰硝庭火舞（炽焰箭）、琉金云间草（琉金火光）、突破天赋与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yoimiya.json、constellations/yoimiya.json；时序按 gcsim。
单目标模型下敌人不会被击败、角色不会倒下，因此琉金火光转移、倒下解除、一命击败敌人提高攻击力 20% 以及
突破三尘歌壶材料返还不模拟；瞄准弱点必暴不模拟（同其余弓角色）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import NORMAL_KEYS
from .definition import (
    A1_DURATION,
    A1_MAX_STACKS,
    A1_NAME,
    A1_PYRO_PER_STACK,
    A4_BASE_ATK,
    A4_DURATION,
    A4_NAME,
    A4_PER_STACK_ATK,
    AIM_PARAMS,
    AUROUS_BLAZE_ICD,
    AUROUS_BLAZE_TERM,
    BLAZING_ARROW_TERM,
    BURST_DURATION,
    BURST_NAME,
    C1_DURATION_EXTENSION,
    C1_NAME,
    C2_DURATION,
    C2_NAME,
    C2_PYRO_BONUS,
    C4_CD_REDUCTION,
    C4_NAME,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_KINDLING_TRAVEL,
    DEFAULT_TRAVEL,
    DEFINITION,
    KINDLING_ARROW_TERM,
    NIWABI_TERM,
    NORMAL_PARAMS,
    SKILL_ACTIVE_FRAMES,
    SKILL_DURATION,
    SKILL_NAME,
)
from .models import YoimiyaState

ID = CHARACTER_ID
SOURCE = 'character:yoimiya'
NORMALS = {f'normal_attack_{step}': (step, keys) for step, keys in NORMAL_KEYS.items()}
NORMAL_HITS = frozenset(key for keys in NORMAL_KEYS.values() for key in keys)
C6_KINDLING_HITS = frozenset(f'c6_kindling_{step}' for step in NORMAL_KEYS)
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
AUROUS_BLAZE_TRIGGER_TYPES = frozenset(('normal', 'charged', 'plunge', 'skill', 'burst'))
EXPIRY_KEYS = ('skill', 'a1', 'aurous_blaze', 'aurous_blaze_icd')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> YoimiyaState | None:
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
        request.character_states[ID] = YoimiyaState()


def parse_travel(params) -> int:
    unknown = set(params) - NORMAL_PARAMS
    if unknown:
        raise ValueError(f'Yoimiya normal/aimed attack does not accept parameters: {", ".join(sorted(unknown))}')
    travel = params.get('travel', DEFAULT_TRAVEL)
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Yoimiya travel param must be a non-negative integer, got {travel!r}')
    return travel


def parse_aim_params(params) -> tuple[int, int, int]:
    """瞄准蓄力参数：``(hold, travel, kindling_travel)``，默认 ``(1, 10, 30)``。"""
    unknown = set(params) - AIM_PARAMS
    if unknown:
        raise ValueError(f'Yoimiya charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 1)
    travel = params.get('travel', DEFAULT_TRAVEL)
    kindling_travel = params.get('kindling_travel', DEFAULT_KINDLING_TRAVEL)
    if type(hold) is not int or not 0 <= hold <= 4:
        raise ValueError(f'Yoimiya hold param must be 0..4, got {hold!r}')
    if type(travel) is not int or travel < 0:
        raise ValueError(f'Yoimiya travel param must be a non-negative integer, got {travel!r}')
    if type(kindling_travel) is not int or kindling_travel < 0:
        raise ValueError(f'Yoimiya kindling_travel param must be a non-negative integer, got {kindling_travel!r}')
    return hold, travel, kindling_travel


def effective_aim_hold(hold: int, state: YoimiyaState | None) -> int:
    """庭火焰硝持续期间二段蓄力无法产生焰硝矢（hold >= 2 降为满蓄力 1 段）。"""
    if hold >= 2 and state is not None and state.skill_active:
        return 1
    return hold


def a4_effects(request: ActionRequest, a1_stacks: int) -> list[AppliedEffect]:
    """突破四：施放琉金云间草后的 15 秒内，其余队友攻击力提高 10% + 1% × 袖火百景图层数。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or member.character.ascension < 4:
        return []
    stacks = max(0, min(A1_MAX_STACKS, a1_stacks))
    bonus = A4_BASE_ATK + A4_PER_STACK_ATK * stacks
    record_rule('a4', True, f'{A4_NAME}：队伍中其他角色攻击力提高', bonus=bonus, stacks=stacks, duration=A4_DURATION)
    return [
        AppliedEffect(
            effect_id='yoimiya.a4', source_id=ID, target='member', target_index=i,
            duration=A4_DURATION, origin=origin('a4'),
            buff=_buff('a4', name=A4_NAME, attack_percent=bonus),
        )
        for i in range(len(request.party)) if i != own_idx
    ]


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = state_of(request)
    if state is None:
        state = YoimiyaState()
        request.character_states[ID] = state

    if key in NORMALS:
        parse_travel(params)
        step, hit_keys = NORMALS[key]
        level = DEFINITION.action_level(request, 'combat1')
        effects = ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in hit_keys])
        if cons >= 6 and state.skill_active:
            char_input = request.character_inputs.get(ID)
            if char_input is not None and char_input.c6_extra_arrow:
                c6_skill = DEFINITION.damage(f'c6_kindling_{step}', level, 'final')
                effects.followups.append(FollowupAction(
                    source_id=ID, reason=C6_NAME, phase='after_cast', skill=c6_skill,
                ))
                record_rule('c6', True, f'{C6_NAME}：额外发射一枚{BLAZING_ARROW_TERM}', step=step)
        return effects

    if key == 'aimed_shot':
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage('aimed_shot', level, 'final')])

    if key == 'charged_attack':
        hold, _, _ = parse_aim_params(params)
        level = DEFINITION.action_level(request, 'combat1')
        if hold == 0:
            return ActionEffects(damages=[DEFINITION.damage('aimed_shot', level, 'final')])
        damages = [DEFINITION.damage('charged_attack', level, 'final')]
        eff_hold = effective_aim_hold(hold, state)
        if hold >= 2 and eff_hold < 2:
            record_rule('aimed', False, f'{NIWABI_TERM}期间二段蓄力无法产生{KINDLING_ARROW_TERM}')
        elif eff_hold >= 2:
            count = eff_hold - 1
            damages.extend(DEFINITION.damage('kindling_arrow', level, 'final') for _ in range(count))
            record_rule('aimed', True, f'二段蓄力发射{KINDLING_ARROW_TERM}', count=count)
        return ActionEffects(damages=damages)

    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])

    if key == 'skill':
        state.skill_active = True
        state.skill_level = DEFINITION.action_level(request, 'combat2')
        duration = SKILL_ACTIVE_FRAMES / 60 if state.battle_managed else SKILL_DURATION
        record_rule('skill', True, f'施放{SKILL_NAME}，进入{NIWABI_TERM}', duration=duration)
        return ActionEffects(state_events=[StateEvent(
            source_id=ID, key='yoimiya.skill', operation='refresh', duration=duration,
        )])

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        state.aurous_blaze_level = burst_level
        effects = ActionEffects(damages=[DEFINITION.damage('burst', burst_level, 'final')])
        record_rule('burst', True, f'施放{BURST_NAME}', burst_level=burst_level)
        if not state.battle_managed:
            effects.applied_effects.extend(a4_effects(request, state.a1_stacks))
        return effects

    if key == 'aurous_blaze':
        burst_level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[DEFINITION.damage('aurous_blaze', burst_level, 'final')])

    raise ValueError(f'Unknown Yoimiya action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """突破一：袖火百景图每层为宵宫提供 2% 火元素伤害加成（至多 10 层 / 20%）。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None or index != own_idx or not state.a1_stacks:
        return []
    bonus = A1_PYRO_PER_STACK * state.a1_stacks
    return [_buff('a1', name=f'{A1_NAME}×{state.a1_stacks}', elemental_damage_bonus={Element.PYRO: bonus})]


def _skill_level(request: ActionRequest, member, state: YoimiyaState) -> int:
    if state.skill_level is not None:
        return state.skill_level
    from gi_simulator.skills import team_skill_bonus
    base = member.talents.skill if member.talents is not None else 10
    return DEFINITION.talent_level('combat2', base, cons_of(member), 'base', team_bonus=team_skill_bonus(request))


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """焰硝庭火舞：庭火焰硝期间普通攻击转为火元素炽焰箭并乘以战技倍率系数；六命额外炽焰箭同样乘以战技倍率系数。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    if source.key in C6_KINDLING_HITS:
        ratio = DEFINITION.named_parameter('blazing_arrow_ratio', _skill_level(request, member, state))
        resolution.talent_multiplier *= ratio
        return
    if source.key not in NORMAL_HITS:
        return
    hit_input = context.character_inputs.get(ID)
    if hit_input is not None and hit_input.blazing_arrow is not None:
        blazing = hit_input.blazing_arrow
    else:
        blazing = state.skill_active
    if not blazing:
        return
    ratio = DEFINITION.named_parameter('blazing_arrow_ratio', _skill_level(request, member, state))
    resolution.talent_multiplier *= ratio
    resolution.skill = resolution.skill.model_copy(update={
        'element': Element.PYRO,
        'name': f'{resolution.skill.name}（{BLAZING_ARROW_TERM}）',
    })
    record_rule('skill', True, f'{BLAZING_ARROW_TERM}：普通攻击转为火元素并提高倍率', ratio=ratio)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """爆发命中施加琉金火光；突破一叠层；二命火伤暴击提升 25% 火元素伤害。"""
    if not context.hit:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    cons = cons_of(member)

    if source.key == 'burst':
        duration = BURST_DURATION + (C1_DURATION_EXTENSION if cons >= 1 else 0.0)
        state.aurous_blaze_active = True
        state.aurous_blaze_icd_ready = True
        effects.state_events.append(StateEvent(
            source_id=ID, key='yoimiya.aurous_blaze', operation='refresh', duration=duration,
        ))
        effects.state_events.append(StateEvent(
            source_id=ID, key='yoimiya.aurous_blaze_icd', operation='clear',
        ))
        record_rule('burst', True, f'{BURST_NAME}命中，敌人附上{AUROUS_BLAZE_TERM}', duration=duration)
        if cons >= 1:
            record_rule('c1', True, f'{C1_NAME}：{AUROUS_BLAZE_TERM}持续时间延长', duration=duration)

    if (
        member.character.ascension >= 1
        and state.skill_active
        and request.active_index == own_idx
        and resolution.skill.damage_type == 'normal'
    ):
        state.a1_stacks = min(A1_MAX_STACKS, state.a1_stacks + 1)
        effects.state_events.append(StateEvent(
            source_id=ID, key='yoimiya.a1', operation='refresh', duration=A1_DURATION,
        ))
        record_rule('a1', True, f'{A1_NAME}：获得火元素伤害加成层数', stacks=state.a1_stacks, duration=A1_DURATION)

    if cons >= 2 and resolution.skill.element == Element.PYRO and context.critical:
        effects.applied_effects.append(AppliedEffect(
            effect_id='yoimiya.c2', source_id=ID, target='member', target_index=own_idx,
            duration=C2_DURATION, origin=origin('c2'),
            buff=_buff('c2', name=C2_NAME, elemental_damage_bonus={Element.PYRO: C2_PYRO_BONUS}),
        ))
        record_rule('c2', True, f'{C2_NAME}：火元素伤害暴击，获得火元素伤害加成',
                    bonus=C2_PYRO_BONUS, duration=C2_DURATION)


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """除宵宫外队友的普攻/重击/下落/战技/爆发命中受琉金火光影响的敌人时引发爆炸（每 2 秒一次）；四命减少战技冷却。"""
    if event.source_id == ID:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.aurous_blaze_active:
        return
    if event.skill.damage_type not in AUROUS_BLAZE_TRIGGER_TYPES:
        return
    if not state.aurous_blaze_icd_ready:
        record_rule('burst', False, f'{AUROUS_BLAZE_TERM}爆炸冷却中')
        return
    state.aurous_blaze_icd_ready = False
    effects.state_events.append(StateEvent(
        source_id=ID, key='yoimiya.aurous_blaze_icd', operation='refresh', duration=AUROUS_BLAZE_ICD,
    ))
    effects.followups.append(FollowupAction(
        source_id=ID, reason=AUROUS_BLAZE_TERM, phase='after_hit',
        skill=DEFINITION.damage('aurous_blaze', state.aurous_blaze_level, 'final'),
    ))
    record_rule('burst', True, f'{AUROUS_BLAZE_TERM}引发爆炸', trigger_source=event.source_id)
    if cons_of(member) >= 4:
        effects.state_events.append(StateEvent(
            source_id=ID, key='yoimiya.c4_cd_reduce', operation='activate',
        ))
        record_rule('c4', True, f'{C4_NAME}：{SKILL_NAME}冷却时间减少', seconds=C4_CD_REDUCTION)


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'skill':
        state.skill_active = False
    elif window == 'a1':
        state.a1_stacks = 0
    elif window == 'aurous_blaze':
        state.aurous_blaze_active = False
    elif window == 'aurous_blaze_icd':
        state.aurous_blaze_icd_ready = True
    else:
        raise ValueError(f'Unknown Yoimiya expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Yoimiya expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
