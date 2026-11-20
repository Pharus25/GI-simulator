"""法尔伽：狂飙突进、双剑元素转化、四风将起与苍噬的可用次数、苍牙之誓与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/varka.json、constellations/varka.json；四风将起的充能、
普攻缩短冷却、爆发延长模式与命中顺序参考 gcsim。转化元素按火、水、雷、冰的优先级取自队伍。
"""
from typing import Literal

from enka.enums.gi import Element
from gi_simulator.catalog.affiliations import secret_rite
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.effects import active_buffs
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .definition import (
    CHARACTER_ID, DEFINITION, CONVERSION_PRIORITY, MODE_DURATION, FOUR_WINDS_COOLDOWN, FOUR_WINDS_CHARGES,
    FOUR_WINDS_REDUCTION, RITE_FOUR_WINDS_REDUCTION, MAX_REDUCTIONS, BURST_MODE_EXTENSION, AZURE_DEVOUR_HITS, A1_BONUS_PER_1000_ATK,
    A1_MAX_BONUS, A1_MULTIPLIERS, A4_BONUS_PER_STACK, A4_DURATION, A4_MAX_STACKS, A4_MEMBER_INTERVAL,
    C1_MULTIPLIER, C4_BONUS, C4_DURATION, C6_CRIT_DAMAGE_PER_STACK, C6_WINDOW, A1_NAME, A4_NAME, OATH_NAME,
)
from .models import VarkaState

ID = CHARACTER_ID
SOURCE = 'character:varka'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2_hit_1', 'normal_attack_2_hit_2'),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    'normal_attack_5': ('normal_attack_5_hit_1', 'normal_attack_5_hit_2'),
    'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',), 'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',),
}
STORM_ATTACKS = {
    'normal_attack_1': ('storm_1_elem',),
    'normal_attack_2': ('storm_2_wind', 'storm_2_elem'),
    'normal_attack_3': ('storm_3_wind', 'storm_3_elem'),
    'normal_attack_4': ('storm_4_elem', 'storm_4_wind'),
    'normal_attack_5': ('storm_5_elem', 'storm_5_wind'),
    'charged_attack': ('storm_charged_elem', 'storm_charged_wind'),
}
FOUR_WINDS = ('four_winds_elem', 'four_winds_wind')
AZURE_DEVOUR = ('azure_devour_elem', 'azure_devour_wind') * AZURE_DEVOUR_HITS
# 突破一倍率作用于狂飙突进的普攻、重击、苍噬与四风将起；苍牙之誓另作用于普通形态的普攻与重击。
MODE_KEYS = frozenset(k for keys in STORM_ATTACKS.values() for k in keys) | set(FOUR_WINDS) | set(AZURE_DEVOUR)
BREW_KEYS = frozenset(FOUR_WINDS) | frozenset(AZURE_DEVOUR)
SWIRLS = ('swirl', 'stellar_swirl')
SWIRL_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None, *, amount=None, target_id=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'varka.{key}', operation=operation, duration=duration,
                                           amount=amount, target_id=target_id))


def conversion(request) -> Element | None:
    """队伍中按火、水、雷、冰优先级的转化元素；没有则为 None。"""
    elements = {m.character.element.name.lower() for m in request.party}
    return next((Element[e.upper()] for e in CONVERSION_PRIORITY if e in elements), None)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, VarkaState())
    if not isinstance(state, VarkaState):
        raise ValueError('Invalid Varka state')
    element = conversion(request)
    value = element.name.lower() if element is not None else 'none'
    if state.conversion != value:
        state.conversion = value


# ---- 四风将起的可用次数 ---------------------------------------------------------------------

RECOVERY_EPSILON = 1e-9  # 秒；按帧换算的累计浮点误差不应留下一次“几乎完成”的恢复


def advance_in_place(state, seconds):
    """经过 seconds 秒：正在恢复的一次完成后，下一次从 11 秒开始。"""
    while seconds > 0 and state.charges < FOUR_WINDS_CHARGES:
        if seconds < state.recovery - RECOVERY_EPSILON:
            state.recovery -= seconds
            return
        seconds = max(0, seconds - state.recovery)
        state.charges += 1
        state.recovery = FOUR_WINDS_COOLDOWN if state.charges < FOUR_WINDS_CHARGES else 0


def advance_four_winds(request, seconds: float):
    """显式接口：调用方推进的秒数内恢复四风将起的可用次数；返回新请求。"""
    if seconds < 0:
        raise ValueError('seconds must be nonnegative')
    request = request.model_copy(deep=True)
    advance_in_place(request.character_states[ID], seconds)
    return request


def consume_charge(state):
    if state.charges == FOUR_WINDS_CHARGES:
        state.recovery = FOUR_WINDS_COOLDOWN
    state.charges -= 1


def restore_charge(state):
    """立即完成正在恢复的一次（不溢出到下一次），下一次重新从 11 秒开始。"""
    state.charges += 1
    state.recovery = FOUR_WINDS_COOLDOWN if state.charges < FOUR_WINDS_CHARGES else 0


def reduce_recovery(state, rite=False):
    """狂飙突进普攻每一下命中缩短当前恢复（gcsim）：每次 0.5 秒（魔导·秘仪时 1 秒），每次模式至多 15 次，超出剩余时间只完成当前一次。"""
    if state.charges >= FOUR_WINDS_CHARGES or state.reductions >= MAX_REDUCTIONS:
        return
    state.reductions += 1
    amount = RITE_FOUR_WINDS_REDUCTION if rite else FOUR_WINDS_REDUCTION
    if amount >= state.recovery:
        restore_charge(state)
    else:
        state.recovery -= amount
    record_rule('cd_reduction', True, '狂飙突进普攻缩短四风将起冷却', charges=state.charges,
                recovery=state.recovery, reductions=state.reductions)


# ---- 狂飙突进 ----------------------------------------------------------------------------

def enter_mode(state, member, effects):
    """点按战技：进入狂飙突进；四风将起的可用次数全部进入冷却（gcsim 实测）；一命额外一次并获得歌中的佳酿。"""
    state.mode = True
    state.reductions = 0
    state.charges = 0
    state.recovery = FOUR_WINDS_COOLDOWN
    state.brew = False
    state_event(effects, 'mode', 'activate', MODE_DURATION)
    record_rule('mode', True, '进入狂飙突进')
    if cons_of(member) >= 1:
        restore_charge(state)
        state.brew = True
        record_rule('c1', True, '进入狂飙突进，额外获得一次四风将起与歌中的佳酿')


def exit_mode(state, effects=None):
    state.mode = False
    state.brew = False
    if effects is not None:
        state_event(effects, 'mode', 'clear')
    record_rule('mode', True, '狂飙突进结束')


def use_four_winds(state, member, effects, kind: Literal['four_winds', 'azure_devour'], level):
    """消耗一次可用次数（或六命免费的一次），施放四风将起或苍噬；一命、二命、六命在此结算。"""
    cons = cons_of(member)
    free_flag = 'free_four_winds' if kind == 'four_winds' else 'free_azure_devour'
    free = getattr(state, free_flag)
    name = '四风将起' if kind == 'four_winds' else '苍噬'
    if free:
        setattr(state, free_flag, False)
        state_event(effects, free_flag, 'clear')
        record_rule('c6', True, f'六命：不消耗可用次数施放{name}')
    else:
        if state.charges <= 0:
            raise ValueError(f"Varka {kind}: no Four Winds' Ascension charges")
        consume_charge(state)
        if cons >= 6:
            other = 'free_azure_devour' if kind == 'four_winds' else 'free_four_winds'
            setattr(state, other, True)
            state_event(effects, other, 'refresh', C6_WINDOW)
    keys = FOUR_WINDS if kind == 'four_winds' else AZURE_DEVOUR
    effects.damages = [DEFINITION.damage(k, level, 'final') for k in keys]
    record_rule('four_winds', True, f'施放{name}', charges=state.charges, recovery=state.recovery, free=free)
    state.brew_hits = len(keys) if state.brew else 0
    if state.brew:
        state.brew = False
        record_rule('c1', True, f'消耗歌中的佳酿，{name}造成 200% 伤害')
    if cons >= 2:
        effects.damages.insert(0, DEFINITION.damage('c2', None, 'final'))
        record_rule('c2', True, f'施放{name}，进行额外攻击')


# ---- 命中修正与 Buff --------------------------------------------------------------------

def a1_multiplier(request):
    counts = {}
    for m in request.party:
        counts[m.character.element.name.lower()] = counts.get(m.character.element.name.lower(), 0) + 1
    anemo = counts.get('anemo', 0) >= 2
    same = any(counts.get(e, 0) >= 2 for e in SWIRL_ELEMENTS)
    return A1_MULTIPLIERS[anemo + same]


def apply_hit_modifiers(request, resolution, context, effects):
    skill = resolution.skill
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None:
        return
    key = skill.source.key
    if key in MODE_KEYS and member.character.ascension >= 1:
        multiplier = a1_multiplier(request)
        if multiplier != 1:
            resolution.talent_multiplier *= multiplier
            record_rule('a1', True, '按队伍构成提高狂飙突进的攻击伤害', component=key, multiplier=multiplier)
    if key in BREW_KEYS and state.brew_hits:
        state.brew_hits -= 1
        resolution.talent_multiplier *= C1_MULTIPLIER
    if state.oath and (skill.damage_type in ('normal', 'charged') or key in FOUR_WINDS):
        bonus = A4_BONUS_PER_STACK * state.oath
        resolution.buffs.append(register_buff_source(Buff(name=OATH_NAME, damage_bonus=bonus), SOURCE,
                                                      f'{SOURCE}.a4', owner_id=ID))
        record_rule('a4', True, f'{OATH_NAME}提高伤害', stacks=state.oath, bonus=bonus)


def collect_buffs(request, index):
    """突破一：基于法尔伽自身面板攻击力（不含队伍条件增益）的风与转化元素伤害加成；六命：苍牙之誓暴伤。只读。"""
    own_index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or index != own_index or state is None:
        return []
    result = []
    element = conversion(request)
    if member.character.ascension >= 1 and element is not None:
        stats = resolve_combat_stats(member.character, active_buffs(member.buffs), weapon=member.weapon,
                                     artifacts=member.artifacts, off_field=index != request.active_index,
                                     equipment_state=request.equipment_states.get(ID)).stats
        bonus = min(A1_MAX_BONUS, stats['attack'] / 1000 * A1_BONUS_PER_1000_ATK)
        result.append(register_buff_source(Buff(name=A1_NAME, elemental_damage_bonus={
            Element.ANEMO: bonus, element: bonus}), SOURCE, f'{SOURCE}.a1', owner_id=ID))
    if cons_of(member) >= 6 and state.oath:
        result.append(register_buff_source(Buff(name=f'{A4_NAME}·六命暴击伤害',
                                                crit_damage=C6_CRIT_DAMAGE_PER_STACK * state.oath),
                                           SOURCE, f'{SOURCE}.c6', owner_id=ID))
    return result


def on_swirl(request, event, effects):
    """突破四：队伍中角色的扩散或星扩散叠加苍牙之誓（每名角色 1 秒一次）；四命：法尔伽的扩散为全队增伤。"""
    if not isinstance(event, ReactionEvent) or event.reaction.value not in SWIRLS:
        return
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or event.source_id not in {m.character.id for m in request.party}:
        return
    if member.character.ascension >= 4:
        if event.source_id in state.oath_cooldowns:
            record_rule('a4', False, '该角色 1 秒内已提供苍牙之誓', member=event.source_id)
        else:
            state.oath_cooldowns = [*state.oath_cooldowns, event.source_id]
            state.oath = min(A4_MAX_STACKS, state.oath + 1)
            state_event(effects, 'oath_icd', 'refresh', A4_MEMBER_INTERVAL, target_id=event.source_id)
            state_event(effects, 'oath', 'refresh', A4_DURATION)
            record_rule('a4', True, f'扩散反应，获得{OATH_NAME}', stacks=state.oath, member=event.source_id)
    if event.source_id == ID and cons_of(member) >= 4:
        elements = [Element.ANEMO, *(e for e in event.elements if e.name.lower() in SWIRL_ELEMENTS)]
        for element in dict.fromkeys(elements):
            name = element.name.lower()
            for target in range(len(request.party)):
                effects.applied_effects.append(AppliedEffect(
                    effect_id=f'varka.c4.{name}', source_id=ID, target='member', target_index=target,
                    duration=C4_DURATION, origin=origin('c4'),
                    buff=register_buff_source(Buff(name=f'四命·{name}', elemental_damage_bonus={element: C4_BONUS}),
                                              SOURCE, f'{SOURCE}.c4', owner_id=ID)))
        record_rule('c4', True, '法尔伽触发扩散，全队获得元素伤害加成', elements=[e.name.lower() for e in elements])


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('mode', 'oath', 'oath_icd', 'free_four_winds', 'free_azure_devour')


def expire_varka(request, key, target_id=None):
    """清除指定状态并返回新请求：mode、oath、oath_icd（需 target_id）、free_four_winds、free_azure_devour。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key, target_id)
    return request


def expire_in_place(request, key, target_id=None):
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Varka effect: {key}')
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'mode':
        if state.mode:
            exit_mode(state)
    elif key == 'oath':
        state.oath = 0
    elif key == 'oath_icd':
        state.oath_cooldowns = [i for i in state.oath_cooldowns if i != target_id]
    else:
        setattr(state, key, False)


def leave_field(request):
    """退场时狂飙突进结束（gcsim）。"""
    state = request.character_states.get(ID)
    if state is not None and state.mode:
        exit_mode(state)
        return True
    return False


# ---- 动作入口 -------------------------------------------------------------------------------

def resolve_key(state, key):
    """狂飙突进中且队伍有转化元素：战技为四风将起，有可用次数（或六命免费）时重击为苍噬。"""
    if state is None or not state.mode or state.conversion == 'none':
        return key
    if key == 'skill':
        return 'four_winds'
    if key == 'charged_attack' and (state.charges > 0 or state.free_azure_devour):
        return 'azure_devour'
    return key


def convert(skill, element):
    return skill.model_copy(update={'element': element}) if element is not None else skill


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Varka actions require Varka as caster')
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    element = conversion(request)
    key = resolve_key(state, request.action.key)
    effects = ActionEffects()
    if key in BASIC_ATTACKS and state.mode:
        if key not in STORM_ATTACKS:
            raise ValueError('Varka cannot plunge during Sturm und Drang')
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [convert(DEFINITION.damage(k, level, 'final'), element if k.endswith('_elem') else None)
                           for k in STORM_ATTACKS[key]]
        if key != 'charged_attack':
            # gcsim 为每一下命中各挂一个缩短回调（第一段一下，其余两下）；此处在施放时按段内命中数结算。
            rite = secret_rite(request.party)
            for _ in STORM_ATTACKS[key]:
                reduce_recovery(state, rite)
    elif key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(k, level, 'final') for k in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages = [DEFINITION.damage('skill', level, 'final')]
        enter_mode(state, member, effects)
    elif key in ('four_winds', 'azure_devour'):
        if not state.mode or element is None:
            raise ValueError(f"Varka {key} requires Sturm und Drang and a Pyro, Hydro, Electro or Cryo teammate")
        use_four_winds(state, member, effects, key, DEFINITION.action_level(request, 'combat2'))
        effects.damages = [convert(d, element) if d.source.key.endswith('_elem') else d for d in effects.damages]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [convert(DEFINITION.damage('burst_1_elem', level, 'final'), element),
                           DEFINITION.damage('burst_2_wind', level, 'final')]
        if state.mode:
            state_event(effects, 'mode', 'refresh', amount=BURST_MODE_EXTENSION)
            record_rule('burst', True, '元素爆发延长狂飙突进', seconds=BURST_MODE_EXTENSION)
    else:
        raise ValueError(f'Unsupported Varka action: {key}')
    return effects
