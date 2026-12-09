"""米提亚：递变信标、侦测炉心（稳态/过载）、递变聚爆与星超导机制；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/mitya.json、constellations/mitya.json；
本地未写明的递变信标基础上限（4 枚）与基础持续时间（6 秒）来自游戏内术语说明（递变信标词条）；
稳态炉心周期间隔（2 秒）等未查到的时序使用默认值。
显式（非按帧）接口没有极星辉域领域概念，保持现状。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, FollowupAction, HitContext, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.trace import BuffUsage
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.reactions import ReactionContext, ReactionModifier
from .definition import (
    A1_NAME, A1_STEADY_EM_PER_BEACON, A4_BEACON_DURATION, A4_CRIT_DURATION, A4_CRIT_MAX_STACKS, A4_CRIT_RATE,
    A4_NAME, BEACON_DURATION, BEACON_MAX, BEACON_NAME, BURST_NAME, C1_BEACON_MAX, C1_CRIT_DAMAGE, C1_ENERGY_ICD,
    C1_ENERGY_RESTORE, C1_NAME, C2_NAME, C2_OVERLOAD_EM, C2_SHRED, C2_STEADY_EM, C4_CONSUMED_THRESHOLD,
    C4_NAME, C6_ELEVATION, C6_NAME, C6_STEADY_MULTIPLIER, CHARACTER_ID, CORE_DURATION, CORE_NAME,
    DEFINITION, RECAST_INTERVAL, RECAST_WINDOW, STELLAR_BASE_MAX, STELLAR_BASE_PER_EM,
)
from .models import MityaInputs, MityaState

ID = CHARACTER_ID
SOURCE = 'character:mitya'
CHARGE_PARAMS = frozenset({'beacons'})
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
EXPIRY_KEYS = ('beacons', 'core', 'recast', 'recast_icd', 'a4_crit', 'c1_energy_icd')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(key, applied, message, **details):
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'mitya.{key}', operation=operation, duration=duration))


def stellar_skill(key, level=None, level_mode='final'):
    return DEFINITION.damage(key, level, level_mode).model_copy(update={'reaction_damage': Reaction.STELLAR_CONDUCT})


def max_beacons(cons):
    return C1_BEACON_MAX if cons >= 1 else BEACON_MAX


def beacon_duration(member):
    return A4_BEACON_DURATION if member.character.ascension >= 4 else BEACON_DURATION


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, MityaState())
    limit = max_beacons(cons_of(member))
    if state.beacons > limit:
        raise ValueError(f'Gradient Beacons exceed {limit} for this constellation')


def reaction_capabilities(request):
    """星耀祝礼·极密协议：仅将超导转为星超导（不转冰扩散）。"""
    return [ReactionContext(enabled_variants={Reaction.STELLAR_CONDUCT})]


# ---- 递变信标管理 ------------------------------------------------------------------------

def record_beacon_consumption(request, state, member, consumed, effects):
    """四命：场上存在侦测炉心时，每消耗 5 枚递变信标，炉心造成精通 300% 星超导伤害。"""
    if consumed <= 0 or state.core_mode == 'none' or cons_of(member) < 4:
        return
    total = state.c4_consumed_count + consumed
    triggers, remainder = divmod(total, C4_CONSUMED_THRESHOLD)
    state.c4_consumed_count = remainder
    for _ in range(triggers):
        record_rule('c4', True, '累计消耗 5 枚递变信标，触发四命星超导伤害')
        effects.followups.append(FollowupAction(
            source_id=ID, reason=f'{C4_NAME}·星超导', phase='after_hit',
            skill=stellar_skill('c4_conduct'),
        ))


def grant_beacons(request, state, member, count, effects):
    """创造递变信标：处理上限溢出（稳态炉心消耗）、持续时间刷新、突破二暴击率与一命回能。"""
    if count <= 0:
        return
    cons = cons_of(member)
    limit = max_beacons(cons)
    total = state.beacons + count
    overflow = max(0, total - limit)
    state.beacons = min(limit, total)
    duration = beacon_duration(member)
    state_event(effects, 'beacons', 'refresh', duration)
    record_rule('beacons', True, f'创造 {count} 枚{BEACON_NAME}', beacons=state.beacons, overflow=overflow,
                duration=duration)
    if member.character.ascension >= 4:
        state.a4_crit_stacks = min(A4_CRIT_MAX_STACKS, state.a4_crit_stacks + 1)
        state_event(effects, 'a4_crit', 'refresh', A4_CRIT_DURATION)
        record_rule('a4', True, '创造信标提升暴击率', stacks=state.a4_crit_stacks)
    if cons >= 1 and state.c1_energy_ready:
        state.c1_energy_ready = False
        state_event(effects, 'c1_energy_icd', 'refresh', C1_ENERGY_ICD)
        effects.energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY_RESTORE, reason=C1_NAME,
        ))
        record_rule('c1', True, '一命创造信标恢复 10 点元素能量')
    if overflow > 0 and state.core_mode == 'steady':
        record_rule('core', True, f'稳态炉心消耗溢出 {overflow} 枚信标', count=overflow)
        for _ in range(overflow):
            effects.followups.append(FollowupAction(
                source_id=ID, reason='稳态炉心消耗递变信标', phase='after_hit',
                skill=stellar_skill('core_consume', state.skill_level),
            ))
        record_beacon_consumption(request, state, member, overflow, effects)


def consume_beacons(request, state, member, count, effects, *, refund_rolls=None):
    """消耗递变信标：更新四命计数，并在六命过载炉心下按 34% 概率序列新建信标。"""
    consumed = min(state.beacons, count)
    if consumed <= 0:
        return 0
    state.beacons -= consumed
    if state.beacons == 0:
        state_event(effects, 'beacons', 'clear')
    record_beacon_consumption(request, state, member, consumed, effects)
    cons = cons_of(member)
    if cons >= 6 and state.core_mode == 'overload':
        rolls = list(refund_rolls or ())
        refunds = sum(1 for i in range(consumed) if i < len(rolls) and rolls[i])
        if refunds > 0:
            record_rule('c6', True, f'过载消耗信标新建 {refunds} 枚递变信标', refunds=refunds)
            grant_beacons(request, state, member, refunds, effects)
    return consumed


# ---- 重击计划与命中修正 ------------------------------------------------------------------

def plan_implosion(state, params=None, inputs: MityaInputs | None = None) -> int:
    """校验并返回递变聚爆消耗的信标数。"""
    if state.core_mode != 'overload' or state.beacons < 1:
        raise ValueError('递变聚爆需要过载炉心且至少拥有 1 枚递变信标')
    raw = params.get('beacons') if params else None
    if raw is None and inputs is not None:
        raw = inputs.implosion_beacons
    if raw is None:
        return state.beacons
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1 or raw > state.beacons:
        raise ValueError(f'implosion beacons={raw!r} must be between 1 and current beacons ({state.beacons})')
    return raw


def apply_hit_modifiers(request, resolution, context, effects):
    """爆发元素精通倍率加成（addon）与六命稳态炉心 115% 倍率乘区。"""
    if request.party[request.caster_index].character.id != ID or resolution.skill.source is None:
        return
    source = resolution.skill.source
    if source.character_id != ID:
        return
    key = source.key
    index, member = owner(request)
    if member is None:
        return
    if key == 'burst':
        em = resolve_member_stats(request, index)['elemental_mastery']
        ratio = DEFINITION.named_parameter('burst_em_ratio', source.level)
        added = ratio * em
        if added > 0:
            resolution.additive_base_damage += added
            resolution.modifier_usages.append(BuffUsage(
                name=f'{BURST_NAME}·元素精通',
                origin={'source': SOURCE, 'mechanism_id': f'{SOURCE}.burst', 'owner_id': ID},
                recipient_id=ID, values={'additive_base_damage': added}, category='modifier',
            ))
    elif key in ('core_steady', 'core_consume', 'core_detonate') and cons_of(member) >= 6:
        resolution.talent_multiplier *= C6_STEADY_MULTIPLIER
        record_rule('c6', True, '六命稳态炉心造成原本 115% 伤害', component=key)


# ---- 增益与星超导修正 --------------------------------------------------------------------

def collect_buffs(request, index):
    """只读收集：突破一稳态精通、突破二暴击率、一命场上暴伤、二命减抗与精通。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None:
        return []
    cons = cons_of(member)
    active = index == request.active_index
    result = []
    if member.character.ascension >= 4 and state.a4_crit_stacks > 0 and index == own_index:
        result.append(_buff('a4', name=f'{A4_NAME}·暴击率', crit_rate=A4_CRIT_RATE * state.a4_crit_stacks))
    if state.core_mode != 'none':
        if member.character.ascension >= 1 and state.core_mode == 'steady' and state.beacons > 0:
            result.append(_buff('a1', name=f'{A1_NAME}·稳态精通',
                                elemental_mastery=A1_STEADY_EM_PER_BEACON * state.beacons))
        if cons >= 1 and active:
            result.append(_buff('c1', name=f'{C1_NAME}·场上暴伤', crit_damage=C1_CRIT_DAMAGE))
        if cons >= 2:
            if state.radiance == 'stellar_conduct':
                result.append(_buff('c2', name=f'{C2_NAME}·极星辉域减抗',
                                    elemental_resistance_shred={Element.CRYO: C2_SHRED, Element.ELECTRO: C2_SHRED}))
            if state.core_mode == 'steady':
                result.append(_buff('c2', name=f'{C2_NAME}·稳态精通', elemental_mastery=C2_STEADY_EM))
            elif state.core_mode == 'overload' and active:
                result.append(_buff('c2', name=f'{C2_NAME}·过载精通', elemental_mastery=C2_OVERLOAD_EM))
    return result


def prepare_reaction_damage(request, damage, effects):
    """星耀祝礼·极密协议（基于精通提升基础伤害，至多 14%）与六命全队星超导擢升 20%。"""
    if damage.reaction != Reaction.STELLAR_CONDUCT:
        return
    index, member = owner(request)
    if member is None:
        return
    cons = cons_of(member)
    em = resolve_member_stats(request, index)['elemental_mastery']
    base_bonus = min(STELLAR_BASE_MAX, em * STELLAR_BASE_PER_EM)
    elevation = C6_ELEVATION if cons >= 6 else 0
    for contribution in damage.contributors:
        contribution.modifiers.append(ReactionModifier(
            name='米提亚·星耀祝礼', reactions={Reaction.STELLAR_CONDUCT},
            base_damage_bonus=base_bonus, elevation=elevation,
        ))
    record_rule('stellar_base', True, '星超导反应修正', base_damage_bonus=base_bonus, elevation=elevation)


# ---- 到期与动作结算 ----------------------------------------------------------------------

def expire_mitya(request, key):
    request = request.model_copy(deep=True)
    effects = ActionEffects()
    expire_in_place(request, key, effects)
    return request


def _detonate_steady_core(state, member, effects):
    """稳态炉心结束或被重新创造时，消耗全部递变信标并造成星超导引爆伤害。"""
    if state.core_mode != 'steady' or state.beacons <= 0 or member is None:
        return
    consumed = state.beacons
    state.beacons = 0
    state_event(effects, 'beacons', 'clear')
    base = stellar_skill('core_detonate', state.skill_level)
    detonate_skill = base.model_copy(update={'multiplier': base.multiplier * consumed})
    effects.followups.append(FollowupAction(
        source_id=ID, reason='稳态炉心引爆', phase='after_hit', skill=detonate_skill,
    ))
    record_rule('core', True, f'稳态炉心引爆，消耗 {consumed} 枚递变信标', consumed=consumed)
    record_beacon_consumption(None, state, member, consumed, effects)


def expire_in_place(request, key, effects=None):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None:
        return
    if key == 'beacons':
        state.beacons = 0
    elif key == 'core':
        if effects is not None:
            _detonate_steady_core(state, member, effects)
        state.core_mode = 'none'
        state.recast_ready = False
        state.c4_consumed_count = 0
    elif key == 'recast':
        state.recast_ready = False
    elif key == 'recast_icd':
        state.recast_cooldown_ready = True
    elif key == 'a4_crit':
        state.a4_crit_stacks = 0
    elif key == 'c1_energy_icd':
        state.c1_energy_ready = True
    else:
        raise ValueError(f'Unknown Mitya effect: {key}')
    record_rule('expire', True, f'米提亚状态 {key} 结束')


def _steady_period(skill_level):
    return PeriodicEffect(
        effect_id='mitya.core_steady', source_id=ID, name=f'{CORE_NAME}·稳态',
        target='enemy', duration=CORE_DURATION, interval=2.0, snapshot=False,
        action=DEFINITION.action('core_tick', skill_level, 'final'),
    )


def build_effects(request):
    """处理米提亚的全部技能动作。"""
    key = request.action.key
    _, member = owner(request)
    if member is None:
        raise ValueError('Mitya is not in the party')
    state = request.character_states.get(ID)
    if state is None:
        state = MityaState()
    else:
        state = state.model_copy(deep=True)
    cons = cons_of(member)
    inputs = request.character_inputs.get(ID)
    if inputs is not None and not isinstance(inputs, MityaInputs):
        raise TypeError('Invalid MityaInputs')

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        state.normal_level = level
        skills = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
        request.character_states[ID] = state
        return ActionEffects(damages=skills)

    effects = ActionEffects()
    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        state.normal_level = level
        if state.core_mode == 'overload' and state.beacons >= 1:
            count = plan_implosion(state, request.action.params, inputs)
            skills = [DEFINITION.damage('implosion', level, 'final')]
            skills.extend(stellar_skill('implosion_conduct', level, 'final') for _ in range(count))
            consume_beacons(request, state, member, count, effects,
                            refund_rolls=inputs.c6_refund_rolls if inputs else None)
            record_rule('implosion', True, f'施放递变聚爆，消耗 {count} 枚递变信标', consumed=count)
        else:
            skills = [DEFINITION.damage('charged_attack', level, 'final')]
        effects.damages = skills
        request.character_states[ID] = state
        return effects

    if key == 'skill' and state.core_mode != 'none' and state.recast_ready:
        key = 'skill_recast'

    if key in ('skill', 'skill_hold'):
        _detonate_steady_core(state, member, effects)
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        is_hold = key == 'skill_hold'
        state.core_mode = 'overload' if is_hold else 'steady'
        state.recast_ready = True
        state.recast_cooldown_ready = True
        state.c4_consumed_count = 0
        state_event(effects, 'core', 'refresh', CORE_DURATION)
        state_event(effects, 'recast', 'refresh', RECAST_WINDOW)
        if cons >= 1:
            grant_beacons(request, state, member, 1, effects)
        if is_hold:
            state_event(effects, 'core_steady', 'clear')
        else:
            effects.periodic_effects.append(_steady_period(level))
        dmg_key = 'skill_hold' if is_hold else 'skill_tap'
        effects.damages = [DEFINITION.damage(dmg_key, level, 'final')]
        request.character_states[ID] = state
        record_rule('core', True, f'创造{"过载" if is_hold else "稳态"}侦测炉心', mode=state.core_mode)
        return effects

    if key == 'skill_recast':
        if state.core_mode == 'none' or not state.recast_ready:
            raise ValueError('当前无法切换侦测炉心状态')
        if not state.recast_cooldown_ready:
            raise ValueError('侦测炉心状态切换冷却中（1.5 秒一次）')
        state.core_mode = 'overload' if state.core_mode == 'steady' else 'steady'
        state.recast_cooldown_ready = False
        state_event(effects, 'recast_icd', 'refresh', RECAST_INTERVAL)
        if state.core_mode == 'overload':
            state_event(effects, 'core_steady', 'clear')
        request.character_states[ID] = state
        record_rule('core', True, f'切换侦测炉心状态为 {state.core_mode}', mode=state.core_mode)
        return effects

    if key == 'core_tick':
        effects.damages = [DEFINITION.damage('core_steady', state.skill_level, 'final')]
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        created = int(DEFINITION.named_parameter('burst_beacons', level))
        grant_beacons(request, state, member, created, effects)
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        request.character_states[ID] = state
        record_rule('burst', True, f'施放元素爆发，创造 {created} 枚递变信标', created=created)
        return effects

    raise ValueError(f'Unsupported Mitya action: {key}')
