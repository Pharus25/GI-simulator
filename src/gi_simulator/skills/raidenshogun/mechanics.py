"""雷电将军：雷罚恶曜之眼、诸愿百眼之轮、梦想一刀与梦想一心、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/raidenshogun.json、constellations/raidenshogun.json；帧数、协同攻击
时机与愿力积攒方式参考 gcsim。单目标：协同攻击始终命中。愿力按施放者的元素能量上限积攒（gcsim 按实际消耗）。
恶曜之眼在施放战技时生效（gcsim 晚 60 帧），结束时间与 gcsim 一致。剧变与直接月 / 星反应伤害不触发协同攻击。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (
    CHARACTER_ID, DEFINITION, MAX_RESOLVE, EYE_INTERVAL, A1_RESOLVE, A4_ENERGY_PER_ER, A4_ELECTRO_PER_ER,
    ISSHIN_RESTORE_MAX, ISSHIN_RESTORE_INTERVAL, C1_ELECTRO_MULTIPLIER, C1_OTHER_MULTIPLIER, C2_DEFENSE_IGNORE,
    C4_ATTACK, C4_DURATION, C6_MAX, C6_INTERVAL, ISSHIN_START_FRAME, EYE_NAME, ISSHIN_NAME, RESOLVE_NAME, A4_NAME,
    C2_NAME, C4_NAME, C6_NAME, EYE_START_FRAMES,
)
from .models import RaidenShogunState

ID = CHARACTER_ID
SOURCE = 'character:raidenshogun'
BASIC = {
    'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',), 'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    'normal_attack_5': ('normal_attack_5',), 'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',), 'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',),
}
ISSHIN = {f'isshin_{key}': tuple(f'isshin_{name}' for name in names) for key, names in BASIC.items()}
ISSHIN['isshin_charged_attack'] = ('isshin_charged_attack_hit_1', 'isshin_charged_attack_hit_2')
ISSHIN_KEYS = {name for names in ISSHIN.values() for name in names}
EYE_EXCLUDED = ('eye_strike', 'skill')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'raidenshogun.{key}', operation=operation,
                                           duration=duration))


def energy_max(member):
    from gi_simulator.extensions.registry import character_registration
    return character_registration(member.character.id).energy_max or 0


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, RaidenShogunState())
    if not isinstance(state, RaidenShogunState):
        raise ValueError('Invalid Raiden Shogun state')


# ---- 愿力 --------------------------------------------------------------------------------

def gain_resolve(state, amount, reason):
    before = state.resolve
    state.resolve = min(MAX_RESOLVE, before + amount)
    record_rule('resolve' if reason != 'a1' else 'a1', True, f'{RESOLVE_NAME}积攒愿力', before=before, after=state.resolve)


def prepare_action(request, effects):
    """其他队伍角色施放元素爆发时，按其元素能量上限积攒愿力。"""
    from gi_simulator.equipment.common import cast_kind
    index, member = owner(request)
    if member is None or request.caster_index == index or cast_kind(request) != 'burst' or request.followup is not None:
        return
    state = request.character_states.get(ID)
    if state is None:
        return
    caster = request.party[request.caster_index]
    amount = DEFINITION.named_parameter('resolve_per_energy', state.burst_level) * energy_max(caster)
    if cons_of(member) >= 1:
        amount *= C1_ELECTRO_MULTIPLIER if caster.character.element == Element.ELECTRO else C1_OTHER_MULTIPLIER
    gain_resolve(state, amount, 'burst')


def particles_resolve(request):
    """突破一：队伍获得元素微粒或晶球时积攒 2 层愿力；3 秒限频由调用方（按帧适配器）负责。返回是否积攒。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or member.character.ascension < 1:
        return False
    gain_resolve(state, A1_RESOLVE, 'a1')
    return True


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """梦想一刀与梦想一心：按消耗的愿力追加攻击力倍率（以附加基础伤害表示）。"""
    key = own_key(request, resolution.skill)
    if key != 'burst' and key not in ISSHIN_KEYS:
        return
    state = request.character_states[ID]
    if not state.consumed:
        return
    ratio = DEFINITION.named_parameter('resolve_initial' if key == 'burst' else 'resolve_isshin', state.burst_level)
    addition = ratio * state.consumed * resolve_member_stats(request, request.caster_index)['attack']
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=f'{RESOLVE_NAME}·愿力', origin=origin('burst'), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))


def after_hit(request, resolution, context, effects, health_events):
    """恶曜之眼协同攻击；梦想一心回能；六命缩短冷却。"""
    if not context.hit:
        return
    index, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    skill = resolution.skill
    key = own_key(request, skill)
    if state.eye_active and key not in EYE_EXCLUDED and skill.reaction_damage is None:
        if state.eye_ready:
            state.eye_ready = False
            state_event(effects, 'eye_icd', 'refresh', EYE_INTERVAL)
            record_rule('eye_strike', True, f'{EYE_NAME}协同攻击')
            effects.followups.append(FollowupAction(source_id=ID, reason=EYE_NAME, phase='after_hit',
                                                    skill=DEFINITION.damage('eye_strike', state.skill_level, 'final')))
    if key in ISSHIN_KEYS and state.isshin:
        if state.restore_ready and state.restores < ISSHIN_RESTORE_MAX:
            state.restores += 1
            state.restore_ready = False
            state_event(effects, 'restore_icd', 'refresh', ISSHIN_RESTORE_INTERVAL)
            energy = DEFINITION.named_parameter('isshin_energy', state.burst_level)
            if member.character.ascension >= 4:
                excess = int(max(0.0, resolve_member_stats(request, index)['energy_recharge'] - 1) * 100 + 1e-9)
                energy *= 1 + excess * A4_ENERGY_PER_ER / 100
            record_rule('isshin', True, f'{ISSHIN_NAME}命中，为全队恢复元素能量', energy=energy, count=state.restores)
            for m in request.party:
                effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=m.character.id,
                                                         amount=energy, reason=ISSHIN_NAME))
    if (key in ISSHIN_KEYS or key == 'burst') and state.isshin and cons_of(member) >= 6:
        if state.c6_ready and state.c6_count < C6_MAX:
            state.c6_count += 1
            state.c6_ready = False
            state_event(effects, 'c6_icd', 'refresh', C6_INTERVAL)
            state.c6_pending = True
            record_rule('c6', True, '其他角色元素爆发冷却缩短一秒', count=state.c6_count)


# ---- Buff ---------------------------------------------------------------------------------

def collect_buffs(request, index):
    """恶曜之眼爆发增伤（全队）；突破四雷伤（换算）；二命无视防御（梦想一心期间）。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if member is None:
        return []
    result = []
    if state is not None and state.eye_active:
        bonus = DEFINITION.named_parameter('eye_burst_bonus', state.skill_level) * energy_max(request.party[index]) * 100
        result.append(_buff('eye', name=EYE_NAME, damage_bonus=bonus, damage_types=['burst']))
    if index == own_index:
        if member.character.ascension >= 4:
            result.append(_buff('a4', name=A4_NAME, conversions=[StatConversion(
                source='energy_recharge', target='elemental_damage_bonus', element='electro',
                ratio=A4_ELECTRO_PER_ER, threshold=1)]))
        if state is not None and state.isshin and cons_of(member) >= 2:
            result.append(_buff('c2', name=C2_NAME, defense_ignore=C2_DEFENSE_IGNORE))
    return result


# ---- 梦想一心结束与到期 ----------------------------------------------------------------------

def end_isshin(request):
    """梦想一心结束（到期或离场）：返回四命为其他队伍角色施加的攻击力提升。"""
    effects = ActionEffects()
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or not state.isshin:
        return effects
    state.isshin = False
    record_rule('expire', True, f'{ISSHIN_NAME}结束')
    if cons_of(member) >= 4:
        record_rule('c4', True, '梦想一心结束，其他角色攻击力提升', attack=C4_ATTACK)
        for target in range(len(request.party)):
            if target != index:
                effects.applied_effects.append(AppliedEffect(
                    effect_id='raidenshogun.c4', source_id=ID, target='member', target_index=target,
                    duration=C4_DURATION, origin=origin('c4'),
                    buff=_buff('c4', name=C4_NAME, attack_percent=C4_ATTACK)))
    return effects


EXPIRY_KEYS = ('eye', 'eye_icd', 'restore_icd', 'c6_icd')


def expire_raiden(request, key):
    """结束指定状态并返回新请求：eye、isshin（不施加四命）、eye_icd / restore_icd / c6_icd。"""
    request = request.model_copy(deep=True)
    if key == 'isshin':
        end_isshin(request)
    else:
        expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'eye':
        state.eye_active = False
    elif key in ('eye_icd', 'restore_icd', 'c6_icd'):
        setattr(state, key.replace('_icd', '_ready'), True)
    else:
        raise ValueError(f'Unknown Raiden Shogun effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Raiden Shogun actions require Raiden Shogun as caster')
    key = request.action.key
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        if state.isshin:
            raise ValueError(f'During Musou Isshin use isshin_{key}')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key in ISSHIN:
        if not state.isshin:
            raise ValueError('Musou Isshin attacks require the Musou Isshin state')
        effects.damages = [DEFINITION.damage(name, state.burst_level, 'final') for name in ISSHIN[key]]
    elif key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level, state.eye_active = level, True
        # 显式接口在施放时即生效；按帧战斗中自施放后第 66 帧起生效，持续 25 秒（gcsim，见 battle.state_event）。
        duration = (EYE_START_FRAMES + DEFINITION.named_parameter('eye_duration', level) * 60) / 60
        record_rule('eye', True, f'授予{EYE_NAME}', duration=duration)
        state_event(effects, 'eye', 'refresh', duration)
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level, state.consumed, state.resolve = level, state.resolve, 0.0
        state.isshin, state.restores, state.c6_count = True, 0, 0
        state.restore_ready = state.c6_ready = True
        duration = DEFINITION.named_parameter('isshin_duration', level) + ISSHIN_START_FRAME / 60
        record_rule('burst', True, f'梦想一刀，进入{ISSHIN_NAME}', resolve=state.consumed, duration=duration)
        state_event(effects, 'isshin', 'refresh', duration)
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
    else:
        raise ValueError(f'Unsupported Raiden Shogun action: {key}')
    return effects
