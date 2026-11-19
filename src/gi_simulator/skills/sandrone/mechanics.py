"""桑多涅：法洁欧解算/功率过载、解算功率、辉映星烁转化与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/sandrone.json、constellations/sandrone.json；功率变化速率、
射线节奏与次数上限参考 gcsim。一次重击的功率提升在动作结算时一次性计入（射线次数已按剩余空间确定）。
星烁转化在每段命中时按当时的辉映判断。
"""
import math
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import resolve_combat_stats
from gi_simulator.engine.effects import active_buffs
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.skills import stellar
from .definition import (
    CHARACTER_ID, DEFINITION, MAX_POWER, OVERDRIVE_EXIT, OFF_FIELD_DECAY_MULTIPLIER, A1_POWER_THRESHOLD,
    A1_SECOND_SHOT_MULTIPLIER, A1_POWER_PER_STACK, A1_MAX_STACKS, A1_DURATION, A1_RAY_PER_STACK, A4_EM_PER_100_ATK,
    A4_MAX_EM, C1_DECODE_DIVISOR, C1_STELLAR_BONUS, C2_CRIT_DAMAGE, C4_INTERVAL, C6_ELEVATION, GAIN_PER_TICK,
    GAIN_TICK_FRAMES, BEAM_GAIN, DECAY_PER_TICK, DECAY_TICK_FRAMES, SKILL_POWER_REDUCTION, MAX_BEAMS, C1_MAX_BEAMS,
    BEAM_POWER_NEEDED, OVERDRIVE_SHOTS, OVERDRIVE_INTERVAL, OVERDRIVE_SWITCH_DELAY, BEAM_INTERVAL, SWEEP_INTERVALS,
    CLUSTER_DELAY, A4_NAME,
)
from .models import SandroneState

ID = CHARACTER_ID
SOURCE = 'character:sandrone'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',), 'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',),
}
# 命中时按辉映转为星烁伤害的分量。
STELLAR_FORMS = {'beam': 'beam', 'prism_second': 'prism', 'ray': 'ray', 'cluster': 'cluster'}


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'sandrone.{key}', operation=operation, duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, SandroneState())
    if not isinstance(state, SandroneState):
        raise ValueError('Invalid Sandrone state')


def reaction_capabilities(request):
    return stellar.capabilities()


# ---- 解算功率 ----------------------------------------------------------------------------

def change_power(state, amount, member, effects=None):
    """正数提升、负数降低；达到上限进入功率过载，低于 50 退出；降低时累计改进战术。"""
    cons = cons_of(member)
    before = state.power
    if amount > 0:
        state.power = min(MAX_POWER, before + amount / (C1_DECODE_DIVISOR if cons >= 1 else 1))
        if state.power >= MAX_POWER and not state.overdrive:
            state.overdrive = True
            record_rule('overdrive', True, '解算功率达到上限，进入功率过载')
        return
    state.power = max(0.0, before + amount)
    if state.power < OVERDRIVE_EXIT and state.overdrive:
        state.overdrive = False
        record_rule('overdrive', True, '解算功率低于 50，退出功率过载')
    if member.character.ascension >= 1 and before > state.power:
        state.tactics_progress += before - state.power
        gained = int(state.tactics_progress // A1_POWER_PER_STACK)
        state.tactics_progress -= gained * A1_POWER_PER_STACK
        if gained:
            state.tactics = min(A1_MAX_STACKS, state.tactics + gained)
            record_rule('a1', True, '解算功率降低，获得改进战术', stacks=state.tactics)
            if effects is not None:
                state_event(effects, 'tactics', 'refresh', A1_DURATION)


def cool_fagio(request, seconds: float, *, off_field: bool = False):
    """显式接口：不处于解算模式时，调用方推进的秒数内功率自然降低（后台三倍）；返回新请求。"""
    if seconds < 0:
        raise ValueError('seconds must be nonnegative')
    request = request.model_copy(deep=True)
    _, member = owner(request)
    state = request.character_states[ID]
    if not state.decoding:
        rate = DECAY_PER_TICK * 60 / DECAY_TICK_FRAMES * (OFF_FIELD_DECAY_MULTIPLIER if off_field else 1)
        change_power(state, -rate * seconds, member)
    return request


# ---- 重击计划 --------------------------------------------------------------------------

def max_beams(cons):
    return C1_MAX_BEAMS if cons >= 1 else MAX_BEAMS


def beam_count(state, cons):
    """本次解算可发射的射线次数：剩余功率空间足够时取上限，否则逐次减少。"""
    if state.overdrive:
        return 0
    divisor = C1_DECODE_DIVISOR if cons >= 1 else 1
    for count in range(max_beams(cons), 0, -1):
        if state.power < MAX_POWER - BEAM_POWER_NEEDED[count] / divisor:
            return count
    return 0


def sweeps_until(end):
    plan, frame, i = [], 0, 0
    while frame <= end:
        plan.append((frame, 'sweep'))
        frame += SWEEP_INTERVALS[i % len(SWEEP_INTERVALS)]
        i += 1
    return plan


def plan_charged_attack(state, cons):
    """返回 (按时间排序的 (相对首跳的帧, 分量) 列表, 最后一段的相对帧, 本次功率提升原始值)。

    功率过载：过载射击；可发射射线：扫射、射线（六命自第三次起追加集束射线）；剩余空间不足一次射线：
    扫射至功率达到上限（再经 19 帧切换延迟）后结束，并进入功率过载（gcsim 同）。
    """
    divisor = C1_DECODE_DIVISOR if cons >= 1 else 1
    if state.overdrive:
        shots = [(i * OVERDRIVE_INTERVAL, 'overdrive') for i in range(OVERDRIVE_SHOTS)]
        return shots, shots[-1][0], 0.0
    beams = beam_count(state, cons)
    if not beams:
        ticks = math.ceil((MAX_POWER - state.power) / (GAIN_PER_TICK / divisor))
        end = ticks * GAIN_TICK_FRAMES + OVERDRIVE_SWITCH_DELAY
        return sweeps_until(end), end, (MAX_POWER - state.power) * divisor
    end = beams * BEAM_INTERVAL
    plan = sweeps_until(end)
    for n in range(1, beams + 1):
        plan.append((n * BEAM_INTERVAL, 'beam'))
        if cons >= 6 and n >= 3:
            plan.append((n * BEAM_INTERVAL + CLUSTER_DELAY, 'cluster'))
    order = {'beam': 0, 'cluster': 1, 'sweep': 2}
    return sorted(plan, key=lambda item: (item[0], order[item[1]])), end, decoding_gain(beams)


def decoding_gain(beams):
    """一次解算的功率提升（未计一命减半）：每 0.2 秒 3.2 点，每次射线 17 点。"""
    return GAIN_PER_TICK * beams * BEAM_INTERVAL / GAIN_TICK_FRAMES + BEAM_GAIN * beams


# ---- 命中修正 ----------------------------------------------------------------------------

def stellar_form(skill, radiance):
    reaction = stellar.radiance_reaction(radiance)
    suffix = 'conduct' if reaction.value == 'stellar_conduct' else 'swirl'
    level = skill.source.level if DEFINITION.components[skill.source.key].fixed_multiplier is None else None
    return DEFINITION.damage(f'{STELLAR_FORMS[skill.source.key]}_{suffix}', level, 'final').model_copy(
        update={'reaction_damage': reaction})


def apply_hit_modifiers(request, resolution, context, effects):
    skill = resolution.skill
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return
    state = request.character_states[ID]
    _, member = owner(request)
    cons = cons_of(member)
    key = skill.source.key
    # 二命层数在本次射线结算后增加（直接星烁伤害不经过 after_hit，因此在此处先取后加）。
    c2_stacks = state.c2_stacks
    if key == 'beam' and cons >= 2:
        state.c2_stacks = min(len(C2_CRIT_DAMAGE) - 1, c2_stacks + 1)
    if key not in STELLAR_FORMS or state.radiance == 'none':
        return
    resolution.skill = stellar_form(skill, state.radiance)
    record_rule('stellar_hits', True, '辉映状态下转为星烁伤害', component=key, reaction=state.radiance)
    if key == 'prism_second' and state.prism_boost:
        resolution.talent_multiplier *= A1_SECOND_SHOT_MULTIPLIER
        record_rule('a1', True, '功率超过 50，第二枚棱晶弹造成原本 400% 伤害')
    if key == 'ray' and member.character.ascension >= 1:
        bonus = 1 + A1_RAY_PER_STACK * state.tactics
        resolution.talent_multiplier *= bonus
        record_rule('a1', True, '清除改进战术，提高负温聚能光束伤害', stacks=state.tactics, multiplier=bonus)
        state.tactics = 0
        state.tactics_progress = 0
    if key in ('beam', 'cluster') and cons >= 2:
        resolution.buffs.append(register_buff_source(
            Buff(name='二命冷凝射线暴伤', crit_damage=C2_CRIT_DAMAGE[c2_stacks]), SOURCE, f'{SOURCE}.c2', owner_id=ID))


def prepare_reaction_damage(request, damage, effects):
    """星烁反应：星耀祝礼基础伤害；一命解算期间全队增伤；六命桑多涅擢升。"""
    if damage.reaction not in stellar.STELLAR:
        return
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    base = stellar.base_bonus(resolve_member_stats(request, index)['attack'])
    for contribution in damage.contributors:
        bonus = C1_STELLAR_BONUS if cons >= 1 and state.decoding else 0
        elevation = C6_ELEVATION if cons >= 6 and contribution.source_id == ID and state.radiance != 'none' else 0
        contribution.modifiers.append(ReactionModifier(name='桑多涅·星烁修正', reactions=set(stellar.STELLAR),
                                                       base_damage_bonus=base, damage_bonus=bonus, elevation=elevation))
        record_rule('stellar_enable', True, '星烁反应修正', contributor=contribution.source_id,
                    base_damage_bonus=base, damage_bonus=bonus, elevation=elevation)


def on_reaction_damage(request, event, effects):
    """四命：桑多涅的星烁反应伤害命中时协同攻击（4 秒一次）。"""
    reaction = event.result.breakdown.reaction
    if event.source_id != ID or reaction not in stellar.STELLAR:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or cons_of(member) < 4:
        return
    if not state.c4_ready:
        record_rule('c4', False, '协同攻击限频中')
        return
    state.c4_ready = False
    state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
    suffix = 'conduct' if reaction.value == 'stellar_conduct' else 'swirl'
    record_rule('c4', True, '星烁伤害触发棱晶谐振炮协同攻击', reaction=reaction.value)
    effects.followups.append(FollowupAction(source_id=ID, reason='桑多涅四命协同攻击', phase='after_hit',
        skill=DEFINITION.damage(f'c4_{suffix}', level_mode='final').model_copy(update={'reaction_damage': reaction})))


def collect_buffs(request, index):
    """突破四：基于桑多涅自身面板攻击力（不含队伍条件增益）提高元素精通。只读。"""
    own_index, member = owner(request)
    if member is None or index != own_index or member.character.ascension < 4:
        return []
    stats = resolve_combat_stats(member.character, active_buffs(member.buffs), weapon=member.weapon,
                                 artifacts=member.artifacts, off_field=index != request.active_index,
                                 equipment_state=request.equipment_states.get(ID)).stats
    mastery = min(A4_MAX_EM, stats['attack'] / 100 * A4_EM_PER_100_ATK)
    return [register_buff_source(Buff(name=A4_NAME, elemental_mastery=mastery), SOURCE, f'{SOURCE}.a4', owner_id=ID)]


def finalize_action(request, effects):
    """解算结束：一次性计入本次重击的功率提升（射线次数已按剩余空间确定）。"""
    state = request.character_states.get(ID)
    if state is None or not state.decoding or request.party[request.caster_index].character.id != ID:
        return
    if getattr(request.action, 'key', '') != 'charged_attack':
        return
    _, member = owner(request)
    state.decoding = False
    change_power(state, state.planned_gain, member, effects)
    record_rule('decoding', True, '解算结束，提升解算功率', power=state.power)


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('tactics', 'c4_icd')


def expire_sandrone(request, key):
    """清除指定状态并返回新请求：tactics（改进战术到期）或 c4_icd（恢复四命就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'tactics':
        state.tactics = 0
        state.tactics_progress = 0
    elif key == 'c4_icd':
        state.c4_ready = True
    else:
        raise ValueError(f'Unknown Sandrone effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Sandrone actions require Sandrone as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        plan, _, gain = plan_charged_attack(state, cons)
        beams = sum(1 for _, kind in plan if kind == 'beam')
        overdrive = state.overdrive
        state.planned_gain = gain
        state.decoding = not overdrive
        state.c2_stacks = 0
        record_rule('overdrive' if overdrive else 'decoding', True,
                    '功率过载射击' if overdrive else '法洁欧进入解算模式', beams=beams, power=state.power)
        effects.damages = [DEFINITION.damage(kind, level, 'final') for _, kind in plan]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.prism_boost = (member.character.ascension >= 1 and state.power > A1_POWER_THRESHOLD
                             and state.radiance != 'none')
        change_power(state, -SKILL_POWER_REDUCTION, member, effects)
        # 第一枚始终为普通伤害；第二枚在命中时按辉映转化（见 apply_hit_modifiers）。
        effects.damages = [DEFINITION.damage('prism_shot', level, 'final'),
                           DEFINITION.damage('prism_second', level, 'final')]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages = [*(DEFINITION.damage('bombardment', level, 'final') for _ in range(3)),
                           DEFINITION.damage('ray', level, 'final')]
    else:
        raise ValueError(f'Unsupported Sandrone action: {key}')
    return effects
