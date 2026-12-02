"""阿蕾奇诺：生命之契、红死之宴、血偿勒令、厄月将升与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/arlecchino.json、constellations/arlecchino.json；未写明的细节（勒令的施加段、
回收与治疗时机、普攻消耗生命之契的间隔）参考 gcsim。单目标：敌人至多带一枚血偿勒令。生命之契记在
``health_states[阿蕾奇诺].bond``，显式接口须先 ``initialize_health``。突破一击败敌人、突破四与二命的抗性、
一命抗打断不模拟。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.extensions.registry import character_input
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import cast_directive_tick
from .definition import (CHARACTER_ID, DEFINITION, MASQUE_NAME, DIRECTIVE_NAME, BURST_HEAL_NAME, PASSIVE_NAME, C6_NAME,
                         PASSIVE_PYRO_BONUS, SKILL_BOND_LIMIT, SKILL_LIMIT_DURATION, DIRECTIVE_DURATION, DIRECTIVE_TICKS, DUE_BOND,
                         A1_UPGRADE, C1_BONUS, C6_BURST_RATIO, C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_DURATION, C6_INTERVAL, CHARGED_PARAMS)
from .models import ArlecchinoState

ID = CHARACTER_ID
SOURCE = 'character:arlecchino'
BASIC_ATTACKS = {
    'normal_attack_1': ('normal_attack_1',),
    'normal_attack_2': ('normal_attack_2',),
    'normal_attack_3': ('normal_attack_3',),
    'normal_attack_4': ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    'normal_attack_5': ('normal_attack_5',),
    'normal_attack_6': ('normal_attack_6',),
    'charged_attack': ('charged_attack',),
    'plunge_collision': ('plunge_collision',),
    'low_plunge': ('low_plunge',),
    'high_plunge': ('high_plunge',),
}
MASQUE_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def record_rule(key, applied, message, **details):
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def origin(rule):
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def state_event(effects, key, operation, duration=None, amount=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'arlecchino.{key}', operation=operation,
                                           duration=duration, amount=amount))


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, ArlecchinoState())
    if state.c6 and cons_of(member) < 6:
        raise ValueError('Arlecchino C6 crit bonus requires constellation 6')


def own_key(skill):
    if skill.source is None or skill.source.character_id != ID:
        return None
    return skill.source.key


# ---- 生命之契 -------------------------------------------------------------------------------

def bond_ratio(request):
    """当前生命之契占生命值上限的比例；未初始化生命值时为 0。"""
    health = request.health_states.get(ID)
    return 0 if health is None else health.bond_ratio


def masque_active(request):
    return bond_ratio(request) >= DEFINITION.named_parameter('masque_threshold', 10)


def change_bond(request, effects, amount, reason):
    """赋予（正）或消耗（负）生命之契；未初始化生命值时跳过并记录。"""
    if not amount:
        return
    if ID not in request.health_states:
        record_rule('bond', False, '未初始化生命值：不结算生命之契', reason=reason, amount=amount)
        return
    settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=amount, reason='bond')], effects)
    record_rule('bond', True, '生命之契变化', reason=reason, amount=amount,
                ratio=request.health_states[ID].bond_ratio)


# ---- 红死之宴与命中修正 ----------------------------------------------------------------------

def apply_hit_modifiers(request, resolution, context, effects):
    """红死之宴：转为火元素伤害，普攻按生命之契追加伤害；六命：爆发按生命之契追加伤害。"""
    skill = resolution.skill
    key = own_key(skill)
    if key is None or skill.reaction_damage is not None:
        return
    index, member = owner(request)
    if skill.damage_type in MASQUE_DAMAGE_TYPES and masque_active(request):
        if skill.element != Element.PYRO:
            resolution.skill = skill = skill.model_copy(update={'element': Element.PYRO})
        if skill.damage_type == 'normal':
            ratio = DEFINITION.named_parameter('masque_bonus', skill.source.level)
            if cons_of(member) >= 1:
                ratio += C1_BONUS / 100
            add(request, resolution, index, ratio * bond_ratio(request), 'masque', MASQUE_NAME)
    elif key == 'burst' and cons_of(member) >= 6:
        add(request, resolution, index, C6_BURST_RATIO / 100 * bond_ratio(request), 'c6', C6_NAME)


def add(request, resolution, index, ratio, rule, name):
    if ratio <= 0:
        return
    addition = ratio * resolve_member_stats(request, index)['attack']
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=name, origin=origin(rule), recipient_id=ID,
                                                values={'additive_base_damage': addition}, category='modifier'))
    record_rule(rule, True, f'{name}：按生命之契追加伤害', addition=addition)


def consume_ready(context):
    """本段命中是否通过 0.03 秒的消耗间隔：按帧战斗逐段填写 ``HitContext.character_inputs``；未提供时视为通过。"""
    return character_input(context, ID, hit=True).consume_ready is not False


def after_hit(request, resolution, context, effects, health_events):
    """红死之宴普攻命中消耗 7.5% 当前生命之契（每 0.03 秒至多一次）；万相化灰的切斩命中施加血偿勒令。"""
    if not context.hit:
        return
    key = own_key(resolution.skill)
    if key is None:
        return
    if resolution.skill.damage_type == 'normal' and masque_active(request):
        if not consume_ready(context):
            record_rule('masque', False, '消耗间隔中：本段不消耗生命之契')
            return
        consume = DEFINITION.named_parameter('masque_consume', 10)
        change_bond(request, effects, -consume * request.health_states[ID].bond, 'masque')
    elif key == 'skill_cleave':
        apply_directive(request, effects)


# ---- 血偿勒令 -------------------------------------------------------------------------------

def apply_directive(request, effects):
    """施加血偿勒令（二命直接为结），并开始 35 秒的生命之契上限窗口。"""
    index, member = owner(request)
    state = request.character_states[ID]
    a1 = member.character.ascension >= 1
    state.directive, state.directive_level = True, 2 if cons_of(member) >= 2 and a1 else 1
    level = DEFINITION.action_level(request, 'combat2')
    state_event(effects, 'directive', 'refresh', DIRECTIVE_DURATION)
    if a1 and state.directive_level == 1:
        state_event(effects, 'directive_upgrade', 'refresh', A1_UPGRADE)
    interval = DEFINITION.named_parameter('directive_interval', level)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='arlecchino.directive', source_id=ID, name=DIRECTIVE_NAME, target='enemy',
        duration=interval * DIRECTIVE_TICKS, action=cast_directive_tick(level=level, level_mode='final'),
        interval=interval))
    maximum = resolve_member_stats(request, index)['hp']
    state.limit, state.limit_bond, state.limit_max = True, 0, SKILL_BOND_LIMIT / 100 * maximum
    state_event(effects, 'limit', 'refresh', SKILL_LIMIT_DURATION)
    record_rule('directive', True, f'施加{DIRECTIVE_NAME}', level=state.directive_level, limit=state.limit_max)


def absorb_directive(request, effects):
    """重击或爆发回收血偿勒令：赋予 65%（结：130%）生命值上限的生命之契，不超过战技窗口的剩余上限。"""
    state = request.character_states[ID]
    if not state.directive:
        return
    index, _ = owner(request)
    level = state.directive_level
    ratio = DUE_BOND if level >= 2 else DEFINITION.named_parameter('directive_bond', 10) * 100
    gain = ratio / 100 * resolve_member_stats(request, index)['hp']
    if state.limit:
        gain = max(0, min(state.limit_max - state.limit_bond, gain))
        state.limit_bond += gain
    state.directive, state.directive_level = False, 0
    state_event(effects, 'directive', 'clear')
    state_event(effects, 'directive_upgrade', 'clear')
    # 回收通知：按帧战斗据此结算二命厄月血火与四命（amount 为回收的勒令等级）。
    state_event(effects, 'absorb', 'consume', amount=level)
    record_rule('absorb', True, f'回收{DIRECTIVE_NAME}', level=level, bond=gain)
    change_bond(request, effects, gain, 'absorb')


# ---- Buff 与治疗 -----------------------------------------------------------------------------

def collect_buffs(request, index):
    """唯厄月可知晓的火元素伤害加成；六命暴击加成（普攻与爆发）。只读查询。"""
    state = request.character_states.get(ID)
    own, member = owner(request)
    if state is None or member is None or index != own:
        return []
    result = [_buff('passive', name=PASSIVE_NAME, elemental_damage_bonus={Element.PYRO: PASSIVE_PYRO_BONUS})]
    if state.c6:
        result.append(_buff('c6', name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE,
                            damage_types=['normal', 'burst']))
    return result


def modify_healing(request, phase, healing, index, effects):
    """阿蕾奇诺只能通过厄月将升恢复生命值：其他治疗无效，也不抵消生命之契（gcsim 同）。"""
    target = request.party[index]
    if target.character.id != ID or healing.amount <= 0:
        return
    caster = request.party[request.caster_index].character.id
    if caster == ID and healing.name == BURST_HEAL_NAME:
        return
    healing.amount = 0
    record_rule('passive', True, '只能通过厄月将升恢复生命值：本次治疗无效', healing=healing.name)


# ---- 动作入口 -------------------------------------------------------------------------------

def cast_skill(request, effects, member, cons):
    level = DEFINITION.action_level(request, 'combat2')
    effects.damages = [DEFINITION.damage('skill_spike', level, 'final'), DEFINITION.damage('skill_cleave', level, 'final')]
    state = request.character_states[ID]
    if cons >= 6 and state.c6_ready:
        state.c6, state.c6_ready = True, False
        state_event(effects, 'c6', 'refresh', C6_DURATION)
        state_event(effects, 'c6_icd', 'refresh', C6_INTERVAL)
        record_rule('c6', True, '施放万相化灰：普攻与爆发暴击提升', duration=C6_DURATION)


def cast_burst(request, effects):
    """回收勒令、造成伤害，并按回收后的生命之契与攻击力治疗自己（治疗先抵消生命之契）。"""
    absorb_directive(request, effects)
    level = DEFINITION.action_level(request, 'combat3')
    effects.damages = [DEFINITION.damage('burst', level, 'final')]
    health = request.health_states.get(ID)
    bond = 0 if health is None else health.bond
    flat = DEFINITION.named_parameter('burst_heal_bond', level) * bond
    effects.healings.append(HealingEffect(target='caster', healing=Healing(
        name=BURST_HEAL_NAME, scaling_stat=ScalingStat.ATTACK,
        multiplier=DEFINITION.named_parameter('burst_heal_attack', level) * 100, flat=flat)))


def early_cancel(params):
    """重击是否提前取消（gcsim ``charge[early_cancel=1]``：只回收血偿勒令，不造成伤害）。"""
    unknown = set(params) - CHARGED_PARAMS
    if unknown:
        raise ValueError(f'Arlecchino charged_attack does not accept parameters: {", ".join(sorted(unknown))}')
    return params.get('early_cancel', 0) > 0


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        if key == 'charged_attack':
            absorb_directive(request, effects)
            if early_cancel(request.action.params):
                return effects
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages = [DEFINITION.damage(name, level, 'final') for name in BASIC_ATTACKS[key]]
    elif key == 'skill':
        cast_skill(request, effects, member, cons)
    elif key == 'directive_tick':
        if not state.directive:
            raise ValueError('Blood-Debt Directive ticks require an active directive')
        effects.damages = [DEFINITION.damage('directive_tick', request.action.level, request.action.level_mode)]
    elif key == 'burst':
        cast_burst(request, effects)
    elif key == 'c2_bloodfire':
        if cons < 2:
            raise ValueError('Balemoon Bloodfire requires constellation 2')
        effects.damages = [DEFINITION.damage('c2_bloodfire', 10, 'final')]
    else:
        raise ValueError(f'Unsupported Arlecchino action: {key}')
    return effects


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('directive', 'directive_upgrade', 'limit', 'c6', 'c6_icd')


def expire_arlecchino(request, key):
    """推进指定状态并返回新请求：directive（勒令消失）、directive_upgrade（升级为结）、limit（上限窗口结束）、
    c6（六命暴击加成结束）或 c6_icd（可再次触发六命）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'directive':
        state.directive, state.directive_level = False, 0
    elif key == 'directive_upgrade':
        if state.directive and state.directive_level == 1:
            state.directive_level = 2
            record_rule('a1', True, '血偿勒令升级为结')
            return
    elif key == 'limit':
        state.limit, state.limit_bond, state.limit_max = False, 0, 0
    elif key == 'c6':
        state.c6 = False
    elif key == 'c6_icd':
        state.c6_ready = True
    else:
        raise ValueError(f'Unknown Arlecchino effect: {key}')
    record_rule('directive' if key.startswith('directive') or key == 'limit' else 'c6', True,
                f'阿蕾奇诺状态 {key} 推进')
