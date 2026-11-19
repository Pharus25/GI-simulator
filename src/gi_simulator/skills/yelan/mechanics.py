"""夜兰：动作效果、玄掷玲珑、破局与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yelan.json、constellations/yelan.json。
单目标：络命丝只标记一名敌人。战技命中获得破局的 34% 概率由调用方（显式接口）
或按帧战斗的随机数决定；协同攻击的触发时机与限频同理。
"""
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .buffs import a1_hp, a4_damage, c4_hp
from .definition import (CHARACTER_ID, DEFINITION, A1_HP_BONUS, A4_INITIAL, A4_PER_SECOND, A4_MAX, C2_INTERVAL,
                         C4_HP_PER_MARK, C4_MAX_MARKS, C4_DURATION, C6_MULTIPLIER, C6_ARROWS, C6_DURATION,
                         THROW_HITS, MARKED_ENEMIES)
from .models import YelanState, A4_MAX_SECONDS

ID = CHARACTER_ID
SOURCE = 'character:yelan'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4', 'normal_attack_4'),
    'aimed_shot': ('aimed_shot',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
# 六命运筹帷幄：普通攻击每段的箭矢数（第四段两支）。
MASTERMIND_ARROWS = {f'mastermind_normal_attack_{n}': len(BASIC_ATTACKS[f'normal_attack_{n}']) for n in range(1, 5)}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'yelan.{key}', operation=operation,
                                           duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, YelanState())
    if not isinstance(state, YelanState):
        raise ValueError('Invalid Yelan state')
    cons = cons_of(member)
    if state.c4_marks and cons < 4:
        raise ValueError('Yelan C4 marks require constellation 4')
    if state.mastermind_arrows and cons < 6:
        raise ValueError('Mastermind requires constellation 6')


# ---- 元素爆发 -------------------------------------------------------------------------

def start_burst(state, effects, level, cons):
    """重新施放会移除原有的突破四效果并重新计时。"""
    state.burst_active = True
    state.burst_level = level
    state.a4_seconds = 0
    duration = DEFINITION.named_parameter('burst_duration', level)
    record_rule('burst_start', True, '凝聚玄掷玲珑', duration=duration)
    state_event(effects, 'burst', 'refresh', duration)
    if cons >= 6:
        state.mastermind_arrows = C6_ARROWS
        record_rule('c6_mastermind', True, '进入运筹帷幄', arrows=C6_ARROWS)
        state_event(effects, 'mastermind', 'refresh', C6_DURATION)


def a4_bonus(seconds):
    return min(A4_MAX, A4_INITIAL + A4_PER_SECOND * seconds)


def advance_a4(request, seconds: int):
    """显式接口：调用方确认玄掷玲珑已存在的整秒数增加，返回新请求。"""
    if type(seconds) is not int or seconds < 0:
        raise ValueError('seconds must be a nonnegative integer')
    request = request.model_copy(deep=True)
    state = request.character_states[ID]
    if state.burst_active:
        state.a4_seconds = min(A4_MAX_SECONDS, state.a4_seconds + seconds)
    return request


# ---- 命中修正与命中后 -----------------------------------------------------------------

def apply_mastermind(request, resolution, context, effects):
    """六命：运筹帷幄的破局矢造成破局矢 156% 的伤害。"""
    if request.party[request.caster_index].character.id != ID:
        return
    if getattr(request.action, 'key', '') not in MASTERMIND_ARROWS:
        return
    resolution.talent_multiplier *= C6_MULTIPLIER
    record_rule('c6_mastermind', True, '运筹帷幄破局矢伤害提高', multiplier=C6_MULTIPLIER)


def after_own_hit(request, resolution, context, effects, health_events):
    """四命：络命丝爆发命中时按标记数提高全队生命值上限。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key != 'skill'):
        return
    _, member = owner(request)
    if cons_of(member) < 4:
        return
    state = request.character_states[ID]
    state.c4_marks = min(C4_MAX_MARKS, state.c4_marks + MARKED_ENEMIES)
    record_rule('c4_hp', True, '络命丝标记提高全队生命值上限', marks=state.c4_marks)
    state_event(effects, 'c4', 'refresh', C4_DURATION)


# ---- Buff ------------------------------------------------------------------------------

def collect_buffs(request, index):
    """突破一生命值、突破四当前场上角色增伤、四命全队生命值；只读查询。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    ascension = member.character.ascension
    if index == own_index and ascension >= 1:
        kinds = len({m.character.element for m in request.party})
        result.append(a1_hp(A1_HP_BONUS[min(kinds, len(A1_HP_BONUS)) - 1]))
    if ascension >= 4 and state.burst_active and index == request.active_index:
        result.append(a4_damage(a4_bonus(state.a4_seconds)))
    if state.c4_marks:
        result.append(c4_hp(C4_HP_PER_MARK * state.c4_marks))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('burst', 'mastermind', 'c2_icd', 'c4')


def expire_yelan(request, key):
    """清除指定状态并返回新请求：burst、mastermind、c4，或 c2_icd（恢复二命就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'burst':
        state.burst_active = False
        state.a4_seconds = 0
        record_rule('burst_expire', True, '玄掷玲珑退场')
    elif key == 'mastermind':
        state.mastermind_arrows = 0
    elif key == 'c2_icd':
        state.c2_ready = True
    elif key == 'c4':
        state.c4_marks = 0
    else:
        raise ValueError(f'Unknown Yelan effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Yelan actions require Yelan as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'charged_breakthrough_barb':
        if not state.breakthrough:
            raise ValueError('Breakthrough Barb requires the Breakthrough state')
        state.breakthrough = False
        record_rule('breakthrough', True, '满蓄力瞄准射击转为破局矢，消耗破局')
        effects.damages.append(DEFINITION.damage('breakthrough_barb', DEFINITION.action_level(request, 'combat1'), 'final'))
    elif key in MASTERMIND_ARROWS:
        if cons < 6 or not state.mastermind_arrows:
            raise ValueError('Mastermind arrows require constellation 6 and remaining arrows')
        count = MASTERMIND_ARROWS[key]
        state.mastermind_arrows = max(0, state.mastermind_arrows - count)
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage('breakthrough_barb', level, 'final') for _ in range(count)]
        record_rule('c6_mastermind', True, '普通攻击发射运筹帷幄破局矢', arrows=count,
                    remaining=state.mastermind_arrows)
    elif key == 'skill':
        effects.damages.append(DEFINITION.damage('skill', DEFINITION.action_level(request, 'combat2'), 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        start_burst(state, effects, level, cons)
    elif key == 'exquisite_throw':
        if not state.burst_active:
            raise ValueError('Exquisite Throw requires an active Depth-Clarion Dice')
        if cons >= 2 and state.c2_ready:
            state.c2_ready = False
            record_rule('c2_arrow', True, '协同攻击额外发射一枚水箭')
            state_event(effects, 'c2_icd', 'refresh', C2_INTERVAL)
            effects.damages.append(DEFINITION.damage('c2_arrow', level_mode='final'))
        effects.damages.extend(DEFINITION.damage('exquisite_throw', state.burst_level, 'final')
                               for _ in range(THROW_HITS))
    else:
        raise ValueError(f'Unsupported Yelan action: {key}')
    return effects
