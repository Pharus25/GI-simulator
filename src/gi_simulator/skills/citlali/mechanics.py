"""茜特菈莉：动作效果、夜魂值、白燧、反应与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/citlali.json、constellations/citlali.json。
不模拟护盾承伤与破盾：白曜护盾视为持续到到期。突破四的夜魂值响应 NightsoulBurstEvent：
按帧战斗由 battle/nightsoul.py 自动产生，显式接口由调用方提供。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import (CombatStatus, EnergyEvent, NightsoulBurstEvent, ReactionEvent, ShieldEvent,
                                         StateEvent)
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .buffs import a1_shred, c2_mastery, c6_party_bonus, c6_self_bonus
from .definition import (
    CHARACTER_ID, DEFINITION, BLADE_NAME, A4_NAME, OPAL_FIRE_THRESHOLD, A1_RESISTANCE_SHRED, A1_DURATION,
    A1_NIGHTSOUL, REACTION_GATE, A4_FROSTFALL_EM_RATIO, A4_ICE_STORM_EM_RATIO, A4_NIGHTSOUL, C1_BLADES,
    C1_REACTION_BLADES, C1_BLADE_EM_RATIO, C2_SELF_EM, C2_OTHER_EM, C2_EXTRA_SHRED, C4_NIGHTSOUL,
    C4_ENERGY, C6_MAX_STACKS, A1_REACTIONS, BLADE_DAMAGE_TYPES,
)
from gi_simulator.skills.nightsoul import consumed, generated
from .models import CitlaliState, NIGHTSOUL_MAX, MAX_BLADES

ID = CHARACTER_ID
SOURCE = 'character:citlali'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'citlali.{key}', operation=operation,
                                           duration=duration))


def mastery(request, index):
    return resolve_member_stats(request, index)['elemental_mastery']


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, CitlaliState())
    cons = cons_of(member)
    if state.stellar_blades and cons < 1:
        raise ValueError('Stellar Blades require constellation 1')
    if state.c6_stacks and cons < 6:
        raise ValueError('Cifra of the Secret Law requires constellation 6')


# ---- 夜魂值与白燧 -------------------------------------------------------------------

def update_opal_fire(state, effects, cons):
    """夜魂加持期间夜魂值达到五十点（六命无条件）时进入白燧；新进入时发出激活事件。"""
    if state.opal_fire or not state.blessing or (state.nightsoul < OPAL_FIRE_THRESHOLD and cons < 6):
        return False
    state.opal_fire = True
    record_rule('opal_fire', True, '伊兹帕帕进入白燧状态', nightsoul=state.nightsoul)
    if effects is not None:
        state_event(effects, 'opal_fire', 'activate')
    return True


def gain_points(state, effects, amount, cons, rule, reason):
    """产生夜魂值并发出产生事件；施放战技进入加持时的夜魂值不算产生（gcsim EnterTimedBlessing）。"""
    before = state.nightsoul
    state.nightsoul = min(NIGHTSOUL_MAX, before + amount)
    if rule != 'itzpapa':
        generated(effects, ID, state.nightsoul - before)
    record_rule(rule, True, reason, before=before, after=state.nightsoul)
    return update_opal_fire(state, effects, cons)


def drain_points(state, amount, cons):
    """白燧消耗夜魂值；六命时转为秘律之数。返回白燧是否因此结束。"""
    if not state.opal_fire:
        return False
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    used = before - state.nightsoul
    if cons >= 6 and used:
        state.c6_stacks = min(C6_MAX_STACKS, state.c6_stacks + used)
    if state.nightsoul < .001 and cons < 6:
        state.nightsoul = 0.0
        state.opal_fire = False
        record_rule('nightsoul_drain', True, '夜魂值耗尽，白燧结束')
        return True
    return False


def drain_nightsoul(request, seconds: float):
    """显式接口：调用方推进白燧持续的秒数，返回新请求。"""
    if seconds < 0:
        raise ValueError('seconds must be nonnegative')
    request = request.model_copy(deep=True)
    _, member = owner(request)
    state = request.character_states[ID]
    rate = DEFINITION.named_parameter('opal_drain_per_second', state.skill_level)
    drain_points(state, rate * seconds, cons_of(member))
    return request


# ---- 元素战技 -------------------------------------------------------------------------

def summon_itzpapa(request, effects, index, member, state, level):
    cons = cons_of(member)
    if cons >= 6:
        used, state.nightsoul = state.nightsoul, 0.0
        consumed(effects, ID, used)
        state.c6_stacks = min(C6_MAX_STACKS, used)
        record_rule('c6_stacks', True, '施放战技消耗全部夜魂值，转为秘律之数', stacks=state.c6_stacks)
    state.skill_level = level
    state.blessing = True
    duration = DEFINITION.named_parameter('itzpapa_duration', level)
    record_rule('itzpapa', True, '召唤伊兹帕帕，进入夜魂加持', duration=duration)
    state_event(effects, 'blessing', 'refresh', duration)
    gain_points(state, effects, DEFINITION.named_parameter('skill_nightsoul', level), cons, 'itzpapa',
                '施放战技获得夜魂值')
    if not state.defer_shield:
        raise_shield(request, effects, index, state, level)
    if cons >= 1:
        state.stellar_blades = C1_BLADES
        record_rule('c1_blades', True, '施放战技刷新星刃', blades=state.stellar_blades)


def raise_shield(request, effects, index, state, level):
    """展开白曜护盾；按帧战斗在战技第 37 帧单独调用（gcsim addShield），其余模式随伊兹帕帕一同展开。"""
    duration = DEFINITION.named_parameter('itzpapa_duration', level)
    state.shield_active = True
    state.shield_absorption = (DEFINITION.named_parameter('shield_em_ratio', level) * mastery(request, index)
                               + DEFINITION.named_parameter('shield_flat', level))
    record_rule('itzpapa', True, '展开白曜护盾', absorption=state.shield_absorption)
    state_event(effects, 'shield', 'refresh', duration)
    effects.emitted_events.append(ShieldEvent(source_id=ID, element='cryo', target_id=request.party[request.active_index].character.id,
                                              absorption=state.shield_absorption, duration=duration))


# ---- 反应与夜魂迸发 ---------------------------------------------------------------------

def on_event(request, event, effects):
    if isinstance(event, ReactionEvent) and event.reaction.value in A1_REACTIONS:
        on_reaction(request, event, effects)
    elif isinstance(event, NightsoulBurstEvent):
        on_nightsoul_burst(request, event, effects)


def on_reaction(request, event, effects):
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    if not state.blessing:
        record_rule('a1_shred', False, '伊兹帕帕不在场')
        return
    cons = cons_of(member)
    if member.character.ascension >= 1:
        amount = A1_RESISTANCE_SHRED + (C2_EXTRA_SHRED if cons >= 2 else 0)
        record_rule('a1_shred', True, '冻结或融化降低敌人火水抗性', amount=amount, reaction=event.reaction.value)
        effect = AppliedEffect(effect_id='citlali.a1_shred', source_id=ID, target='enemy', duration=A1_DURATION,
                               buff=a1_shred(amount), origin=origin('a1_shred'))
        effects.applied_effects.append(effect)
        if state.a1_ready:
            state.a1_ready = False
            state_event(effects, 'a1_icd', 'refresh', REACTION_GATE)
            gain_points(state, effects, A1_NIGHTSOUL, cons, 'a1_nightsoul', '冻结或融化恢复夜魂值')
        else:
            record_rule('a1_nightsoul', False, '八秒内已恢复过夜魂值')
    else:
        record_rule('a1_shred', False, '未解锁突破一天赋')
    if cons >= 1:
        if state.c1_ready:
            state.c1_ready = False
            state.stellar_blades = min(MAX_BLADES, state.stellar_blades + C1_REACTION_BLADES)
            state_event(effects, 'c1_icd', 'refresh', REACTION_GATE)
            record_rule('c1_blades', True, '冻结或融化追加星刃', blades=state.stellar_blades)
        else:
            record_rule('c1_blades', False, '八秒内已追加过星刃')


def on_nightsoul_burst(request, event, effects):
    _, member = owner(request)
    state = request.character_states.get(ID)
    if member is None or state is None:
        return
    if member.character.ascension < 4:
        record_rule('a4_nightsoul', False, '未解锁突破四天赋')
        return
    gain_points(state, effects, A4_NIGHTSOUL, cons_of(member), 'a4_nightsoul', '夜魂迸发恢复夜魂值')


def statuses(request):
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key='nightsoul_blessing')]


# ---- 命中修正 ---------------------------------------------------------------------------

def own_key(request, skill):
    if request.party[request.caster_index].character.id != ID or skill.source is None:
        return None
    return skill.source.key if skill.source.character_id == ID else None


def apply_hit_modifiers(request, resolution, context, effects):
    apply_a4(request, resolution)
    apply_blade(request, resolution)


def apply_a4(request, resolution):
    key = own_key(request, resolution.skill)
    ratio = {'frostfall': A4_FROSTFALL_EM_RATIO, 'ice_storm': A4_ICE_STORM_EM_RATIO}.get(key)
    if ratio is None:
        return
    index, member = owner(request)
    if member.character.ascension < 4:
        record_rule('a4_damage', False, '未解锁突破四天赋')
        return
    addition = ratio * mastery(request, index)
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=f'{A4_NAME}·附加伤害', origin=origin('a4_damage'),
        recipient_id=ID, values={'additive_base_damage': addition}, category='modifier'))
    record_rule('a4_damage', True, '按元素精通提高霜陨风暴或冰风暴伤害', addition=addition)


def apply_blade(request, resolution):
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None or not state.stellar_blades:
        return
    skill = resolution.skill
    holder = request.party[request.caster_index].character.id
    if (holder == ID or request.caster_index != request.active_index
            or skill.damage_type not in BLADE_DAMAGE_TYPES or skill.reaction_damage is not None):
        return
    addition = C1_BLADE_EM_RATIO * mastery(request, index)
    state.stellar_blades -= 1
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=f'{BLADE_NAME}·附加伤害', origin=origin('c1_consume'),
        recipient_id=holder, values={'additive_base_damage': addition}, category='modifier'))
    record_rule('c1_consume', True, '星刃按茜特菈莉元素精通提高本次伤害', addition=addition,
                blades=state.stellar_blades)


def after_own_hit(request, resolution, context, effects, health_events):
    key = own_key(request, resolution.skill)
    if key not in ('ice_storm', 'burst_skull', 'frostfall'):
        return
    _, member = owner(request)
    state = request.character_states[ID]
    cons = cons_of(member)
    source = resolution.skill.source
    if key == 'ice_storm':
        gain_points(state, effects, DEFINITION.named_parameter('ice_storm_nightsoul', source.level), cons,
                    'burst_nightsoul', '冰风暴恢复夜魂值')
        # 单目标：只召唤一个宿灵之髑。
        effects.followups.append(FollowupAction(source_id=ID, reason='宿灵之髑', phase='after_hit',
            skill=DEFINITION.damage('burst_skull', source.level, 'final')))
    elif key == 'burst_skull':
        gain_points(state, effects, DEFINITION.named_parameter('skull_nightsoul', source.level), cons,
                    'burst_nightsoul', '宿灵之髑恢复夜魂值')
    elif cons >= 4:
        if not state.c4_ready:
            record_rule('c4_skull', False, '八秒内已召唤过宿灵之髑·黑星')
            return
        state.c4_ready = False
        state_event(effects, 'c4_icd', 'refresh', REACTION_GATE)
        gain_points(state, effects, C4_NIGHTSOUL, cons, 'c4_skull', '召唤宿灵之髑·黑星，恢复夜魂值')
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID,
                                                 amount=C4_ENERGY, reason='茜特菈莉四命'))
        effects.followups.append(FollowupAction(source_id=ID, reason='宿灵之髑·黑星', phase='after_hit',
            skill=DEFINITION.damage('c4_skull', level_mode='final')))


# ---- Buff ------------------------------------------------------------------------------

def collect_buffs(request, index):
    """二命元素精通、六命秘律之数；只读查询。"""
    state = request.character_states.get(ID)
    own_index, member = owner(request)
    if state is None or member is None:
        return []
    cons = cons_of(member)
    result = []
    if cons >= 2:
        if index == own_index:
            result.append(c2_mastery(C2_SELF_EM))
        elif index == request.active_index and (state.shield_active or state.blessing):
            result.append(c2_mastery(C2_OTHER_EM))
    if cons >= 6 and state.c6_stacks:
        result.append(c6_party_bonus(state.c6_stacks))
        if index == own_index:
            result.append(c6_self_bonus(state.c6_stacks))
    return result


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('blessing', 'shield', 'a1_icd', 'c1_icd', 'c4_icd')


def expire_citlali(request, key):
    """清除指定状态并返回新请求：blessing、shield，或 a1_icd / c1_icd / c4_icd（恢复就绪）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'blessing':
        state.opal_fire = False  # 先结束白燧，再结束夜魂加持（模型校验二者关系）
        state.blessing = False
        state.stellar_blades = 0
        state.c6_stacks = 0
        record_rule('blessing_expire', True, '伊兹帕帕退场，夜魂加持结束')
    elif key == 'shield':
        state.shield_active = False
        state.shield_absorption = 0
        record_rule('shield_expire', True, '白曜护盾到期')
    elif key in ('a1_icd', 'c1_icd', 'c4_icd'):
        setattr(state, key.replace('_icd', '_ready'), True)
    else:
        raise ValueError(f'Unknown Citlali effect: {key}')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])
    state = request.character_states[ID]
    effects = ActionEffects()
    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        summon_itzpapa(request, effects, request.caster_index, request.party[request.caster_index], state, level)
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
    elif key == 'frostfall_tick':
        if not state.opal_fire:
            raise ValueError('Frostfall Storm requires Opal Fire')
        # 霜陨风暴按召唤伊兹帕帕时的战技最终等级计算。
        effects.damages.append(DEFINITION.damage('frostfall', state.skill_level, 'final'))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('ice_storm', level, 'final'))
    else:
        raise ValueError(f'Unsupported Citlali action: {key}')
    return effects
