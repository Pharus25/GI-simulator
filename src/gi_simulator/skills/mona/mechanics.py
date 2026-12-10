"""莫娜：水中幻愿、虚实流动、星命定轨泡影与星异、突破天赋与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/mona.json、constellations/mona.json（标准版，无魔女会被动）；
动作帧、重击前摇、虚影跳数与产球、泡影冻结延长与 1 帧后破裂、一命 1 帧延迟、二命 53 帧追击与六命叠层节奏
参考 gcsim。体力消耗、嘲讽、探索合成与一命冻结延长（游戏与 gcsim 均未生效）不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, DASH_NAME, BURST_NAME, A1_NAME, A4_NAME, C1_NAME,
                         C4_NAME, C6_NAME, BUBBLE_NAME, OMEN_NAME, BUBBLE_DURATION, A4_ER_TO_HYDRO, C1_REACTION_BONUS,
                         C1_DURATION, C4_CRIT_RATE, C6_BONUS_PER_STACK, DASH_PARAMS, SKILL_PARAMS)
from .models import MonaHitInputs, MonaState

ID = CHARACTER_ID
SOURCE = 'character:mona'
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'normal_attack_4')
BASIC_ATTACKS = (*NORMALS, 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')
SKILL_DOT_TICKS = 4
EXPIRY_KEYS = ('bubble', 'omen', 'c6')
C1_REACTIONS = frozenset((Reaction.VAPORIZE, Reaction.ELECTRO_CHARGED, Reaction.LUNAR_CHARGED,
                          Reaction.LUNAR_CRYSTALLIZE))


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'mona.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, MonaState())


def own_key(request, skill):
    """莫娜自己造成的伤害段的分量名；其他来源返回 None。"""
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


def parse_dash_frames(params):
    unknown = set(params) - DASH_PARAMS
    if unknown:
        raise ValueError(f'Mona dash does not accept parameters: {", ".join(sorted(unknown))}')
    extra = params.get('f', 0)
    if type(extra) is not int or extra < 0:
        raise ValueError('Mona dash f must be a nonnegative integer')
    return extra


def parse_skill_hold(params):
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Mona skill does not accept parameters: {", ".join(sorted(unknown))}')
    hold = params.get('hold', 0)
    if hold not in (0, 1):
        raise ValueError('Mona skill hold must be 0 or 1')
    return hold


def c1_effect(target_index):
    """构造一命 8 秒水元素相关反应增伤 AppliedEffect（作用于目标队员）。"""
    c1_origin = origin('c1')
    mods = [
        ReactionModifier(name=C1_NAME, origin=c1_origin, reactions=set(C1_REACTIONS),
                         damage_bonus=C1_REACTION_BONUS),
        ReactionModifier(name=C1_NAME, origin=c1_origin, reactions={Reaction.SWIRL}, elements={Element.HYDRO},
                         damage_bonus=C1_REACTION_BONUS),
    ]
    return AppliedEffect(
        source_id=ID, effect_id='mona.c1', target='member', target_index=target_index,
        duration=C1_DURATION, origin=c1_origin,
        buff=buff('c1', name=C1_NAME, reaction_modifiers=mods),
    )


def pop_bubble_in_place(state, effects):
    """打破泡影：清除泡影、开启星异并安排泡影破裂伤害（返回星异持续时间）。"""
    state.bubble = False
    state.omen = True
    duration = DEFINITION.named_parameter('omen_duration', state.omen_level)
    state_event(effects, 'bubble', 'clear')
    state_event(effects, 'omen', 'refresh', duration)
    effects.followups.append(FollowupAction(
        source_id=ID, skill=DEFINITION.damage('burst_explosion', state.omen_level, 'final'),
        phase='after_hit', reason=f'{BURST_NAME}·{BUBBLE_NAME}破裂'))
    record_rule('burst', True, f'{BUBBLE_NAME}破裂，开启{OMEN_NAME}', duration=duration)
    return duration


# ---- Buff 与命中后规则 -----------------------------------------------------------------------

def collect_buffs(request, index):
    """突破四（充能转水伤）、星异全队增伤、四命全队暴击率、六命重击增伤。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if member is None:
        return []
    cons = cons_of(member)
    result = []
    if index == own and member.character.ascension >= 4:
        result.append(buff('a4', name=A4_NAME, conversions=[StatConversion(
            source='energy_recharge', target='elemental_damage_bonus', element=Element.HYDRO, ratio=A4_ER_TO_HYDRO)]))
    if state is None:
        return result
    if state.bubble or state.omen:
        bonus = DEFINITION.named_parameter('omen_bonus', state.omen_level) * 100
        result.append(buff('omen', name=OMEN_NAME, damage_bonus=bonus))
        if cons >= 4:
            result.append(buff('c4', name=C4_NAME, crit_rate=C4_CRIT_RATE))
    if index == own and cons >= 6 and state.c6_stacks:
        result.append(buff('c6', name=f'{C6_NAME}×{state.c6_stacks}',
                           damage_bonus=C6_BONUS_PER_STACK * state.c6_stacks, damage_types=['charged']))
    return result


def after_hit(request, resolution, context, effects, health_events):
    """泡影施加与受击破裂（冻结时延长）、一命星异反应增伤、六命重击命中清零。"""
    if not context.hit:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    own_hit = own_key(request, resolution.skill)
    if own_hit == 'burst_bubble':
        state.bubble = True
        state_event(effects, 'bubble', 'refresh', BUBBLE_DURATION)
        record_rule('burst', True, f'施加{BUBBLE_NAME}', duration=BUBBLE_DURATION)
        return
    if own_hit == 'charged_attack' and state.c6_stacks:
        state.c6_stacks = 0
        state_event(effects, 'c6', 'clear')
        record_rule('c6', True, f'{C6_NAME}：重击命中，清除层数')
    hit_input = context.character_inputs.get(ID)
    if isinstance(hit_input, MonaHitInputs) and hit_input.frozen_before is not None:
        frozen = hit_input.frozen_before
    else:
        frozen = context.enemy_auras is not None and 'frozen' in context.enemy_auras
    defer_c1 = isinstance(hit_input, MonaHitInputs) and hit_input.defer_c1
    if state.bubble and not frozen:
        pop_bubble_in_place(state, effects)
    if cons_of(member) >= 1 and state.omen and not defer_c1:
        effects.applied_effects.append(c1_effect(request.caster_index))
        record_rule('c1', True, f'{C1_NAME}：命中{OMEN_NAME}敌人，水元素相关反应伤害提升',
                    bonus=C1_REACTION_BONUS, duration=C1_DURATION)


# ---- 状态与到期 ------------------------------------------------------------------------------

def expire_mona(request, key):
    """清除指定状态并返回新请求：``bubble``、``omen``、``c6``。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Mona effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'bubble':
        state.bubble = False
    elif key == 'omen':
        state.omen = False
    else:
        state.c6_stacks = 0
    record_rule('expire', True, f'莫娜状态到期：{key}')


# ---- 动作入口 --------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = request.action.params
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(key, level, 'final')]
    elif key == 'torrent':
        parse_dash_frames(params)
        effects.damages = [DEFINITION.damage('dash_wet', 1, 'final')]
        record_rule('torrent', True, f'施放{DASH_NAME}')
    elif key in ('skill', 'skill_hold'):
        if key == 'skill':
            parse_skill_hold(params)
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [*(DEFINITION.damage('skill_dot', level, 'final') for _ in range(SKILL_DOT_TICKS)),
                           DEFINITION.damage('skill_explosion', level, 'final')]
        record_rule('skill', True, f'施放{SKILL_NAME}', hold=key == 'skill_hold' or bool(params.get('hold', 0)))
    elif key == 'a1_explosion':
        if member.character.ascension < 1:
            raise ValueError('Mona a1_explosion requires Ascension 1')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('a1_explosion', level, 'final')]
        record_rule('a1', True, f'{A1_NAME}：自动虚影破裂')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.omen_level = level
        effects.damages = [DEFINITION.damage('burst_bubble', level, 'final')]
        record_rule('burst', True, f'施放{BURST_NAME}', burst_level=level)
    elif key == 'burst_explosion':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [DEFINITION.damage('burst_explosion', level, 'final')]
    else:
        raise ValueError(f'Unsupported Mona action: {key}')
    return effects
