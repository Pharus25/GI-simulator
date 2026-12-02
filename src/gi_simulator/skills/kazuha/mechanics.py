"""枫原万叶：动作效果、元素转化、乱岚拨止、流风秋野与命座规则；不推进时钟。

规则来源：genshin-db ChineseSimplified/talents/kaedeharakazuha.json、constellations/kaedeharakazuha.json。
元素转化在显式接口由调用方用 ``absorb_element`` 确认；按帧战斗按敌人当前附着检查（gcsim 同），
不检查队友或环境的元素。不模拟四命的滑翔回能。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .buffs import a4_element_bonus, c2_mastery, c6_damage
from .definition import (CHARACTER_ID, DEFINITION, BURST_NAME, SKILL_NAME, MIDARE_NAME, ABSORB_ELEMENTS, SWIRL_REACTIONS, MIDARE_WINDOW,
                         A4_BONUS_PER_EM, A4_DURATION, C2_MASTERY, C4_ENERGY_THRESHOLD, C4_PRESS_ENERGY,
                         C4_HOLD_ENERGY, C6_DURATION, C6_BONUS_PER_EM, FIELD_STATE_FRAMES, SKILL_PARAMS)
from .models import KazuhaState

ID = CHARACTER_ID
SOURCE = 'character:kaedeharakazuha'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5',) * 3,
    'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
SKILL_KEYS = {'skill': 'skill_press', 'skill_hold': 'skill_hold'}
C6_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'kazuha.{key}', operation=operation,
                                           duration=duration))


def mastery(request, live=False):
    """万叶的元素精通；``live`` 时忽略锁定的面板（突破四在扩散时实时读取，gcsim NonExtraStat）。"""
    index, _ = owner(request)
    if live:
        request = request.model_copy(update={'stat_snapshot': None})
    return resolve_member_stats(request, index)['elemental_mastery']


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, KazuhaState())
    if state.c6_active and cons_of(member) < 6:
        raise ValueError('Kazuha C6 infusion requires constellation 6')


def with_element(skill, element):
    return skill.model_copy(update={'element': Element[element.upper()]})


# ---- 元素转化 -------------------------------------------------------------------------

def absorb_in_place(state, which, element):
    """每次施放只吸收一次；战技需仍在乱岚拨止窗口，领域需仍存在。返回是否吸收。"""
    if element not in ABSORB_ELEMENTS:
        raise ValueError(f'Kazuha can only absorb {ABSORB_ELEMENTS}')
    if which == 'skill':
        if not state.midare_ready or state.skill_absorb is not None:
            return False
        state.skill_absorb = element
    elif which == 'burst':
        if not state.field_active or state.field_absorb is not None:
            return False
        state.field_absorb = element
    else:
        raise ValueError("absorb target must be 'skill' or 'burst'")
    record_rule('absorb', True, '元素转化', target=which, element=element)
    return True


def absorb_element(request, which, element):
    """显式接口：调用方确认千早振（skill）或流风秋野（burst）接触了元素，返回新请求。"""
    request = request.model_copy(deep=True)
    state = request.character_states[ID]
    if (which == 'skill' and not state.midare_ready) or (which == 'burst' and not state.field_active):
        raise ValueError(f'No active Kazuha {which} to absorb an element')
    absorb_in_place(state, which, element)
    return request


# ---- 突破四：扩散 -----------------------------------------------------------------------

def on_swirl(request, event, effects):
    if not isinstance(event, ReactionEvent) or event.source_id != ID or event.reaction.value not in SWIRL_REACTIONS:
        return
    _, member = owner(request)
    if member.character.ascension < 4:
        record_rule('a4_bonus', False, '未解锁突破四天赋')
        return
    elements = [e.name.lower() for e in event.elements if e.name.lower() in ABSORB_ELEMENTS]
    em = mastery(request, live=True)
    for element in elements:
        percent = A4_BONUS_PER_EM * em
        record_rule('a4_bonus', True, '扩散使全队对应元素伤害加成提高', element=element, bonus=percent)
        for index in range(len(request.party)):
            effects.applied_effects.append(AppliedEffect(
                effect_id=f'kazuha.a4.{element}', source_id=ID, target='member', target_index=index,
                duration=A4_DURATION, buff=a4_element_bonus(element, percent), origin=origin('a4_bonus')))


# ---- 命中修正与 Buff ------------------------------------------------------------------

def apply_c6(request, resolution, context, effects):
    state = request.character_states.get(ID)
    if (state is None or not state.c6_active or request.party[request.caster_index].character.id != ID
            or resolution.skill.damage_type not in C6_DAMAGE_TYPES):
        return
    if resolution.skill.element == Element.NONE:
        resolution.skill = with_element(resolution.skill, 'anemo')
    resolution.buffs.append(c6_damage(C6_BONUS_PER_EM * mastery(request)))
    record_rule('c6_infusion', True, '风元素附魔并按元素精通提高伤害')


def collect_buffs(request, index):
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if (state is None or member is None or not state.field_active or cons_of(member) < 2
            or index not in (own_index, request.active_index)):
        return []
    return [c2_mastery(C2_MASTERY)]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('midare', 'field', 'c6')


def expire_kazuha(request, key):
    """清除指定状态并返回新请求：midare（乱岚拨止窗口）、field（流风秋野）或 c6（附魔）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'midare':
        state.midare_ready, state.skill_absorb = False, None
    elif key == 'field':
        state.field_active, state.field_absorb = False, None
    elif key == 'c6':
        state.c6_active = False
    else:
        raise ValueError(f'Unknown Kazuha effect: {key}')
    record_rule('expire', True, f'万叶状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def start_c6(state, effects, cons):
    if cons >= 6:
        state.c6_active = True
        state_event(effects, 'c6', 'refresh', C6_DURATION)


def glide_cancel(params):
    """千早振是否滑翔取消（gcsim ``skill[glide_cancel=1]``）。"""
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Kazuha skill does not accept parameters: {", ".join(sorted(unknown))}')
    return params.get('glide_cancel', 0) > 0


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key in SKILL_KEYS:
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage(SKILL_KEYS[key], level, 'final'))
        glide = glide_cancel(request.action.params)
        state.midare_ready, state.midare_hold, state.skill_absorb = not glide, key == 'skill_hold', None
        if glide:
            record_rule('chihayaburu', False, '千早振后滑翔取消，不能施展乱岚拨止', hold=state.midare_hold)
        else:
            record_rule('chihayaburu', True, '千早振腾空，可施展乱岚拨止', hold=state.midare_hold)
            state_event(effects, 'midare', 'refresh', MIDARE_WINDOW)
        energy = request.equipment_states.get(ID)
        if cons >= 4 and energy is not None and (energy.energy or 0) < C4_ENERGY_THRESHOLD:
            amount = C4_HOLD_ENERGY if state.midare_hold else C4_PRESS_ENERGY
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                     amount=amount, reason='枫原万叶四命'))
            record_rule('c4_energy', True, '元素能量低于四十五点，施放千早振恢复能量', energy=amount)
        start_c6(state, effects, cons)
    elif key == 'midare_ranzan':
        if not state.midare_ready:
            raise ValueError('Midare Ranzan requires a preceding Chihayaburu')
        level = DEFINITION.action_level(request, 'combat1')
        if state.skill_absorb is not None and member.character.ascension >= 1:
            record_rule('midare_ranzan', True, '乱岚拨止附加吸收元素伤害', element=state.skill_absorb)
            effects.damages.append(with_element(DEFINITION.damage('soumon', level_mode='final'), state.skill_absorb))
        effects.damages.append(DEFINITION.damage('midare_ranzan', level, 'final').model_copy(
            update={'name': f'{SKILL_NAME} · {MIDARE_NAME}'}))
        state.midare_ready, state.skill_absorb = False, None
        state_event(effects, 'midare', 'clear')
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        state.field_active, state.field_level, state.field_absorb = True, level, None
        duration = FIELD_STATE_FRAMES / 60
        record_rule('field', True, '留下流风秋野', duration=duration)
        state_event(effects, 'field', 'refresh', duration)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='kazuha.field', source_id=ID, name=BURST_NAME, target='enemy', duration=duration,
            action=DEFINITION.action('field_tick', request.action.level, request.action.level_mode),
            # 首跳与间隔见 battle_timings.json periods；持续伤害与附加元素伤害在初始斩击前一帧锁定面板（gcsim 同）。
            interval=None, snapshot=True))
        start_c6(state, effects, cons)
    elif key == 'field_tick':
        if not state.field_active:
            raise ValueError('Kazuha field tick requires an active Autumn Whirlwind')
        effects.damages.append(DEFINITION.damage('field_tick', state.field_level, 'final'))
        if state.field_absorb is not None:
            absorb = with_element(DEFINITION.damage('field_absorb', state.field_level, 'final'), state.field_absorb)
            effects.damages.insert(0 if state.field_absorb_first else 1, absorb)
    else:
        raise ValueError(f'Unsupported Kazuha action: {key}')
    return effects
