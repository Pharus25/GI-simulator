"""哥伦比娅：引力涟漪与引力值、引力干涉、月露涤荡、月之领域、月曜修正与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/columbina.json、constellations/columbina.json；帧数、引力值积攒速度与
平局判定参考 gcsim。单目标：角色始终位于月之领域中。
突破四的额外雷击与月笼额外攻击通过 ``reaction_extra_hit`` 声明概率，由元素系统抽取；山月草露由按帧适配器发放。
未实现：一命满辉月绽放的抗打断（不影响伤害）。二命满辉加成按触发引力干涉时哥伦比娅的生命值上限计算（gcsim 实时读取）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, ShieldEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills import lunar
from .definition import (
    CHARACTER_ID, DEFINITION, MOONDEW_HITS, GRAVITY_LB_HITS, A1_DURATION, A1_MAX_STACKS, A1_CRIT_RATE,
    LUNAR_BASE_PER_1000_HP, LUNAR_BASE_MAX, C1_INTERVAL, C1_ENERGY, C1_SHIELD_HP, C1_SHIELD_DURATION, C2_HP,
    C2_DURATION, C2_ATTACK_HP, C2_MASTERY_HP, C2_DEFENSE_HP, C4_ENERGY, C4_INTERVAL, C4_FLAT_HP, C6_CRIT_DAMAGE,
    C6_DURATION, A4_EXTRA_HIT_CHANCE, LUNAR_TYPES, LUNAR_OF_TYPE, ELEMENTS_OF_TYPE, SKILL_FRAME, RIPPLE_NAME, INTERFERENCE_NAME,
    DOMAIN_NAME, A1_BUFF_NAME, C1_NAME, C2_BUFF_NAME, C4_NAME, C6_NAME, elevation,
)
from .models import ColumbinaState

ID = CHARACTER_ID
SOURCE = 'character:columbina'
LUNAR_REACTIONS = {Reaction(v): k for k, v in LUNAR_OF_TYPE.items()}
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
GRAVITY_KEYS = {f'gravity_{kind}': kind for kind in LUNAR_TYPES}
TYPE_ELEMENTS = {'lc': Element.ELECTRO, 'lb': Element.DENDRO, 'lcr': Element.GEO}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'columbina.{key}', operation=operation, duration=duration))


def max_hp(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)['hp']


def lunar_skill(key, level=None):
    kind = GRAVITY_KEYS.get(key, 'lb')
    return DEFINITION.damage(key, level, 'final').model_copy(update={'reaction_damage': Reaction(LUNAR_OF_TYPE[kind])})


def gleam(request):
    return lunar.moonsign_level(request) >= 2


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ColumbinaState())
    if not isinstance(state, ColumbinaState):
        raise ValueError('Invalid Columbina state')
    if state.c2_type is not None and cons_of(member) < 2:
        raise ValueError('Columbina Lunar Brilliance requires constellation 2')
    if state.c6_types and cons_of(member) < 6:
        raise ValueError('Columbina C6 crit bonus requires constellation 6')


def reaction_capabilities(request):
    """月兆祝赐：感电 / 绽放 / 水元素结晶转为月感电 / 月绽放 / 月结晶；哥伦比娅计为月兆角色。"""
    return lunar.capabilities(ID, set(LUNAR_REACTIONS))


# ---- 引力值与引力干涉 ------------------------------------------------------------------------

def gain_gravity(state, kind):
    """引力涟漪存在时，队伍触发月曜反应或造成月曜反应伤害：记录类型并请求续期积攒窗口。"""
    if not state.ripple:
        return
    state.gravity_last, state.gravity_signal = kind, True


def dominant_type(request, state):
    """积攒最多引力值的类型；全为零时按队伍雷 / 草 / 岩角色数决定（gcsim，平局取靠前者）。"""
    values = [getattr(state, f'gravity_{kind}') for kind in LUNAR_TYPES]
    if max(values) > 0:
        return LUNAR_TYPES[values.index(max(values))]
    counts = [sum(m.character.element == element for m in request.party)
              for element in (Element.ELECTRO, Element.DENDRO, Element.GEO)]
    return LUNAR_TYPES[counts.index(max(counts))]


def clear_gravity(state):
    state.gravity_lc = state.gravity_lb = state.gravity_lcr = 0.0


def interference(request, effects, state, member, kind):
    """一次引力干涉的伤害与附带效果（突破一、一命满辉、二命、四命）。"""
    cons = cons_of(member)
    level = state.skill_level
    count = GRAVITY_LB_HITS if kind == 'lb' else 1
    effects.damages = [lunar_skill(f'gravity_{kind}', level) for _ in range(count)]
    record_rule('interference', True, f'{INTERFERENCE_NAME}·{LUNAR_OF_TYPE[kind]}', hits=count)
    hp = max_hp(request)
    if member.character.ascension >= 1:
        state.a1_stacks = min(A1_MAX_STACKS, state.a1_stacks + 1)
        record_rule('a1', True, f'获得{A1_BUFF_NAME}', stacks=state.a1_stacks)
        state_event(effects, 'a1', 'refresh', A1_DURATION)
    full = gleam(request)
    active = request.party[request.active_index].character.id
    if cons >= 1 and full:
        if kind == 'lc':
            record_rule('c1', True, '满辉·月感电：当前场上角色恢复元素能量', energy=C1_ENERGY)
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=active,
                                                     amount=C1_ENERGY, reason=C1_NAME))
        elif kind == 'lcr':
            absorption = hp * C1_SHIELD_HP / 100
            record_rule('c1', True, '满辉·月结晶：唤出雨海护盾', absorption=absorption)
            effects.emitted_events.append(ShieldEvent(source_id=ID, target_id=active, absorption=absorption,
                                                      duration=C1_SHIELD_DURATION))
    if cons >= 2:
        state.c2_type, state.c2_hp = kind, hp
        record_rule('c2', True, f'获得{C2_BUFF_NAME}', reaction=kind)
        state_event(effects, 'c2', 'refresh', C2_DURATION)
    state.c4_flat = 0.0
    if cons >= 4:
        if state.c4_ready:
            state.c4_ready = False
            state.c4_flat = hp * C4_FLAT_HP[kind] / 100
            state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL)
            record_rule('c4', True, '引力干涉：恢复能量并提升伤害', energy=C4_ENERGY, flat=state.c4_flat)
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                     amount=C4_ENERGY, reason=C4_NAME))
        else:
            record_rule('c4', False, '四命限频中')


# ---- 事件与修正 ---------------------------------------------------------------------------------

def on_event(request, event, effects):
    """月曜反应：积攒引力值；六命月之领域中按参与元素提升暴击伤害。"""
    if not isinstance(event, ReactionEvent) or event.reaction not in LUNAR_REACTIONS:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    kind = LUNAR_REACTIONS[event.reaction]
    gain_gravity(state, kind)
    if cons_of(member) >= 6 and state.domain:
        state.c6_types = {*state.c6_types, kind}
        record_rule('c6', True, '月之领域中触发月曜反应，对应元素暴击伤害提升', reaction=kind)
        state_event(effects, f'c6_{kind}', 'refresh', C6_DURATION)


def on_reaction_damage(request, event, effects):
    reaction = event.result.breakdown.reaction
    state = request.character_states.get(ID)
    if reaction in LUNAR_REACTIONS and state is not None:
        gain_gravity(state, LUNAR_REACTIONS[reaction])


def reaction_extra_hit(request, reaction):
    """突破四：月之领域中，雷暴云雷击与月笼谐奏的每次攻击有 33% 概率额外进行一次。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if (state is None or member is None or not state.domain or member.character.ascension < 4
            or reaction not in (Reaction.LUNAR_CHARGED, Reaction.LUNAR_CRYSTALLIZE)):
        return 0
    return A4_EXTRA_HIT_CHANCE


def apply_hit_modifiers(request, resolution, context, effects):
    """四命：本次引力干涉的每段伤害追加生命值上限比例的伤害（在反应修正中加算）。"""
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or skill.source is None
            or skill.source.character_id != ID or skill.source.key not in GRAVITY_KEYS):
        return
    state = request.character_states[ID]
    if state.c4_flat:
        state.c4_apply = True


def prepare_reaction_damage(request, damage, effects):
    """月曜反应：月兆祝赐基础伤害、月之领域增伤、命座擢升；四命引力干涉加算。按贡献者修正。"""
    if damage.reaction not in LUNAR_REACTIONS:
        return
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    fields = {'base_damage_bonus': lunar.base_bonus(max_hp(request), 1000, LUNAR_BASE_PER_1000_HP, LUNAR_BASE_MAX)}
    if state.domain:
        fields['damage_bonus'] = DEFINITION.named_parameter('domain_bonus', state.burst_level) * 100
    lift = elevation(cons_of(member))
    if lift:
        fields['elevation'] = lift
    if state.c4_apply:
        state.c4_apply = False
        fields['additive_base_damage'] = state.c4_flat
    for contribution in damage.contributors:
        own = {**fields}
        if contribution.source_id != ID:
            own.pop('additive_base_damage', None)
        contribution.modifiers.append(ReactionModifier(name='哥伦比娅·月曜修正', reactions={damage.reaction}, **own))
    record_rule('lunar_base', True, '月曜反应修正', **fields)


def collect_buffs(request, index):
    """突破一月诱；二命皎辉（生命值，满辉时当前场上角色按类型获得属性）；六命暴击伤害。只读。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None:
        return []
    result = []
    if index == own_index and state.a1_stacks and member.character.ascension >= 1:
        result.append(_buff('a1', name=A1_BUFF_NAME, crit_rate=A1_CRIT_RATE * state.a1_stacks))
    if state.c2_type is not None and cons_of(member) >= 2:
        if index == own_index:
            result.append(_buff('c2', name=C2_BUFF_NAME, hp_percent=C2_HP))
        if index == request.active_index and gleam(request):
            fields = {'lc': {'flat_attack': state.c2_hp * C2_ATTACK_HP / 100},
                      'lb': {'elemental_mastery': state.c2_hp * C2_MASTERY_HP / 100},
                      'lcr': {'flat_defense': state.c2_hp * C2_DEFENSE_HP / 100}}[state.c2_type]
            result.append(_buff('c2', name=f'{C2_BUFF_NAME}·满辉', **fields))
    if state.c6_types and cons_of(member) >= 6:
        elements = {Element[e.upper()] for kind in state.c6_types for e in ELEMENTS_OF_TYPE[kind]}
        result.append(_buff('c6', name=C6_NAME, elemental_crit_damage={e: C6_CRIT_DAMAGE for e in elements}))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('domain', 'a1', 'c2', 'c1_icd', 'c4_icd', *(f'c6_{kind}' for kind in LUNAR_TYPES))


def expire_columbina(request, key):
    """结束指定状态并返回新请求：ripple、domain、a1、c2、c6_lc / c6_lb / c6_lcr，或 c1_icd / c4_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'ripple':
        state.ripple = False
        clear_gravity(state)
    elif key == 'domain':
        state.domain = False
    elif key == 'a1':
        state.a1_stacks = 0
    elif key == 'c2':
        state.c2_type, state.c2_hp = None, 0
    elif key in ('c1_icd', 'c4_icd'):
        setattr(state, key.replace('_icd', '_ready'), True)
    elif key.startswith('c6_') and key[3:] in LUNAR_TYPES:
        state.c6_types = state.c6_types - {key[3:]}
    else:
        raise ValueError(f'Unknown Columbina effect: {key}')
    record_rule('expire', True, f'哥伦比娅状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def cast_skill(request, effects, state, member, level):
    state.skill_level = level
    effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    if not state.ripple:
        clear_gravity(state)
    state.ripple = True
    duration = DEFINITION.named_parameter('ripple_duration', level)
    record_rule('ripple', True, f'唤出{RIPPLE_NAME}', duration=duration)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='columbina.ripple', source_id=ID, name=RIPPLE_NAME, target='enemy',
        duration=duration + SKILL_FRAME / 60, action=DEFINITION.action('ripple_tick', level, 'final')))
    if cons_of(member) >= 1:
        if state.c1_ready:
            state.c1_ready = False
            state.c1_pending = True
            state_event(effects, 'c1_icd', 'refresh', C1_INTERVAL)
            record_rule('c1', True, f'施放战技，立即触发{INTERFERENCE_NAME}', reaction=dominant_type(request, state))
        else:
            record_rule('c1', False, '一命限频中')


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Columbina actions require Columbina as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key == 'charged_moondew' or (key == 'charged_attack' and state.moondew_pending):
        state.moondew_pending = False
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [lunar_skill('moondew_cleanse', level) for _ in range(MOONDEW_HITS)]
        record_rule('moondew', True, '消耗一枚草露，进行月露涤荡')
    elif key in BASIC_ATTACKS:
        effects.damages.append(DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final'))
    elif key == 'skill':
        cast_skill(request, effects, state, member, DEFINITION.action_level(request, 'combat2'))
    elif key == 'ripple_tick':
        if not state.ripple:
            raise ValueError('Gravity Ripple attack requires an active Gravity Ripple')
        effects.damages.append(DEFINITION.damage('ripple', state.skill_level, 'final'))
    elif key in GRAVITY_KEYS:
        interference(request, effects, state, member, GRAVITY_KEYS[key])
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        state.domain, state.burst_level = True, level
        duration = DEFINITION.named_parameter('domain_duration', level)
        record_rule('domain', True, f'展开{DOMAIN_NAME}', duration=duration)
        state_event(effects, 'domain', 'refresh', duration)
    else:
        raise ValueError(f'Unsupported Columbina action: {key}')
    return effects
