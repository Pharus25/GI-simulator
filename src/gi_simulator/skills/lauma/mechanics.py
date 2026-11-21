"""菈乌玛：霜林圣域、月咏与苍色祷歌、月绽放修正、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/lauma.json、constellations/lauma.json；帧数与本地描述未给出的
时机参考 gcsim。单目标：苍色祷歌每次伤害消耗一层。不模拟灵使化形（重击为唤灵之祷）。
苍色祷歌的提升值读取施放爆发时的爆发等级与伤害发生时菈乌玛的元素精通。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (ActionEffects, ActionRequest, AppliedEffect, FollowupAction, HealingEffect,
                                         PeriodicEffect)
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, A1_DURATION, A1_FIXED_CRIT_RATE, A1_FIXED_CRIT_DAMAGE, A1_GLEAM_CRIT_RATE,
    A1_GLEAM_CRIT_DAMAGE, A4_SKILL_BONUS_PER_EM, A4_SKILL_BONUS_MAX, LUNAR_BASE_PER_EM, LUNAR_BASE_MAX, C1_DURATION,
    C1_HEAL_MASTERY, C2_BLOOM_MASTERY, C2_LUNAR_MASTERY, C2_GLEAM_BONUS, C4_ENERGY, C4_INTERVAL, C6_HYMNS,
    C6_MAX_STRIKES, C6_GLEAM_ELEVATION, BLOOM_REACTIONS, A4_NAME, C4_NAME, SANCTUARY_NAME, HYMN_NAME, MOON_SONG_NAME,
    THREAD_NAME, SANCTUARY_TICKS,
)
from .models import LaumaInputs, LaumaState, MAX_HYMNS

ID = CHARACTER_ID
SOURCE = 'character:lauma'
LB = Reaction.LUNAR_BLOOM
BLOOMS = frozenset(Reaction(r) for r in BLOOM_REACTIONS)
BASIC_ATTACKS = ('charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')
NORMALS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3')
SHRED_KEYS = ('skill_press', 'skill_hold', 'hold_bloom', 'sanctuary')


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


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'lauma.{key}', operation=operation, duration=duration))


def mastery(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['elemental_mastery']


def lunar_skill(key, level=None, count=1):
    """直接月绽放；``count`` > 1 时倍率按次数放大（长按每枚草露一份），不再随来源重新解析倍率。"""
    skill = DEFINITION.damage(key, level, 'final').model_copy(update={'reaction_damage': LB})
    if count == 1:
        return skill
    return skill.model_copy(update={'multiplier': skill.multiplier * count, 'source': None,
                                    'name': f'{skill.name}×{count}'})


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, LaumaState())
    if not isinstance(state, LaumaState):
        raise ValueError('Invalid Lauma state')
    if state.hymn_c6 and cons_of(member) < 6:
        raise ValueError('Lauma C6 Pale Hymn stacks require constellation 6')
    if state.c1_active and cons_of(member) < 1:
        raise ValueError('Lauma Threads of Life require constellation 1')


def reaction_capabilities(request):
    """月兆祝赐：队伍的绽放转为月绽放；菈乌玛计为月兆角色。"""
    return lunar.capabilities(ID, {LB})


# ---- 苍色祷歌与月咏 -------------------------------------------------------------------------

def hymn_duration(state):
    return DEFINITION.named_parameter('hymn_duration', state.burst_level)


def set_hymns(effects, state, pool, amount):
    setattr(state, f'hymn_{pool}', min(MAX_HYMNS, amount))
    state_event(effects, f'hymn_{pool}', 'refresh', hymn_duration(state))


def consume_hymn(state):
    """消耗一层苍色祷歌（六命 → 月咏 → 爆发）；没有时返回 False。"""
    for pool in ('c6', 'song', 'burst'):
        if getattr(state, f'hymn_{pool}'):
            setattr(state, f'hymn_{pool}', getattr(state, f'hymn_{pool}') - 1)
            return True
    return False


def convert_moon_song(effects, state):
    """爆发窗口内每次爆发一次：消耗全部月咏，每层转为 6 层苍色祷歌。"""
    if not state.moon_song or not state.burst_window or state.song_converted:
        return
    per = DEFINITION.named_parameter('hymns_per_song', state.burst_level)
    amount = int(state.moon_song * per)
    record_rule('moon_song', True, f'{MOON_SONG_NAME}转化为{HYMN_NAME}', songs=state.moon_song, hymns=amount)
    state.moon_song, state.song_converted = 0, True
    state_event(effects, 'moon_song', 'clear')
    set_hymns(effects, state, 'song', amount)


def gain_moon_song(effects, state, amount):
    state.moon_song = amount
    record_rule('moon_song', True, f'获得{MOON_SONG_NAME}', stacks=amount)
    state_event(effects, 'moon_song', 'refresh', DEFINITION.named_parameter('moon_song_duration', state.skill_level))
    convert_moon_song(effects, state)


# ---- 元素战技与霜林圣域 ----------------------------------------------------------------------

def cast_skill_common(request, effects, state, member, level):
    cons = cons_of(member)
    state.skill_level = level
    state.sanctuary, state.c6_strikes = True, 0
    duration = DEFINITION.named_parameter('sanctuary_duration', level)
    record_rule('sanctuary', True, f'展开{SANCTUARY_NAME}', duration=duration, level=level)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='lauma.sanctuary', source_id=ID, name=SANCTUARY_NAME, target='enemy', duration=duration,
        action=DEFINITION.action('sanctuary_tick', level, 'final')))
    if member.character.ascension >= 1:
        state.a1_active = True
        state_event(effects, 'a1', 'refresh', A1_DURATION)
    if cons >= 1:
        state.c1_active = True
        state_event(effects, 'c1', 'refresh', C1_DURATION)
    if cons >= 6 and state.hymn_c6:
        record_rule('c6', True, '施放战技，清除六命获得的苍色祷歌', cleared=state.hymn_c6)
        state.hymn_c6 = 0
        state_event(effects, 'hymn_c6', 'clear')


def apply_hit_modifiers(request, resolution, context, effects):
    """霜林圣域追加元素精通伤害；六命圣域月绽放不消耗苍色祷歌。"""
    skill = resolution.skill
    if request.party[request.caster_index].character.id != ID or skill.source is None or skill.source.character_id != ID:
        return
    state = request.character_states[ID]
    if skill.source.key == 'sanctuary':
        addition = DEFINITION.named_parameter('sanctuary_mastery', state.skill_level) * mastery(request)
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(name=f'{SANCTUARY_NAME}·元素精通', origin=origin('sanctuary'),
            recipient_id=ID, values={'additive_base_damage': addition}, category='modifier'))
    elif skill.source.key == 'c6_sanctuary_bloom':
        state.skip_hymn = True


def after_own_hit(request, resolution, context, effects, health_events):
    """战技与圣域命中减抗；四命回能；六命圣域追加月绽放并在其命中后获得苍色祷歌。"""
    skill = resolution.skill
    if (not context.hit or request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID):
        return
    _, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    key = skill.source.key
    if key in SHRED_KEYS:  # 直接月绽放不经过命中通知；长按的减抗由一段伤害施加
        amount = DEFINITION.named_parameter('resistance_shred', state.skill_level) * 100
        effects.applied_effects.append(AppliedEffect(
            effect_id='lauma.shred', source_id=ID, target='enemy', origin=origin('shred'),
            duration=DEFINITION.named_parameter('shred_duration', state.skill_level),
            buff=_buff('shred', name=f'{SANCTUARY_NAME}·减抗',
                       elemental_resistance_shred={Element.DENDRO: amount, Element.HYDRO: amount})))
    if key == 'sanctuary':
        if cons >= 4:
            if state.c4_ready:
                state.c4_ready = False
                state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
                record_rule('c4', True, '霜林圣域命中，恢复元素能量', energy=C4_ENERGY)
                effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                         amount=C4_ENERGY, reason=C4_NAME))
            else:
                record_rule('c4', False, '四命回能限频中')
        if cons >= 6:
            if state.c6_strikes < C6_MAX_STRIKES:
                state.c6_strikes += 1
                record_rule('c6', True, '霜林圣域追加月绽放伤害', strikes=state.c6_strikes)
                effects.followups.append(FollowupAction(source_id=ID, reason='霜林圣域·月绽放', phase='after_hit',
                                                        skill=lunar_skill('c6_sanctuary_bloom')))
            else:
                record_rule('c6', False, '本次霜林圣域已追加八次')


# ---- 反应修正 ---------------------------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """月绽放基础伤害、苍色祷歌、突破一暴击、二命与六命满辉；按贡献者修正。"""
    if damage.reaction != LB and damage.reaction not in BLOOMS:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    cons = cons_of(member)
    level = lunar.moonsign_level(request)
    em = mastery(request)
    lunar_bloom = damage.reaction == LB
    fields = {}
    if lunar_bloom:
        fields['base_damage_bonus'] = lunar.base_bonus(em, 1, LUNAR_BASE_PER_EM, LUNAR_BASE_MAX)
        if level >= 2 and cons >= 2:
            fields['damage_bonus'] = C2_GLEAM_BONUS
        if level >= 2 and cons >= 6:
            fields['elevation'] = C6_GLEAM_ELEVATION
    if state.a1_active and member.character.ascension >= 1:
        if lunar_bloom and level >= 2:
            fields.update(crit_rate=A1_GLEAM_CRIT_RATE, crit_damage=A1_GLEAM_CRIT_DAMAGE)
        elif not lunar_bloom and level == 1:
            fields.update(fixed_crit_rate=A1_FIXED_CRIT_RATE, fixed_crit_damage=A1_FIXED_CRIT_DAMAGE)
    if state.hymns:
        ratio = DEFINITION.named_parameter('hymn_lunar_mastery' if lunar_bloom else 'hymn_bloom_mastery', state.burst_level)
        if cons >= 2:
            ratio += (C2_LUNAR_MASTERY if lunar_bloom else C2_BLOOM_MASTERY) / 100
        fields['additive_base_damage'] = ratio * em
        if state.skip_hymn:
            record_rule('pale_hymn', True, f'{HYMN_NAME}提升伤害（六命圣域月绽放不消耗）', addition=fields['additive_base_damage'])
        else:
            consume_hymn(state)
            record_rule('pale_hymn', True, f'消耗一层{HYMN_NAME}提升伤害', addition=fields['additive_base_damage'],
                        remaining=state.hymns)
    if state.skip_hymn:
        # 六命圣域月绽放命中后获得两层苍色祷歌（本次伤害按获得前的层数计算）。
        state.skip_hymn = False
        set_hymns(effects, state, 'c6', state.hymn_c6 + C6_HYMNS)
        record_rule('c6', True, f'获得{HYMN_NAME}', stacks=state.hymn_c6)
    if not fields:
        return
    for contribution in damage.contributors:
        contribution.modifiers.append(ReactionModifier(name='菈乌玛·绽放修正', reactions={damage.reaction}, **fields))


def collect_buffs(request, index):
    """突破四：元素战技伤害按元素精通提升（引擎换算，不递归读取面板）。只读，只作用于菈乌玛。"""
    own_index, member = owner(request)
    if member is None or index != own_index or member.character.ascension < 4:
        return []
    return [_buff('a4', name=A4_NAME, damage_types=['skill'], conversions=[StatConversion(
        source='elemental_mastery', target='damage_bonus', ratio=A4_SKILL_BONUS_PER_EM / 100,
        cap=A4_SKILL_BONUS_MAX / 100)])]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('moon_song', 'burst_window', 'hymn_burst', 'hymn_song', 'hymn_c6', 'a1', 'c1', 'c4_icd')


def expire_lauma(request, key):
    """结束指定状态并返回新请求：sanctuary、moon_song、burst_window、hymn_burst / hymn_song / hymn_c6、a1、c1、c4_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'sanctuary':
        state.sanctuary = False
    elif key == 'moon_song':
        state.moon_song = 0
    elif key == 'burst_window':
        state.burst_window = False
    elif key in ('hymn_burst', 'hymn_song', 'hymn_c6'):
        setattr(state, key, 0)
    elif key in ('a1', 'c1'):
        setattr(state, f'{key}_active', False)
    elif key == 'c4_icd':
        state.c4_ready = True
    else:
        raise ValueError(f'Unknown Lauma effect: {key}')
    record_rule('expire', True, f'菈乌玛状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Lauma actions require Lauma as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    cons = cons_of(member)
    effects = ActionEffects()
    if key in NORMALS:
        if cons >= 6 and state.hymns:
            consume_hymn(state)
            record_rule('c6', True, f'普通攻击消耗一层{HYMN_NAME}，转为月绽放伤害', remaining=state.hymns)
            effects.damages.append(lunar_skill('c6_normal_bloom'))
        else:
            effects.damages.append(DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final'))
    elif key in BASIC_ATTACKS:
        effects.damages.append(DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final'))
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        cast_skill_common(request, effects, state, member, level)
        effects.damages.append(DEFINITION.damage('skill_press', level, 'final'))
    elif key == 'skill_hold':
        inputs = request.character_inputs.get(ID)
        if not isinstance(inputs, LaumaInputs):
            raise ValueError('Hold Skill requires Verdant Dew: provide LaumaInputs(dew=1..3)')
        level = DEFINITION.action_level(request, 'combat2')
        cast_skill_common(request, effects, state, member, level)
        effects.damages = [DEFINITION.damage('skill_hold', level, 'final'), lunar_skill('hold_bloom', level, inputs.dew)]
        record_rule('sanctuary', True, '长按消耗草露', dew=inputs.dew)
        gain_moon_song(effects, state, inputs.dew)
    elif key == 'sanctuary_tick':
        if not state.sanctuary:
            raise ValueError('Frostgrove Sanctuary attack requires an active Sanctuary')
        effects.damages.append(DEFINITION.damage('sanctuary', state.skill_level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level, state.burst_window, state.song_converted = level, True, False
        state_event(effects, 'burst_window', 'refresh', hymn_duration(state))
        set_hymns(effects, state, 'burst', int(DEFINITION.named_parameter('burst_hymns', level)))
        record_rule('burst', True, f'获得{HYMN_NAME}', stacks=state.hymn_burst)
        convert_moon_song(effects, state)
        if cons >= 1:
            state.c1_active = True
            state_event(effects, 'c1', 'refresh', C1_DURATION)
    elif key == 'c1_heal':
        if not state.c1_active or cons < 1:
            raise ValueError('Lauma C1 healing requires an active Threads of Life window')
        record_rule('c1', True, f'{THREAD_NAME}：月绽放为当前场上角色恢复生命值')
        effects.healings.append(HealingEffect(target='active', healing=Healing(
            name=THREAD_NAME, scaling_stat=ScalingStat.ELEMENTAL_MASTERY, multiplier=C1_HEAL_MASTERY)))
    else:
        raise ValueError(f'Unsupported Lauma action: {key}')
    return effects
