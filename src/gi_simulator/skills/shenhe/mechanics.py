"""申鹤：动作效果、冰翎、领域与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/shenhe.json、constellations/shenhe.json。
冰翎追加值读取申鹤命中时的当前攻击力，作为基础伤害加在受益角色的倍率之前。
本地命座描述中二命只提高冰元素伤害的暴击伤害；未接入 gcsim 中星反应相关的二命效果。
"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect,
                                         SkillAction)
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (charged_attack, high_plunge, low_plunge, normal_attack_1, normal_attack_2,
                      normal_attack_3, normal_attack_4_hit_1, normal_attack_4_hit_2, normal_attack_5,
                      plunge_collision, skill_press, skill_hold, burst, burst_tick, cast_field_tick)
from .buffs import burst_shred, field_cryo_bonus, field_cryo_crit_damage, mantra_bonus, seal_bonus
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BURST_NAME, QUILL_NAME, QUILL_DAMAGE_TYPES,
                         C6_FREE_DAMAGE_TYPES, A4_PRESS_DURATION, A4_HOLD_DURATION, C4_MAX_STACKS,
                         C4_DURATION, burst_duration)
from .models import ShenheState

ID = CHARACTER_ID
SOURCE = 'character:shenhe'

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4_hit_1, normal_attack_4_hit_2),
    'normal_attack_5': (normal_attack_5,),
    'charged_attack': (charged_attack,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}
SKILL_DAMAGE = {'skill': skill_press, 'skill_hold': skill_hold}


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'shenhe.{key}', operation=operation,
                                           duration=duration))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ShenheState())
    if not isinstance(state, ShenheState):
        raise ValueError('Invalid Shenhe state')
    cons = constellation_level(member.character, member.constellation)
    if (state.c4_stacks or state.c4_pending) and cons < 4:
        raise ValueError('Skyfrost Mantra stacks require constellation 4')
    outsiders = set(state.quill) - {m.character.id for m in request.party}
    if outsiders:
        raise ValueError(f'Icy Quill holders must belong to the party: {sorted(outsiders)}')


# ---- 元素战技：冰翎、突破四、四命 -------------------------------------------------

def consume_mantra(state, cons):
    """四命：施放战技时清除全部霜霄诀，留给本次战技伤害使用。"""
    if cons < 4 or not state.c4_stacks:
        state.c4_pending = 0
        record_rule('c4_consume', False, '未解锁四命或没有霜霄诀层数')
        return
    state.c4_pending, state.c4_stacks = state.c4_stacks, 0
    record_rule('c4_consume', True, '施放战技清除霜霄诀，按层数提高本次战技伤害', stacks=state.c4_pending)


def grant_quill(request, effects, state, key, level):
    """全队每名角色获得独立计数的冰翎；新的施放覆盖剩余次数与持续时间。"""
    hold = key == 'skill_hold'
    stacks = int(DEFINITION.named_parameter('quill_hold_stacks' if hold else 'quill_press_stacks', level))
    duration = DEFINITION.named_parameter('quill_hold_duration' if hold else 'quill_press_duration', level)
    state.quill = {m.character.id: stacks for m in request.party}
    state.quill_level = level
    record_rule('quill_grant', True, f'{"长按" if hold else "点按"}战技为全队施加冰翎',
                stacks=stacks, duration=duration, level=level)
    state_event(effects, 'quill', 'refresh', duration)


def grant_a4(request, effects, member, key):
    hold = key == 'skill_hold'
    rule = 'a4_hold' if hold else 'a4_press'
    if member.character.ascension < 4:
        record_rule(rule, False, '未解锁突破四天赋')
        return
    record_rule(rule, True, '施放战技后全队获得缚灵通真法印增伤')
    for index in range(len(request.party)):
        effect = AppliedEffect(effect_id=f'shenhe.{rule}', source_id=ID, target='member', target_index=index,
                               duration=A4_HOLD_DURATION if hold else A4_PRESS_DURATION,
                               buff=seal_bonus(hold), origin=origin(rule))
        effects.immediate_effects.append(effect)
        effects.applied_effects.append(effect)


# ---- 元素爆发：领域 ---------------------------------------------------------------

def open_burst_field(request, effects, caster, cons, level, base_level):
    duration = burst_duration(level, cons)
    shred = DEFINITION.named_parameter('burst_resistance_shred', level) * 100
    record_rule('burst_field', True, '箓灵结成领域：降低冰与物理抗性并持续造成冰元素伤害',
                duration=duration, resistance_shred=shred)
    effect = AppliedEffect(effect_id='shenhe.burst_field', source_id=ID, target='enemy', duration=duration,
                           buff=burst_shred(shred), origin=origin('burst_field'))
    effects.immediate_effects.append(effect)
    effects.applied_effects.append(effect)
    request.character_states[ID].field_active = True
    state_event(effects, 'field', 'refresh', duration)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='shenhe.burst_field', source_id=caster.id, name=BURST_NAME, target='enemy',
        duration=duration, action=cast_field_tick(level=base_level, level_mode=request.action.level_mode),
        # 上游只给出持续时间；按帧战斗的首跳与间隔见 battle_timings.json periods。
        interval=None,
        # 持续伤害锁定面板（KQM）；领域内的突破一、二命，以及突破四的增伤属于 KQM 所说的直接增益，
        # 不锁定，命中时实时判断。
        snapshot=True, dynamic_mechanisms=[f'{SOURCE}.{rule}' for rule in ('a1_field', 'c2_field', 'a4_press', 'a4_hold')],
    ))


def collect_buffs(request, index):
    """箓灵领域中的当前场上角色：突破一冰伤加成、二命冰元素暴伤。只读查询。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.field_active or index != request.active_index:
        return []
    cons = constellation_level(member.character, member.constellation)
    result = []
    if member.character.ascension >= 1:
        result.append(field_cryo_bonus())
    if cons >= 2:
        result.append(field_cryo_crit_damage())
    return result


# ---- 命中：冰翎增伤与四命叠层 --------------------------------------------------------

def apply_hit_modifiers(request, resolution, context, effects):
    apply_mantra(request, resolution)
    apply_quill(request, resolution, effects)


def apply_mantra(request, resolution):
    """申鹤自己的战技命中使用施放时清除的霜霄诀层数，只生效一次。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (state is None or not state.c4_pending or request.party[request.caster_index].character.id != ID
            or skill.damage_type != 'skill' or skill.source is None or skill.source.key not in ('skill_press', 'skill_hold')):
        return
    resolution.buffs.append(mantra_bonus(state.c4_pending))
    record_rule('c4_consume', True, '霜霄诀提高本次战技伤害', stacks=state.c4_pending)
    state.c4_pending = 0


def apply_quill(request, resolution, effects):
    state = request.character_states.get(ID)
    index, member = owner(request)
    if state is None or member is None:
        return
    skill = resolution.skill
    holder = request.party[request.caster_index].character.id
    remaining = state.quill.get(holder, 0)
    if not remaining:
        return
    if skill.element != Element.CRYO or skill.damage_type not in QUILL_DAMAGE_TYPES or skill.reaction_damage is not None:
        record_rule('quill_consume', False, '本段不是适用的冰元素伤害', holder=holder)
        return
    cons = constellation_level(member.character, member.constellation)
    addition = DEFINITION.named_parameter('quill_attack_ratio', state.quill_level) * resolve_member_stats(request, index)['attack']
    free = cons >= 6 and skill.damage_type in C6_FREE_DAMAGE_TYPES
    if not free:
        state.quill[holder] = remaining - 1
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=f'{QUILL_NAME}·附加伤害', origin=origin('quill_consume'), recipient_id=holder,
        values={'additive_base_damage': addition}, category='modifier'))
    record_rule('quill_consume', True, '冰翎按申鹤攻击力提高本次冰元素伤害' + ('（六命不消耗）' if free else ''),
                holder=holder, addition=addition, remaining=state.quill[holder])
    if cons >= 4:
        # 层数在本次伤害之后才计入，因此不影响触发它的这次伤害。
        state.c4_stacks = min(C4_MAX_STACKS, state.c4_stacks + 1)
        record_rule('c4_stack', True, '冰翎触发，申鹤获得一层霜霄诀', stacks=state.c4_stacks)
        state_event(effects, 'c4', 'refresh', C4_DURATION)


# ---- 到期 ---------------------------------------------------------------------------

def expire_shenhe(request, key):
    """清除指定状态并返回新请求：quill（冰翎）、field（领域增益）或 c4（霜霄诀）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'quill':
        state.quill = {}
    elif key == 'field':
        state.field_active = False
    elif key == 'c4':
        state.c4_stacks = 0
    else:
        raise ValueError(f'Unknown Shenhe effect: {key}')
    record_rule('field_expire' if key == 'field' else 'quill_expire' if key == 'quill' else 'c4_stack',
                True, f'申鹤状态 {key} 到期')


# ---- 动作入口 -----------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Shenhe actions require Shenhe as caster')
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key not in ('skill', 'skill_hold', 'burst', 'field_tick'):
        raise ValueError(f'Unsupported Shenhe action: {key}')
    member = request.party[request.caster_index]
    cons = constellation_level(caster, member.constellation)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in SKILL_DAMAGE:
        level = DEFINITION.action_level(request, 'combat2')
        consume_mantra(state, cons)
        grant_quill(request, effects, state, key, level)
        grant_a4(request, effects, member, key)
        effects.damages.append(SKILL_DAMAGE[key](level=level, level_mode='final'))
        return effects
    level = DEFINITION.action_level(request, 'combat3')
    if key == 'field_tick':
        if not state.field_active:
            raise ValueError('Shenhe burst tick requires an active Talisman Spirit field')
        effects.damages.append(burst_tick(level=level, level_mode='final'))
        return effects
    effects.damages.append(burst(level=level, level_mode='final'))
    open_burst_field(request, effects, caster, cons, level, request.action.level)
    return effects

