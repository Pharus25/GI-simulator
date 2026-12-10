"""尼可：动作效果、虚己之赐 / 圣祝之引、默观颂祷与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/nicole.json、constellations/nicole.json；触发时序参考 gcsim。
gcsim 在命中前（OnEnemyHit，伤害结算之前）处理奥迹造影、突破四、一命、四命与六命，本项目放在 before_hit：
四命的附加伤害、六命的无视防御与二命减抗作用于触发它的这次命中；而攻击力在 gcsim 中已于命中前锁定，
因此升变得到的三百点攻击力从下一次命中起生效（``theosis_pending``）。
炽光护盾为保护当前场上角色的火元素护盾（``ShieldEvent``）；二命为当前场上角色展开的护盾与尼可施放战技时的护盾重合，不重复产生。
场上角色触发的剧变反应伤害在 gcsim 中同样是一次命中（OnEnemyHit 不区分攻击类型），由 ``on_reaction_damage``
触发奥迹造影、突破四与一命；反应伤害此时已结算，因此由它引起的升变的二命减抗从下一次命中起生效。
"""
from enka.enums.gi import Element
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .definition import (CHARACTER_ID, DEFINITION, KENOSIS_NAME, THEOSIS_NAME, SHIELD_NAME, PROJECTION_NAME,
                         C1_PROJECTION_NAME, C2_NAME, C4_BLESSING_NAME, THEOSIS_ATTACK, A4_SELF_DURATION,
                         PROJECTION_INTERVAL, C1_INTERVAL, C2_ATTACK, C2_SHRED, C2_SHRED_DURATION, C4_DURATION,
                         C4_INTERVAL, C4_ATTACK_RATIO, C4_STACKS, C4_DAMAGE_TYPES, C6_DEFENSE_IGNORE,
                         RITE_PROJECTION_RATIO)
from .models import NicoleState

ID = CHARACTER_ID
SOURCE = 'character:nicole'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack', 'plunge_collision',
                 'low_plunge', 'high_plunge')
PROJECTION_KEYS = ('projection', 'c1_projection')
EXPIRY_KEYS = ('kenosis', 'self_theosis', 'contemplation', 'projection_icd', 'c1_icd', 'c4', 'c4_icd')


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


def state_event(effects, key, operation, duration=None, target=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'nicole.{key}', operation=operation,
                                           duration=duration, target_id=target))


def nicole_attack(request):
    """尼可当前的攻击力（gcsim TotalAtk）：包含本次命中前刚升变、尚未计入面板的圣祝之引。"""
    index, _ = owner(request)
    state = request.character_states.get(ID)
    pending = THEOSIS_ATTACK if state is not None and ID in state.theosis_pending else 0
    return resolve_member_stats(request, index)['attack'] + pending


def own_key(skill):
    source = skill.source
    return source.key if source is not None and source.character_id == ID else None


def member_of(request, identity):
    return next(m for m in request.party if m.character.id == identity)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, NicoleState())
    outsiders = ({*state.theosis, *state.theosis_pending, *state.c4_stacks, *state.c4_cooldown}
                 - {m.character.id for m in request.party})
    if outsiders:
        raise ValueError(f'Nicole effect holders must belong to the party: {sorted(outsiders)}')
    if (state.theosis or state.theosis_pending) and not state.kenosis_active:
        raise ValueError('Guidance of Theosis requires an active Grace of Kenosis')
    if any(state.c4_stacks.values()) and cons_of(member) < 4:
        raise ValueError('Guiding Grace stacks require constellation 4')


# ---- 增益（只读查询） ---------------------------------------------------------------------

def collect_buffs(request, index):
    """虚己之赐（二命另加三百点）与圣祝之引的攻击力加成。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or not state.kenosis_active:
        return []
    result = [_buff('kenosis', name=KENOSIS_NAME, flat_attack=state.kenosis_attack)]
    if cons_of(member) >= 2:
        result.append(_buff('c2', name=f'{KENOSIS_NAME}·二命', flat_attack=C2_ATTACK))
    if request.party[index].character.id in state.theosis:
        result.append(_buff('theosis', name=THEOSIS_NAME, flat_attack=THEOSIS_ATTACK))
    return result


# ---- 元素战技 ---------------------------------------------------------------------------

def cast_skill(request, effects, index, level):
    """清除旧的虚己之赐与圣祝之引，按此时尼可的攻击力赋予全队虚己之赐，并展开炽光护盾。"""
    state = request.character_states[ID]
    state.kenosis_active, state.kenosis_attack = False, 0
    state.theosis, state.theosis_pending = [], []
    attack = resolve_member_stats(request, index)['attack']
    state.kenosis_attack = min(attack * DEFINITION.named_parameter('kenosis_attack_ratio', level),
                               DEFINITION.named_parameter('kenosis_attack_max', level))
    state.kenosis_active = True
    duration = DEFINITION.named_parameter('kenosis_duration', level)
    record_rule('skill', True, '全队获得虚己之赐', attack=state.kenosis_attack, duration=duration)
    state_event(effects, 'kenosis', 'refresh', duration)
    state_event(effects, 'self_theosis', 'clear')
    absorption = (DEFINITION.named_parameter('shield_attack_ratio', level) * attack
                  + DEFINITION.named_parameter('shield_flat', level))
    record_rule('skill', True, f'展开{SHIELD_NAME}', absorption=absorption)
    effects.emitted_events.append(ShieldEvent(source_id=ID, element='pyro', target_id=request.party[request.active_index].character.id,
                                              absorption=absorption,
                                              duration=DEFINITION.named_parameter('shield_duration', level)))
    effects.damages.append(DEFINITION.damage('skill', level, 'final'))


# ---- 升变：圣祝之引 ---------------------------------------------------------------------

def c2_effect(request, identity):
    element = member_of(request, identity).character.element
    return AppliedEffect(
        effect_id=f'nicole.c2_{element.name.lower()}', source_id=ID, target='enemy', duration=C2_SHRED_DURATION,
        origin=origin('c2'), buff=_buff('c2', name=f'{C2_NAME}·抗性降低',
                                        elemental_resistance_shred={element: C2_SHRED}))


def upgrade(request, effects, identity, resolution=None):
    """``identity`` 的虚己之赐升变为圣祝之引；``resolution`` 为触发它的命中（命中前触发时）。

    命中前触发的升变先记入 ``theosis_pending``，攻击力加成在本次命中之后生效；二命减抗与四命次数立即生效。
    返回是否升变。
    """
    state = request.character_states[ID]
    _, member = owner(request)
    if not state.kenosis_active:
        return False
    cons = cons_of(member)
    if identity not in state.theosis and identity not in state.theosis_pending:
        (state.theosis_pending if resolution is not None else state.theosis).append(identity)
    record_rule('theosis', True, f'{KENOSIS_NAME}升变为{THEOSIS_NAME}', target=identity)
    if identity == ID and cons < 6:
        state_event(effects, 'self_theosis', 'refresh', A4_SELF_DURATION)
    # 按帧战斗据此每 0.3 秒刷新二命减抗（gcsim c2Ticker），每次升变重新计时。
    state_event(effects, 'theosis', 'activate', target=identity)
    if cons >= 2:
        apply_c2(request, effects, identity, resolution)
    if cons >= 4 and identity not in state.c4_cooldown:
        state.c4_cooldown.append(identity)
        state.c4_stacks[identity] = C4_STACKS
        record_rule('c4', True, f'获得{C4_BLESSING_NAME}', target=identity, stacks=C4_STACKS)
        state_event(effects, 'c4', 'refresh', C4_DURATION, target=identity)
        state_event(effects, 'c4_icd', 'refresh', C4_INTERVAL, target=identity)
    if identity == ID and cons >= 6:
        for other in request.party:
            if other.character.id != ID:
                upgrade(request, effects, other.character.id, resolution)
    return True


def apply_c2(request, effects, identity, resolution):
    """二命：按升变角色的元素降低敌人抗性（同元素不叠加）；命中前升变时本次同元素命中即受影响。"""
    effect = c2_effect(request, identity)
    effects.applied_effects.append(effect)
    record_rule('c2', True, '圣祝之引降低敌人对应元素抗性', target=identity, shred=C2_SHRED)
    if resolution is None or resolution.skill.element not in effect.buff.elemental_resistance_shred:
        return
    if any(getattr(e, 'effect_id', None) == effect.effect_id for e in request.enemy_buffs):
        return
    # 同一次命中中多名同元素角色升变（如六命时尼可与班尼特）只计一次。
    if any(b.name == effect.buff.name and b.elemental_resistance_shred == effect.buff.elemental_resistance_shred
           for b in resolution.buffs):
        return
    resolution.buffs.append(effect.buff)


def commit_pending(request):
    state = request.character_states.get(ID)
    if state is None or not state.theosis_pending:
        return
    state.theosis.extend(i for i in state.theosis_pending if i not in state.theosis)
    state.theosis_pending = []


def remove_theosis(request, identity, reason):
    state = request.character_states.get(ID)
    if state is None or not state.holds_theosis(identity):
        return
    state.theosis = [i for i in state.theosis if i != identity]
    state.theosis_pending = [i for i in state.theosis_pending if i != identity]
    record_rule('theosis', True, f'{THEOSIS_NAME}还原为{KENOSIS_NAME}：{reason}', target=identity)


def on_switch(request, previous, current):
    """突破一：尼可以外的角色退场时，圣祝之引还原为虚己之赐（六命不还原）。"""
    _, member = owner(request)
    if member is None or previous == ID or member.character.ascension < 1 or cons_of(member) >= 6:
        return
    remove_theosis(request, previous, '退场')


def observe(request, identity):
    """突破一：受观测的角色持续在场（魔导角色立即），升变为圣祝之引。"""
    effects = ActionEffects()
    if not upgrade(request, effects, identity):
        record_rule('a1', False, '虚己之赐已结束，不升变', target=identity)
    else:
        record_rule('a1', True, '受观测的角色升变为圣祝之引', target=identity)
    return effects


# ---- 命中前：奥迹造影、突破四、一命、四命、六命、魔导·秘仪 -----------------------------------

def trigger_projection(request, effects, state):
    if not state.burst_active or not state.projection_ready:
        return
    if state.projections >= int(DEFINITION.named_parameter('projection_count', state.burst_level)):
        return
    state.projection_ready = False
    state.projections += 1
    state_event(effects, 'projection_icd', 'refresh', PROJECTION_INTERVAL)
    active = request.party[request.active_index].character
    skill = DEFINITION.damage('projection', state.burst_level, 'final').model_copy(update={'element': active.element})
    record_rule('projection', True, f'召唤{PROJECTION_NAME}', target=active.id, count=state.projections)
    effects.followups.append(FollowupAction(source_id=active.id, reason=PROJECTION_NAME, phase='after_hit',
                                            skill=skill))


def trigger_c1(request, effects, state):
    if not state.c1_ready:
        return
    state.c1_ready = False
    state_event(effects, 'c1_icd', 'refresh', C1_INTERVAL)
    active = request.party[request.active_index].character
    skill = DEFINITION.damage('c1_projection', 10, 'final').model_copy(update={'element': active.element})
    record_rule('c1', True, f'召唤{C1_PROJECTION_NAME}', target=active.id)
    effects.followups.append(FollowupAction(source_id=active.id, reason=C1_PROJECTION_NAME, phase='after_hit',
                                            skill=skill))


def apply_rite(request, resolution):
    """魔导·秘仪：魔女会角色的奥迹造影额外造成尼可攻击力百分之三百的伤害（gcsim）。"""
    if own_key(resolution.skill) not in PROJECTION_KEYS:
        return
    caster = request.party[request.caster_index].character
    if not secret_rite(request.party) or not is_hexerei(caster):
        record_rule('rite', False, '未满足魔导·秘仪或造成伤害的角色不是魔女会角色', target=caster.id)
        return
    addition = RITE_PROJECTION_RATIO / 100 * nicole_attack(request)
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=f'{PROJECTION_NAME}·魔导·秘仪', origin=origin('rite'),
                                                recipient_id=caster.id, values={'additive_base_damage': addition},
                                                category='modifier'))
    record_rule('rite', True, '魔导·秘仪提高奥迹造影伤害', target=caster.id, addition=addition)


def apply_c4(request, resolution, effects, state):
    """四命：先导之佑使普攻、重击、下落攻击、战技与爆发伤害提升尼可攻击力的百分之七十，共八次。"""
    caster = request.party[request.caster_index].character.id
    stacks = state.c4_stacks.get(caster, 0)
    skill = resolution.skill
    if not stacks or skill.damage_type not in C4_DAMAGE_TYPES or skill.reaction_damage is not None:
        return
    addition = C4_ATTACK_RATIO / 100 * nicole_attack(request)
    state.c4_stacks[caster] = stacks - 1
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(name=C4_BLESSING_NAME, origin=origin('c4'), recipient_id=caster,
                                                values={'additive_base_damage': addition}, category='modifier'))
    record_rule('c4', True, f'{C4_BLESSING_NAME}提高本次伤害', target=caster, addition=addition,
                remaining=state.c4_stacks[caster])
    if not state.c4_stacks[caster]:
        state_event(effects, 'c4', 'clear', target=caster)


def apply_c6(request, resolution, state, member):
    caster = request.party[request.caster_index].character.id
    if cons_of(member) < 6 or not state.holds_theosis(caster):
        return
    resolution.buffs.append(_buff('c6', name=f'{THEOSIS_NAME}·六命', defense_ignore=C6_DEFENSE_IGNORE))
    record_rule('c6', True, '拥有圣祝之引的角色无视敌人部分防御力', target=caster)


def before_hit(request, resolution, context, effects):
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None:
        return
    apply_rite(request, resolution)
    if request.caster_index == request.active_index:
        trigger_projection(request, effects, state)
        if member.character.ascension >= 4 and state.kenosis_active and resolution.skill.element != Element.NONE:
            if upgrade(request, effects, ID, resolution):
                record_rule('a4', True, '当前场上角色的元素伤害命中，尼可的虚己之赐升变')
        if cons_of(member) >= 1:
            trigger_c1(request, effects, state)
    apply_c4(request, resolution, effects, state)
    apply_c6(request, resolution, state, member)


def on_reaction_damage(request, event, effects):
    """场上角色触发的剧变反应伤害命中：召唤奥迹造影、突破四（反应伤害带元素时）与一命（gcsim OnEnemyHit）。

    技能本身即反应伤害的直接反应（``origin='direct'``）已经过 ``before_hit``，这里跳过；
    四命只作用于普攻、重击、下落攻击、战技与爆发，六命的无视防御对剧变反应无意义，均不处理。
    """
    breakdown = event.result.breakdown
    state = request.character_states.get(ID)
    _, member = owner(request)
    if state is None or member is None or breakdown.origin == 'direct':
        return
    if event.source_id != request.party[request.active_index].character.id:
        return
    trigger_projection(request, effects, state)
    if member.character.ascension >= 4 and state.kenosis_active and breakdown.element != Element.NONE:
        if upgrade(request, effects, ID):
            record_rule('a4', True, '当前场上角色的剧变反应伤害命中，尼可的虚己之赐升变',
                        reaction=breakdown.reaction.value)
    if cons_of(member) >= 1:
        trigger_c1(request, effects, state)


# ---- 命中后与动作结束 ---------------------------------------------------------------------

def after_hit(request, resolution, context, effects, health_events):
    commit_pending(request)


def after_damage_phase(request, effects):
    """本次动作的命中结束：提交升变；尼可的元素爆发命中后进入默观颂祷模式。"""
    commit_pending(request)
    action = request.action
    if (getattr(action, 'key', None) != 'burst' or getattr(action, 'character_id', None) != ID
            or request.party[request.caster_index].character.id != ID):
        return
    state = request.character_states[ID]
    state.burst_active, state.projections = True, 0
    duration = DEFINITION.named_parameter('contemplation_duration', state.burst_level)
    record_rule('burst', True, '进入默观颂祷模式', duration=duration)
    state_event(effects, 'contemplation', 'refresh', duration)


def cast_burst(request, effects, level):
    state = request.character_states[ID]
    state.burst_active, state.projections, state.burst_level = False, 0, level
    state_event(effects, 'contemplation', 'clear')
    effects.damages.append(DEFINITION.damage('burst', level, 'final'))


# ---- 到期 ---------------------------------------------------------------------------------

def expire_nicole(request, key, target=None):
    """结束指定状态并返回新请求：kenosis、self_theosis、contemplation、projection_icd、c1_icd、c4、c4_icd。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key, target)
    return request


def expire_in_place(request, key, target=None):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Nicole effect: {key}')
    if key in ('c4', 'c4_icd') and target is None:
        raise ValueError(f'Nicole {key} expiry needs the holder')
    if key == 'kenosis':
        state.kenosis_active, state.kenosis_attack = False, 0
        state.theosis, state.theosis_pending = [], []
        record_rule('skill', True, f'{KENOSIS_NAME}结束，圣祝之引随之结束')
    elif key == 'self_theosis':
        remove_theosis(request, ID, '持续时间结束')
    elif key == 'contemplation':
        state.burst_active = False
        record_rule('burst', True, '默观颂祷模式结束')
    elif key == 'projection_icd':
        state.projection_ready = True
    elif key == 'c1_icd':
        state.c1_ready = True
    elif key == 'c4':
        state.c4_stacks.pop(target, None)
        record_rule('c4', True, f'{C4_BLESSING_NAME}结束', target=target)
    else:
        state.c4_cooldown = [i for i in state.c4_cooldown if i != target]


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(DEFINITION.damage(key, level, 'final'))
    elif key == 'skill':
        cast_skill(request, effects, request.caster_index, DEFINITION.action_level(request, 'combat2'))
    elif key == 'burst':
        cast_burst(request, effects, DEFINITION.action_level(request, 'combat3'))
    else:
        raise ValueError(f'Unsupported Nicole action: {key}')
    return effects
