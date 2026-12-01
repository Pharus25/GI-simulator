"""桑多涅：法洁欧解算/功率过载、解算功率、辉映星烁转化与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/sandrone.json、constellations/sandrone.json；功率变化速率、
射线节奏与次数上限参考 gcsim。一次重击的功率提升在动作结算时一次性计入（射线次数已按剩余空间确定）。
星烁转化在每段命中时按当时的辉映判断。
"""
import math
from typing import NamedTuple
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
    BEAM_POWER_NEEDED, OVERDRIVE_SHOTS, OVERDRIVE_INTERVAL, OVERDRIVE_FIRST_TICK, OVERDRIVE_HIT_DELAY, CA_FIRST_TICK, OVERDRIVE_SWITCH_DELAY, BEAM_INTERVAL, SWEEP_INTERVALS,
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
    request.character_states.setdefault(ID, SandroneState())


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

# 动作参数（gcsim ``charge[frames=N]`` / ``charge[beams=N]``），两者不可同时使用。
CHARGE_PARAMS = frozenset({'frames', 'beams'})


def max_beams(cons):
    return C1_MAX_BEAMS if cons >= 1 else MAX_BEAMS


def _tenths(value):
    return round(value * 10)


def beam_count(state, cons):
    """不指定参数时本次解算的射线次数：剩余功率空间足够时取上限，否则逐次减少。"""
    if state.overdrive:
        return 0
    divisor = C1_DECODE_DIVISOR if cons >= 1 else 1
    for count in range(max_beams(cons), 0, -1):
        if _tenths(state.power) < _tenths(MAX_POWER) - _tenths(BEAM_POWER_NEEDED[count]) // divisor:
            return count
    return 0


def sweeps_until(end):
    plan, frame, i = [], 0, 0
    while frame <= end:
        plan.append((frame, 'sweep'))
        frame += SWEEP_INTERVALS[i % len(SWEEP_INTERVALS)]
        i += 1
    return plan


def _sweeps(end, switch, reached):
    """首跳后至 ``end`` 的扫射。恰在切换帧的一次扫射只在它早于切换排入时发生：即上一次扫射早于功率达到上限，
    或与之同帧且排入得更早（再上一次扫射早于触发上限的事件排入）；上一次重击留下的切换总是更早排入。"""
    plan = sweeps_until(end)
    if not plan or plan[-1][0] != switch:
        return plan
    if reached is None:
        return plan[:-1]
    frames = [0, 0] + [frame for frame, _ in plan]    # 首跳的扫射在开始解算时排入
    previous, before = frames[-2], frames[-3]
    if previous < reached[0] or (previous == reached[0] and before < reached[1]):
        return plan
    return plan[:-1]


def _check_params(state, cons, params):
    unknown = set(params) - CHARGE_PARAMS
    if unknown:
        raise ValueError(f'Sandrone charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    if 'frames' in params and 'beams' in params:
        raise ValueError("Sandrone charged_attack: cannot use both 'beams' and 'frames'")
    if params.get('frames', 0) < 0:
        raise ValueError('Sandrone charged_attack: frames must be nonnegative')
    if 'beams' not in params:
        return
    beams = params['beams']
    if not 0 <= beams <= max_beams(cons):
        raise ValueError(f'Sandrone charged_attack: beams must be between 0 and {max_beams(cons)}')
    if state.overdrive:
        raise ValueError("Sandrone charged_attack: Power Overdrive needs 'frames', not 'beams'")
    divisor = C1_DECODE_DIVISOR if cons >= 1 else 1
    limit = _tenths(MAX_POWER) - _tenths(BEAM_POWER_NEEDED[beams]) // divisor
    if _tenths(state.power) > limit:
        raise ValueError(f'Sandrone charged_attack: Decoding Power too high to fire {beams} beams '
                         f'(needs <= {limit / 10:g}, has {state.power:g})')


class ChargePlan(NamedTuple):
    hits: list          # 按时间排序的 (相对首跳的命中帧, 分量)
    exit: int           # 解算结束的相对帧；下一帧起可接下一动作（gcsim exitCA）
    gain: float         # 本次功率提升原始值（未计一命减半），动作结束时一次性计入
    switch: float       # 功率达到上限后切换为功率过载的相对帧；不切换时为 inf


def plan_charged_attack(state, cons, params=None) -> ChargePlan:
    """一次重击的命中、结束帧与功率提升；帧均相对于解算首跳（前摇后 18 帧）。``params`` 为动作参数：

    - 不指定：射线次数按剩余功率空间取最大（gcsim 必须能发射全部射线，否则报错；本项目改为自动减少）；
      功率过载时为 3 次过载射击（gcsim 要求指定 frames；暂定）。
    - ``beams=N``：发射 N 次射线后结束（0 与 1 相同，gcsim 同），功率不足以发射时报错；功率过载时不可用。
    - ``frames=N``：解算持续到首跳后第 N 帧，其间照常扫射、每 60 帧发射射线；功率达到上限 19 帧后转为过载射击
      直到结束。功率过载时为过载射击（首发在首跳后 3 帧，每 24 帧一次）。

    解算按 gcsim 逐事件推进：每 12 帧提升 3.2 点（结束帧的下一帧仍计入一次）、射线 17 点（一命减半，按 0.1 点取整）；
    功率达到上限 19 帧后切换为功率过载，此时按射线次数结算的解算立即结束。过载射击发出 10 帧后命中。
    ``state.overdrive_switch`` 不为空时（上一次重击使功率达到上限、尚未切换时又开始重击，由按帧战斗设置），
    本次重击按 gcsim 以解算开始，并在该相对帧切换为过载射击。
    """
    params = params or {}
    _check_params(state, cons, params)
    frames = params.get('frames')
    pending = state.overdrive_switch if state.overdrive and frames is not None else None
    if state.overdrive and pending is None:
        offset = OVERDRIVE_FIRST_TICK - CA_FIRST_TICK
        if frames is None:
            ticks = [offset + i * OVERDRIVE_INTERVAL for i in range(OVERDRIVE_SHOTS)]
            exit_frame = ticks[-1]
        else:
            # gcsim：结束帧的下一帧仍会射出一发。
            ticks, exit_frame = list(range(offset, frames + 2, OVERDRIVE_INTERVAL)), frames
        return ChargePlan([(t + OVERDRIVE_HIT_DELAY, 'overdrive') for t in ticks], exit_frame, 0.0, math.inf)
    divisor = C1_DECODE_DIVISOR if cons >= 1 else 1
    if 'beams' in params:
        cap = max(params['beams'], 1)
    else:
        cap = None if frames is not None else max(beam_count(state, cons), 1)
    tick_gain, beam_gain = _tenths(GAIN_PER_TICK), _tenths(BEAM_GAIN)
    power, full = _tenths(state.power), _tenths(MAX_POWER)
    # 切换为功率过载的帧，此后不再扫射、提升与发射射线；同帧的事件按 gcsim 的任务排入顺序判断（见下）。
    switch = math.inf if pending is None else pending
    reached = None         # (功率达到上限的帧, 触发事件的排入帧)
    exit_frame = frames
    beams, ticks, t = [], 0, 0
    while t <= switch and (exit_frame is None or t <= exit_frame + 1):
        # 同帧先射线后提升（射线任务排入更早）；结束帧的下一帧仍有一次提升。切换帧上的射线早于切换排入，
        # 仍会发射；提升在功率达到上限之后排入，不再发生。
        if (t and t % BEAM_INTERVAL == 0 and (cap is None or len(beams) < cap)
                and (exit_frame is None or t <= exit_frame) and pending is None):
            beams.append(t)
            power = min(full, power + beam_gain // divisor)
            if power >= full and reached is None:
                reached, switch = (t, t - BEAM_INTERVAL), t + OVERDRIVE_SWITCH_DELAY
            if cap is not None and len(beams) == cap:
                exit_frame = t
        if t % GAIN_TICK_FRAMES == 0 and t < switch:
            ticks += 1
            power = min(full, power + tick_gain // divisor)
            if power >= full and reached is None:
                reached, switch = (t, t - GAIN_TICK_FRAMES), t + OVERDRIVE_SWITCH_DELAY
        if t == switch and exit_frame is None:
            exit_frame = t     # 按射线次数结算时，切换为功率过载即结束
        t += 1
    plan = _sweeps(min(exit_frame, switch), switch, reached)
    for n, frame in enumerate(beams, 1):
        plan.append((frame, 'beam'))
        if cons >= 6 and n >= 3:
            plan.append((frame + CLUSTER_DELAY, 'cluster'))
    # 切换后 21 帧起过载射击，至结束帧为止；gcsim 的射击计时在首跳前开始时找不到本次解算，不射击。
    if frames is not None and switch <= frames and switch + OVERDRIVE_FIRST_TICK >= 0:
        plan.extend((f + OVERDRIVE_HIT_DELAY, 'overdrive')
                    for f in range(int(switch) + OVERDRIVE_FIRST_TICK, frames + 1, OVERDRIVE_INTERVAL))
    order = {'beam': 0, 'cluster': 1, 'sweep': 2, 'overdrive': 3}
    gain = (ticks * tick_gain + len(beams) * beam_gain) / 10
    return ChargePlan(sorted(plan, key=lambda item: (item[0], order[item[1]])), exit_frame, gain, switch)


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
    # 二命：每次发射冷凝射线时叠层，本次射线即享受新层数（描述「本次解算期间发射的所有冷凝射线」；gcsim 在射线命中前
    # 叠层，首道射线已是 60%）。六命集束射线沿用当前层数，不叠层。
    if key == 'beam' and cons >= 2:
        state.c2_stacks = min(len(C2_CRIT_DAMAGE) - 1, state.c2_stacks + 1)
    c2_stacks = state.c2_stacks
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
    end_decoding(state, member, effects)


def end_decoding(state, member, effects=None):
    """结束解算并一次性计入功率提升；按帧战斗在解算结束（exitCA）的下一帧调用，早于此后命中的集束射线与过载射击。"""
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
        plan = plan_charged_attack(state, cons, request.action.params)
        beams = sum(1 for _, kind in plan.hits if kind == 'beam')
        decoding = any(kind != 'overdrive' for _, kind in plan.hits)
        state.planned_gain = plan.gain
        state.decoding = decoding
        state.overdrive_switch = None
        state.c2_stacks = 0
        record_rule('decoding' if decoding else 'overdrive', True,
                    '法洁欧进入解算模式' if decoding else '功率过载射击', beams=beams, power=state.power,
                    params=dict(request.action.params))
        effects.damages = [DEFINITION.damage(kind, level, 'final') for _, kind in plan.hits]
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
