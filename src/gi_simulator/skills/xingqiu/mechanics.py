"""行秋：动作效果、雨帘剑、虹剑势与命座规则；不推进时钟。

规则来源：genshin-db ChineseSimplified/talents/xingqiu.json、constellations/xingqiu.json。
雨帘剑只在动作带有 ``incoming_damage`` 时受击破碎；不模拟雨帘剑对自身施加的水元素附着。
雨帘剑环绕对敌人的水元素附着由按帧战斗处理：战技、爆发发出 ``xingqiu.orbital`` 状态事件（duration 为持续秒数、
amount 为首次施加的帧数），显式动作接口只描述它，不自动施加。
突破一：上游未说明结束时是否每柄各治疗一次，gcsim 未实现；按每柄一次处理（未查到，使用默认值）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin
from .buffs import a4_hydro, c2_shred
from .definition import (CHARACTER_ID, DEFINITION, A1_NAME, RAIN_SWORDS, C1_EXTRA_SWORDS, HYDRO_TO_REDUCTION,
                         ORBITAL_SKILL_DELAY_FRAMES, ORBITAL_BURST_DELAY_FRAMES,
                         MAX_EXTRA_REDUCTION, A1_HEAL_HP_PERCENT, C2_DURATION_EXTENSION, C2_HYDRO_SHRED,
                         C2_SHRED_DURATION, C4_SKILL_MULTIPLIER, C6_ENERGY, WAVE_PATTERN, C6_WAVE_PATTERN)
from .models import XingqiuState

ID = CHARACTER_ID
SOURCE = 'character:xingqiu'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'normal_attack_5': ('normal_attack_5_hit_1', 'normal_attack_5_hit_2'),
    'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None, amount=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'xingqiu.{key}', operation=operation,
                                           duration=duration, amount=amount))


def max_swords(cons):
    return RAIN_SWORDS + (C1_EXTRA_SWORDS if cons >= 1 else 0)


def wave_size(state, cons):
    pattern = C6_WAVE_PATTERN if cons >= 6 else WAVE_PATTERN
    return pattern[state.wave_index % len(pattern)]


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, XingqiuState())
    if not isinstance(state, XingqiuState):
        raise ValueError('Invalid Xingqiu state')
    if state.rain_swords > max_swords(cons_of(member)):
        raise ValueError('Rain Sword count exceeds the maximum for this constellation')


# ---- 雨帘剑 -------------------------------------------------------------------------

def summon_rain_swords(state, effects, cons, duration):
    state.rain_swords = max_swords(cons)
    record_rule('rain_screen', True, '生成最大数量的雨帘剑', swords=state.rain_swords, duration=duration)
    state_event(effects, 'rain_screen', 'refresh', duration)


def hydro_bonus(request, index):
    totals = resolve_member_snapshot(request, index, element=Element.HYDRO).totals
    return totals.get('elemental_damage_bonus', {}).get(Element.HYDRO, 0) + totals.get('all_elemental_damage_bonus', 0)


def damage_reduction(request, state, index):
    """技能减伤比例 + 行秋水伤加成的 20%（额外部分至多 24%），比例值。"""
    extra = min(MAX_EXTRA_REDUCTION / 100, hydro_bonus(request, index) * HYDRO_TO_REDUCTION / 100)
    return DEFINITION.named_parameter('rain_sword_reduction', state.skill_level) + extra


def shatter_rain_sword(request, effects):
    """当前场上角色本次动作受到伤害时，雨帘剑减伤并破碎一柄（虹剑势期间立即补足）。"""
    state = request.character_states.get(ID)
    index, member = owner(request)
    if (state is None or member is None or not state.rain_swords or not request.incoming_damage
            or request.caster_index != request.active_index):
        return
    reduction = damage_reduction(request, state, index)
    effects.incoming_damage_multiplier *= 1 - reduction
    if not state.stance_active:
        state.rain_swords -= 1
    record_rule('rain_sword_shatter', True, '雨帘剑受击破碎并降低受到的伤害', reduction=reduction,
                swords=state.rain_swords)
    queue_heals(state, effects, member, 1)


def queue_heals(state, effects, member, count):
    if member.character.ascension < 1 or count <= 0:
        return
    state.pending_heals += count
    record_rule('a1_heal', True, '雨帘剑破碎或结束，安排治疗当前场上角色', heals=count)
    if effects is not None:
        state_event(effects, 'rain_heal', 'activate', amount=count)


# ---- 虹剑势 -------------------------------------------------------------------------

def start_stance(state, effects, level, cons):
    duration = DEFINITION.named_parameter('burst_duration', level) + (C2_DURATION_EXTENSION if cons >= 2 else 0)
    state.stance_active = True
    state.burst_level = level
    state.wave_index = 0
    record_rule('burst_stance', True, '展开虹剑势', duration=duration)
    state_event(effects, 'stance', 'refresh', duration)
    summon_rain_swords(state, effects, cons, duration)
    state_event(effects, 'orbital', 'refresh', duration, amount=ORBITAL_BURST_DELAY_FRAMES)


def apply_c4(request, resolution, context, effects):
    state = request.character_states.get(ID)
    skill = resolution.skill
    _, member = owner(request)
    if (state is None or not state.stance_active or request.party[request.caster_index].character.id != ID
            or skill.source is None or skill.source.key not in ('skill_hit_1', 'skill_hit_2') or cons_of(member) < 4):
        return
    resolution.talent_multiplier *= C4_SKILL_MULTIPLIER
    record_rule('c4_skill', True, '虹剑势期间元素战技伤害提升', multiplier=C4_SKILL_MULTIPLIER)


def after_own_hit(request, resolution, context, effects, health_events):
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.key != 'sword_rain'):
        return
    _, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    if cons >= 2:
        effects.applied_effects.append(AppliedEffect(
            effect_id='xingqiu.c2_shred', source_id=ID, target='enemy', duration=C2_SHRED_DURATION,
            buff=c2_shred(C2_HYDRO_SHRED),
            origin=BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.c2_shred', owner_id=ID)))
        record_rule('c2_shred', True, '剑雨命中降低敌人水元素抗性')
    if state.c6_energy_pending:
        state.c6_energy_pending = False
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                 amount=C6_ENERGY, reason='行秋六命'))
        record_rule('c6_energy', True, '强化剑雨命中恢复元素能量', energy=C6_ENERGY)


# ---- Buff 与到期 ----------------------------------------------------------------------

def collect_buffs(request, index):
    own_index, member = owner(request)
    if member is None or index != own_index or member.character.ascension < 4:
        return []
    return [a4_hydro()]


EXPIRY_KEYS = ('rain_screen', 'stance')


def expire_xingqiu(request, key):
    """清除指定状态并返回新请求：rain_screen（剩余雨帘剑结束，安排治疗）或 stance（虹剑势结束）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key, effects=None):
    """返回因此安排的治疗次数。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None:
        return 0
    if key == 'rain_screen':
        remaining, state.rain_swords = state.rain_swords, 0
        record_rule('rain_screen_expire', True, '雨帘剑持续时间结束', swords=remaining)
        before = state.pending_heals
        queue_heals(state, effects, member, remaining)
        return state.pending_heals - before
    if key == 'stance':
        state.stance_active = False
        record_rule('stance_expire', True, '虹剑势结束')
        return 0
    raise ValueError(f'Unknown Xingqiu effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Xingqiu actions require Xingqiu as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in ('skill_hit_1', 'skill_hit_2')]
        duration = DEFINITION.named_parameter('rain_screen_duration', level)
        summon_rain_swords(state, effects, cons, duration)
        state_event(effects, 'orbital', 'refresh', duration, amount=ORBITAL_SKILL_DELAY_FRAMES)
    elif key == 'burst':
        start_stance(state, effects, DEFINITION.action_level(request, 'combat3'), cons)
    elif key == 'sword_rain':
        if not state.stance_active:
            raise ValueError('Sword rain requires Raincutter (Rainbow Bladework)')
        count = wave_size(state, cons)
        state.wave_index += 1
        state.c6_energy_pending = count == C6_WAVE_PATTERN[-1] and cons >= 6
        record_rule('sword_rain', True, '召唤剑雨', swords=count, wave=state.wave_index)
        effects.damages = [DEFINITION.damage('sword_rain', state.burst_level, 'final') for _ in range(count)]
    elif key == 'rain_sword_heal':
        if not state.pending_heals:
            raise ValueError('Rain Sword healing requires a pending shatter or expiry')
        state.pending_heals -= 1
        effects.healings.append(HealingEffect(
            healing=Healing(name=A1_NAME, scaling_stat='hp', multiplier=A1_HEAL_HP_PERCENT), target='active'))
    else:
        raise ValueError(f'Unsupported Xingqiu action: {key}')
    return effects
