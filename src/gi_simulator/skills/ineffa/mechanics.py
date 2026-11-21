"""伊涅芙：薇尔琪塔、光流屏障护盾、月感电修正、参数重构与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/ineffa.json、constellations/ineffa.json；帧数与本地描述
未给出的时机参考 gcsim。单目标：薇尔琪塔与雷暴云始终在范围内。不模拟护盾承伤与破盾。
参数重构的元素精通在施放爆发时按伊涅芙攻击力计算并保持到结束（gcsim 每次查询时重新计算）。
二命爆发护盾在施放时展开（gcsim 晚 37 帧），由此刷新的载流复合提前同样帧数。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, ShieldEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills import lunar
from .actions import cast_birgitta_discharge, lunar_strike
from .definition import (
    CHARACTER_ID, DEFINITION, A4_MASTERY_RATIO, A4_DURATION, LUNAR_BASE_PER_100, LUNAR_BASE_MAX,
    C1_BONUS_PER_100, C1_BONUS_MAX, C1_DURATION, C4_ENERGY, C4_INTERVAL, C6_INTERVAL, BIRGITTA_NAME,
    A4_BUFF_NAME, C4_NAME, SKILL_SUMMON_FRAME, BURST_SUMMON_FRAME,
)
from .models import IneffaState

ID = CHARACTER_ID
SOURCE = 'character:ineffa'
LC = Reaction.LUNAR_CHARGED
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    'normal_attack_4': ('normal_attack_4',),
    'charged_attack': ('charged_attack',),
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


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'ineffa.{key}', operation=operation, duration=duration))


def attack(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['attack']


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, IneffaState())
    if not isinstance(state, IneffaState):
        raise ValueError('Invalid Ineffa state')
    if state.c1_active and cons_of(member) < 1:
        raise ValueError('Ineffa Overclocking Circuit window requires constellation 1')


def reaction_capabilities(request):
    """月兆祝赐：队伍的感电转为月感电；伊涅芙计为月兆角色。"""
    return lunar.capabilities(ID, {LC})


# ---- 护盾与薇尔琪塔 -------------------------------------------------------------------------

def deploy_shield(request, effects, state, member, level, target_index):
    """展开光流屏障护盾（只记录吸收量）；一命同时开启载流复合。"""
    state.shield_active = True
    state.shield_absorption = (DEFINITION.named_parameter('shield_attack_ratio', level) * attack(request)
                               + DEFINITION.named_parameter('shield_flat', level))
    duration = DEFINITION.named_parameter('shield_duration', level)
    record_rule('shield', True, '展开光流屏障护盾', absorption=state.shield_absorption)
    state_event(effects, 'shield', 'refresh', duration)
    effects.emitted_events.append(ShieldEvent(source_id=ID, target_id=request.party[target_index].character.id,
                                              absorption=state.shield_absorption, duration=duration))
    if cons_of(member) >= 1:
        state.c1_active = True
        record_rule('c1', True, '展开护盾，队伍获得载流复合', duration=C1_DURATION)
        state_event(effects, 'c1', 'refresh', C1_DURATION)


def summon_birgitta(effects, state, summon_frame):
    """召唤（或重新召唤）薇尔琪塔：召唤后持续二十秒，周期放电由周期效果描述。"""
    state.birgitta_active = True
    state.birgitta_slot = 'a' if state.birgitta_slot == 'b' else 'b'
    duration = DEFINITION.named_parameter('birgitta_duration', state.skill_level)
    record_rule('birgitta', True, f'召唤{BIRGITTA_NAME}', duration=duration, level=state.skill_level)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id=f'ineffa.birgitta_{state.birgitta_slot}', source_id=ID, name=BIRGITTA_NAME, target='enemy',
        # 持续时间自施放动作开始计算：召唤帧之后再持续二十秒。首次放电与间隔见 battle_timings.json periods。
        duration=duration + summon_frame / 60,
        action=cast_birgitta_discharge(level=state.skill_level, level_mode='final')))


def birgitta_discharge(effects, state, member):
    """一次放电；突破一时若附近存在雷暴云，追加一次直接月感电伤害。"""
    effects.damages.append(DEFINITION.damage('birgitta_discharge', state.skill_level, 'final'))
    if member.character.ascension < 1:
        return
    if not state.thundercloud:
        record_rule('a1', False, '薇尔琪塔附近没有雷暴云')
        return
    record_rule('a1', True, '雷暴云存在，薇尔琪塔额外放电')
    effects.followups.append(FollowupAction(source_id=ID, reason='频率超限回路', phase='after_cast',
                                            skill=lunar_strike('a1_discharge')))


# ---- 元素爆发 ---------------------------------------------------------------------------

def start_a4(request, effects, state, member):
    if member.character.ascension < 4:
        record_rule('a4', False, '未解锁突破四天赋')
        return
    state.a4_mastery = attack(request) * A4_MASTERY_RATIO / 100
    record_rule('a4', True, '施放爆发，获得参数重构', mastery=state.a4_mastery, duration=A4_DURATION)
    state_event(effects, 'a4', 'refresh', A4_DURATION)


def after_own_hit(request, resolution, context, effects, health_events):
    """二命：元素爆发命中后施加惩戒敕谕，短暂间隔后造成直接月感电伤害。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key != 'burst' or not context.hit):
        return
    _, member = owner(request)
    if cons_of(member) < 2:
        return
    record_rule('c2', True, '爆发命中，施加惩戒敕谕')
    effects.followups.append(FollowupAction(source_id=ID, reason='惩戒敕谕', phase='after_hit',
                                            skill=lunar_strike('c2_edict')))


# ---- 月感电修正与命座 ---------------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects):
    """月感电（含直接月感电）：月兆祝赐基础伤害提升；一命载流复合期间伤害提升。按贡献者修正。"""
    if damage.reaction != LC:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    atk = attack(request)
    base = lunar.base_bonus(atk, 100, LUNAR_BASE_PER_100, LUNAR_BASE_MAX)
    bonus = lunar.base_bonus(atk, 100, C1_BONUS_PER_100, C1_BONUS_MAX) if state.c1_active and cons_of(member) >= 1 else 0
    for contribution in damage.contributors:
        contribution.modifiers.append(ReactionModifier(name='伊涅芙·月感电修正', reactions={LC},
                                                       base_damage_bonus=base, damage_bonus=bonus))
    record_rule('lunar_base', True, '月感电反应修正', base_damage_bonus=base, damage_bonus=bonus)


def on_event(request, event, effects):
    """四命：队伍触发月感电反应时恢复元素能量（4 秒一次）。"""
    if not isinstance(event, ReactionEvent) or event.reaction != LC:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 4:
        return
    if not state.c4_ready:
        record_rule('c4', False, '四命回能限频中')
        return
    state.c4_ready = False
    state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
    record_rule('c4', True, '触发月感电，恢复元素能量', energy=C4_ENERGY)
    effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                             amount=C4_ENERGY, reason=C4_NAME))


def on_reaction_damage(request, event, effects):
    """六命：载流复合期间雷暴云造成月感电伤害后，追加直接月感电伤害（3.5 秒一次）。"""
    breakdown = event.result.breakdown
    if breakdown.reaction != LC or breakdown.origin != 'indirect':
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 6 or not state.c1_active:
        return
    if not state.c6_ready:
        record_rule('c6', False, '六命追击限频中')
        return
    state.c6_ready = False
    state_event(effects, 'c6_icd', 'refresh', C6_INTERVAL)
    record_rule('c6', True, '雷暴云雷击，伊涅芙追加月感电伤害')
    effects.followups.append(FollowupAction(source_id=ID, reason='献予你的明晨', phase='after_hit',
                                            skill=lunar_strike('c6_strike')))


def collect_buffs(request, index):
    """突破四：参数重构期间伊涅芙与当前场上角色的元素精通。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None or not state.a4_mastery:
        return []
    if index != own_index and index != request.active_index:
        return []
    return [register_buff_source(Buff(name=A4_BUFF_NAME, elemental_mastery=state.a4_mastery),
                                 SOURCE, f'{SOURCE}.a4', owner_id=ID)]


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('shield', 'a4', 'c1', 'c4_icd', 'c6_icd')


def expire_ineffa(request, key):
    """结束指定状态并返回新请求：birgitta、shield、a4、c1，或 c4_icd / c6_icd（恢复就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'birgitta':
        state.birgitta_active = False
    elif key == 'shield':
        state.shield_active, state.shield_absorption = False, 0
    elif key == 'a4':
        state.a4_mastery = 0
    elif key == 'c1':
        state.c1_active = False
    elif key in ('c4_icd', 'c6_icd'):
        setattr(state, key.replace('_icd', '_ready'), True)
    else:
        raise ValueError(f'Unknown Ineffa effect: {key}')
    record_rule('expire', True, f'伊涅芙状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Ineffa actions require Ineffa as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
        deploy_shield(request, effects, state, member, level, request.active_index)
        summon_birgitta(effects, state, SKILL_SUMMON_FRAME)
    elif key == 'birgitta_tick':
        if not state.birgitta_active:
            raise ValueError('Birgitta discharge requires Birgitta on the field')
        birgitta_discharge(effects, state, member)
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        start_a4(request, effects, state, member)
        if cons_of(member) >= 2:
            # 二命：护盾按元素战技等级计算，给当前场上角色。
            deploy_shield(request, effects, state, member, state.skill_level, request.active_index)
        summon_birgitta(effects, state, BURST_SUMMON_FRAME)
    else:
        raise ValueError(f'Unsupported Ineffa action: {key}')
    return effects
