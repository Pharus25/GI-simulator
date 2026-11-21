"""妮露：七域舞步（翩转、祷月、净天水环）、远梦聆泉、金杯的丰馈与丰穰之核、命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/nilou.json、constellations/nilou.json；帧数、净天水环附着计时与丰穰之核
迸发时间参考 gcsim。单目标：水月、净天水环始终命中。金杯的丰馈的精通提升在丰穰之核迸发时触发（gcsim 以其对角色的
草元素自伤判定）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff, StatConversion
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from .definition import (
    CHARACTER_ID, DEFINITION, CHALICE_DURATION, A1_MASTERY, A1_MASTERY_DURATION, A4_HP_THRESHOLD, A4_BONUS_PER_1000,
    A4_BONUS_MAX, C1_ILLUSION_BONUS, C1_AURA_EXTENSION, C2_SHRED, C2_DURATION, C4_ENERGY, C4_BURST_BONUS, C4_DURATION,
    C6_CRIT_RATE_PER_1000, C6_CRIT_DAMAGE_PER_1000, C6_CRIT_RATE_MAX, C6_CRIT_DAMAGE_MAX, BOUNTIFUL_LIFETIME,
    PIROUETTE_NAME, PRAYER_NAME, AURA_NAME, CHALICE_NAME, A4_NAME, C1_NAME, C2_NAME, C4_NAME, C6_NAME,
)
from .models import NilouState

ID = CHARACTER_ID
SOURCE = 'character:nilou'
BASIC = {
    'normal_attack_1': ('normal_attack_1',), 'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',), 'charged_attack': ('charged_attack_hit_1', 'charged_attack_hit_2'),
    'plunge_collision': ('plunge_collision',), 'low_plunge': ('low_plunge',), 'high_plunge': ('high_plunge',),
}
DANCE = {'dance_1': 'sword_dance_1', 'dance_2': 'sword_dance_2', 'dance_3': 'luminous_illusion'}
WHIRL = {'whirl_1': 'whirling_steps_1', 'whirl_2': 'whirling_steps_2', 'whirl_3': 'water_wheel'}
THIRD_STEPS = ('luminous_illusion', 'water_wheel')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'nilou.{key}', operation=operation, duration=duration))


def bloom_team(request):
    """突破一：队伍只有草、水元素角色，且两种都有。"""
    elements = {m.character.element for m in request.party}
    return Element.DENDRO in elements and Element.HYDRO in elements and elements <= {Element.DENDRO, Element.HYDRO}


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, NilouState())
    if not isinstance(state, NilouState):
        raise ValueError('Invalid Nilou state')


# ---- 七域舞步 --------------------------------------------------------------------------------

def finish_steps(request, effects, state, member, kind):
    """完成第三段舞步：结束翩转；剑舞步获得祷月、旋舞步展开净天水环；突破一为全队赋予金杯的丰馈。"""
    state.pirouette, state.step = False, 0
    state_event(effects, 'pirouette', 'clear')
    if kind == 'dance':
        state.prayer = True
        duration = DEFINITION.named_parameter('prayer_duration', state.skill_level)
        record_rule('prayer', True, f'进入{PRAYER_NAME}', duration=duration)
        state_event(effects, 'prayer', 'refresh', duration)
    else:
        state.aura = True
        duration = DEFINITION.named_parameter('aura_duration', state.skill_level)
        if cons_of(member) >= 1:
            duration += C1_AURA_EXTENSION
        record_rule('aura', True, f'展开{AURA_NAME}', duration=duration)
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='nilou.aura', source_id=ID, name=AURA_NAME, target='enemy', duration=duration,
            action=DEFINITION.action('aura_tick', state.skill_level, 'final')))
    if member.character.ascension >= 1 and bloom_team(request):
        state.chalice = True
        record_rule('a1', True, f'全队获得{CHALICE_NAME}', duration=CHALICE_DURATION)
        state_event(effects, 'chalice', 'refresh', CHALICE_DURATION)


def dance_step(request, effects, state, member, key, table, kind):
    expected = list(table).index(key)
    if state.step != expected:
        raise ValueError(f'Next Nilou dance step is {state.step + 1}, not {key}')
    effects.damages.append(DEFINITION.damage(table[key], state.skill_level, 'final'))
    from_pirouette = state.pirouette
    if expected < 2:
        state.step += 1
    else:
        if from_pirouette and cons_of(member) >= 4:
            state.c4_pending = True
        finish_steps(request, effects, state, member, kind)


def leave_field(request):
    """妮露离场：结束翩转与祷月，舞步重新计数；返回新请求（按帧战斗在切人时自动执行）。"""
    request = request.model_copy(deep=True)
    leave_field_in_place(request)
    return request


def leave_field_in_place(request):
    state = request.character_states.get(ID)
    if state is not None:
        state.pirouette = state.prayer = False
        state.step = 0


# ---- 丰穰之核与反应 ---------------------------------------------------------------------------

def bloom_core_lifetime(request, trigger):
    """金杯的丰馈期间，绽放生成丰穰之核（25 帧后迸发）。"""
    state = request.character_states.get(ID)
    return BOUNTIFUL_LIFETIME if state is not None and state.chalice else None


def prepare_reaction_damage(request, damage, effects):
    """突破四：丰穰之核伤害按妮露超过 30000 的生命值上限提升。"""
    state = request.character_states.get(ID)
    index, member = owner(request)
    if (state is None or member is None or damage.reaction != Reaction.BLOOM or damage.variant != 'bountiful'
            or member.character.ascension < 4):
        return
    hp = resolve_member_stats(request, index)['hp']
    bonus = min(A4_BONUS_MAX, max(0.0, hp - A4_HP_THRESHOLD) / 1000 * A4_BONUS_PER_1000)
    if bonus:
        for contribution in damage.contributors:
            contribution.modifiers.append(ReactionModifier(name=A4_NAME, reactions={Reaction.BLOOM}, damage_bonus=bonus))


def on_reaction_damage(request, event, effects):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    breakdown = event.result.breakdown
    if breakdown.variant == 'bountiful':
        state.bloom_mastery = True
        state_event(effects, 'bloom_mastery', 'refresh', A1_MASTERY_DURATION)
        record_rule('a1', True, '丰穰之核迸发，全队元素精通提升', mastery=A1_MASTERY)
    if state.chalice and cons_of(member) >= 2 and breakdown.reaction in (Reaction.BLOOM, Reaction.LUNAR_BLOOM):
        effects.applied_effects.append(c2_shred(Element.DENDRO))


def c2_shred(element):
    return AppliedEffect(effect_id=f'nilou.c2_{element.name.lower()}', source_id=ID, target='enemy',
                         duration=C2_DURATION, origin=origin('c2'),
                         buff=_buff('c2', name=f'{C2_NAME}·减抗', elemental_resistance_shred={element: C2_SHRED}))


# ---- 命中 ---------------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    """一命：水月伤害提升。"""
    if own_key(request, resolution.skill) != 'luminous_illusion':
        return
    _, member = owner(request)
    if cons_of(member) >= 1:
        resolution.buffs.append(_buff('c1', name=C1_NAME, damage_bonus=C1_ILLUSION_BONUS))


def after_own_hit(request, resolution, context, effects, health_events):
    """爆发施加永世流沔；四命第三段舞步回能；二命水伤减抗（任意队员）。"""
    if not context.hit:
        return
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    skill = resolution.skill
    key = own_key(request, skill)
    if key == 'burst':
        effects.followups.append(FollowupAction(source_id=ID, reason='永世流沔', phase='after_hit',
                                                skill=DEFINITION.damage('lingering_aeon', skill.source.level, 'final')))
    elif key in THIRD_STEPS and state.c4_pending:
        state.c4_pending = False
        state.c4_active = True
        record_rule('c4', True, '第三段舞步命中，恢复能量并提升爆发伤害', energy=C4_ENERGY)
        state_event(effects, 'c4', 'refresh', C4_DURATION)
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY,
                                                 reason=C4_NAME))
    if state.chalice and cons_of(member) >= 2 and skill.element == Element.HYDRO and skill.reaction_damage is None:
        effects.applied_effects.append(c2_shred(Element.HYDRO))


def collect_buffs(request, index):
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if member is None:
        return []
    result = []
    if state is not None and state.bloom_mastery:
        result.append(_buff('a1', name=f'{CHALICE_NAME}·元素精通', elemental_mastery=A1_MASTERY))
    if index == own_index:
        cons = cons_of(member)
        if state is not None and state.c4_active:
            result.append(_buff('c4', name=C4_NAME, damage_bonus=C4_BURST_BONUS, damage_types=['burst']))
        if cons >= 6:
            result.append(_buff('c6', name=C6_NAME, conversions=[
                StatConversion(source='hp', target='crit_rate', ratio=C6_CRIT_RATE_PER_1000 / 100 / 1000,
                               cap=C6_CRIT_RATE_MAX / 100),
                StatConversion(source='hp', target='crit_damage', ratio=C6_CRIT_DAMAGE_PER_1000 / 100 / 1000,
                               cap=C6_CRIT_DAMAGE_MAX / 100)]))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('pirouette', 'prayer', 'chalice', 'bloom_mastery', 'c4')


def expire_nilou(request, key):
    """结束指定状态并返回新请求：pirouette、prayer、aura、chalice、bloom_mastery 或 c4。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'pirouette':
        state.pirouette, state.step = False, 0
    elif key == 'prayer':
        state.prayer = False
        if not state.pirouette:
            state.step = 0
    elif key == 'aura':
        state.aura = False
    elif key == 'chalice':
        state.chalice = False
    elif key == 'bloom_mastery':
        state.bloom_mastery = False
    elif key == 'c4':
        state.c4_active = False
    else:
        raise ValueError(f'Unknown Nilou effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Nilou actions require Nilou as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC:
        if state.pirouette or state.prayer:
            raise ValueError('During Pirouette or Lunar Prayer use dance_1..3 (and whirl_1..3 in Pirouette)')
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC[key]]
    elif key == 'skill':
        if state.pirouette:
            raise ValueError('During Pirouette the Elemental Skill is a Whirling Step (whirl_1..3)')
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level, state.pirouette, state.step, state.prayer = level, True, 0, False
        duration = DEFINITION.named_parameter('pirouette_duration', level)
        record_rule('pirouette', True, f'进入{PIROUETTE_NAME}', duration=duration)
        state_event(effects, 'pirouette', 'refresh', duration)
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    elif key in DANCE:
        if not (state.pirouette or state.prayer):
            raise ValueError('Sword Dance requires Pirouette or Lunar Prayer')
        dance_step(request, effects, state, member, key, DANCE, 'dance')
    elif key in WHIRL:
        if not state.pirouette:
            raise ValueError('Whirling Steps require Pirouette')
        dance_step(request, effects, state, member, key, WHIRL, 'whirl')
    elif key == 'aura_tick':
        if not state.aura:
            raise ValueError('Tranquility Aura is not active')
        effects.damages.append(DEFINITION.damage('tranquility_aura', level_mode='final'))
    elif key == 'burst':
        effects.damages.append(DEFINITION.damage('burst', DEFINITION.action_level(request, 'combat3'), 'final'))
    else:
        raise ValueError(f'Unsupported Nilou action: {key}')
    return effects
