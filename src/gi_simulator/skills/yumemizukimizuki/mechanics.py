"""梦见月瑞希：秋沙歌枕巡礼（梦浮、持续攻击、扩散增伤）、安乐秘汤疗法（小貘与梦见风名物点心）、
突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yumemizukimizuki.json、constellations/yumemizukimizuki.json；
时序、产球、附着冷却与突破四间隔按 gcsim。浮行方向、拾取距离与突破三的料理加成不模拟；
未实现 gcsim 的「启示」变体（gcsim 默认 revelation=1，对照时写 +params=[revelation=0]）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from .definition import (
    A1_EXTENSION,
    A1_ICD,
    A1_MAX_EXTENSIONS,
    A1_NAME,
    A4_DURATION,
    A4_ELEMENTS,
    A4_ICD,
    A4_MASTERY,
    A4_NAME,
    BURST_NAME,
    C1_DURATION,
    C1_NAME,
    C1_STELLAR_RATIO,
    C1_SWIRL_RATIO,
    C1_TERM,
    C2_BONUS_PER_MASTERY,
    C2_ELEMENTS,
    C2_NAME,
    C4_ENERGY,
    C4_NAME,
    C4_TIMES,
    C6_CRIT_DAMAGE,
    C6_CRIT_RATE,
    C6_NAME,
    C6_STELLAR_CRIT_DAMAGE,
    C6_STELLAR_CRIT_RATE,
    CHARACTER_ID,
    CLOUD_PERIOD_SECONDS,
    DEFINITION,
    DREAMDRIFTER_TERM,
    SKILL_NAME,
    SNACK_HP_THRESHOLD,
    SNACK_SELF_HEAL_BONUS,
    SNACK_TERM,
)
from .models import YumemizukimizukiState

ID = CHARACTER_ID
SOURCE = 'character:yumemizukimizuki'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')
SWIRL_REACTIONS = (Reaction.SWIRL, Reaction.STELLAR_SWIRL)
EXPIRY_KEYS = ('dreamdrifter', 'a1_icd', 'a4_icd', 'c1_mark')
SNACK_HEAL_NAME = f'{SNACK_TERM}·治疗'


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request) -> YumemizukimizukiState | None:
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def state_event(effects, key, operation, duration=None):
    effects.state_events.append(StateEvent(source_id=ID, key=f'yumemizukimizuki.{key}', operation=operation,
                                           duration=duration))


def own_mastery(request) -> float:
    index, _ = owner(request)
    return resolve_member_stats(request, index)['elemental_mastery']


def health_ratio(request, identity) -> float:
    health = request.health_states.get(identity)
    return 1.0 if health is None else health.current / health.maximum


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, YumemizukimizukiState())
    if state.a1_extensions and member.character.ascension < 1:
        raise ValueError('Yumemizuki Mizuki A1 extensions require ascension 1')
    if state.c1_mark and cons_of(member) < 1:
        raise ValueError('Twenty-Three Nights\' Awaiting requires constellation 1')
    if state.c4_energy_left and cons_of(member) < 4:
        raise ValueError('Yumemizuki Mizuki C4 energy requires constellation 4')


def parse_flag(params, name: str, default: int = 1) -> bool:
    value = params.get(name, default)
    if value not in (0, 1):
        raise ValueError(f'yumemizukimizuki {name} param must be 0 or 1, got {value!r}')
    return bool(value)


def parse_frames(params, name: str, default: int, maximum: int | None = None) -> int:
    """解析非负整数帧参数；``maximum`` 给出时夹到上限（gcsim 持续攻击飞行时间夹于 0～120 帧）。"""
    value = params.get(name, default)
    if type(value) is not int or value < 0:
        raise ValueError(f'yumemizukimizuki {name} must be a non-negative integer, got {value!r}')
    return min(value, maximum) if maximum is not None else value


# ---- 梦浮 -------------------------------------------------------------------------------------

def enter_dreamdrifter(request, effects, state, member) -> None:
    """进入梦浮：持续时间、突破一次数、二命取进入时的元素精通，并登记持续攻击周期。"""
    level = DEFINITION.action_level(request, 'combat2')
    duration = DEFINITION.named_parameter('dreamdrifter_duration', level)
    state.dreamdrifter_active, state.skill_level = True, level
    state.a1_extensions, state.a1_ready = 0, True
    state_event(effects, 'dreamdrifter', 'refresh', duration)
    if cons_of(member) >= 2:
        state.c2_bonus = C2_BONUS_PER_MASTERY * own_mastery(request)
        record_rule('c2', True, f'{C2_NAME}：进入{DREAMDRIFTER_TERM}，其他队员元素伤害加成提升', bonus=state.c2_bonus)
    effects.periodic_effects.append(PeriodicEffect(
        effect_id='yumemizukimizuki.cloud', source_id=ID, name=f'{DREAMDRIFTER_TERM}·持续攻击', target='enemy',
        duration=CLOUD_PERIOD_SECONDS, action=DEFINITION.action('cloud', level, 'final'),
        # 首次发射与间隔见 timings.json periods；持续攻击使用施放时锁定的面板（gcsim cloudSnap）。
        interval=None, snapshot=True))
    record_rule('skill', True, f'施放{SKILL_NAME}，进入{DREAMDRIFTER_TERM}状态', duration=duration, level=level)


def end_dreamdrifter(state: YumemizukimizukiState, reason: str) -> None:
    if not state.dreamdrifter_active:
        return
    state.dreamdrifter_active = False
    state.a1_extensions, state.a1_ready = 0, True
    record_rule('skill', True, f'{DREAMDRIFTER_TERM}结束：{reason}')


# ---- 元素爆发与点心 -----------------------------------------------------------------------------

def snack_effects(request: ActionRequest, effects: ActionEffects, state: YumemizukimizukiState) -> None:
    """一枚点心：被拾取时按拾取者生命值爆炸或治疗（四命两者皆有并回能），未拾取则自行爆炸。"""
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    level = state.burst_level
    shockwave = DEFINITION.damage('snack', level, 'final')
    if not state.snack_pickup:
        effects.damages.append(shockwave)
        record_rule('burst', True, f'{SNACK_TERM}未被拾取，自行爆炸')
        return
    active = request.party[request.active_index].character.id
    explode = health_ratio(request, active) > SNACK_HP_THRESHOLD / 100
    heal = not explode
    if cons >= 4:
        explode = heal = True
    if explode:
        effects.damages.append(shockwave)
    if heal:
        effects.healings.append(HealingEffect(target='active', healing=Healing(
            name=SNACK_HEAL_NAME, scaling_stat=ScalingStat.ELEMENTAL_MASTERY,
            multiplier=DEFINITION.named_parameter('snack_heal_mastery', level) * 100,
            flat=DEFINITION.named_parameter('snack_heal_flat', level))))
    record_rule('burst', True, f'当前场上角色拾取{SNACK_TERM}', explode=explode, heal=heal, picker=active)
    if cons >= 4 and state.c4_energy_left > 0:
        state.c4_energy_left -= 1
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C4_ENERGY,
                                                 reason=C4_NAME))
        record_rule('c4', True, f'{C4_NAME}：拾取点心恢复元素能量', remaining=state.c4_energy_left)


def boost_self_snack_heal(request, phase, healing, target_index, effects) -> None:
    """梦见月瑞希自己拾取点心并触发治疗时，治疗量提升 100%（与治疗加成相加，gcsim 同）。"""
    if healing.name != SNACK_HEAL_NAME or request.party[target_index].character.id != ID:
        return
    if request.party[request.caster_index].character.id != ID:
        return
    base = healing.scaling_stat_value * healing.multiplier + healing.flat
    healing.amount += base * SNACK_SELF_HEAL_BONUS / 100
    record_rule('burst', True, f'梦见月瑞希拾取{SNACK_TERM}，治疗量提升', bonus=SNACK_SELF_HEAL_BONUS)


# ---- 动作入口 -------------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    key, params = request.action.key, request.action.params
    _, member = owner(request)
    state = state_of(request)
    if state is None:
        state = YumemizukimizukiState()
        request.character_states[ID] = state
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        if state.dreamdrifter_active:
            raise ValueError(f'Cannot use {key} during {DREAMDRIFTER_TERM}')
        if key.startswith('normal_attack'):
            parse_frames(params, 'travel', 0)
        effects.damages = [DEFINITION.damage(key, DEFINITION.action_level(request, 'combat1'), 'final')]
    elif key == 'skill':
        if state.dreamdrifter_active:
            raise ValueError(f'{SKILL_NAME} during {DREAMDRIFTER_TERM} ends the state: use skill_cancel')
        parse_frames(params, 'travel', 0)
        parse_frames(params, 'skip_ticks', 0)
        effects.damages = [DEFINITION.damage('skill', DEFINITION.action_level(request, 'combat2'), 'final')]
        enter_dreamdrifter(request, effects, state, member)
    elif key == 'skill_cancel':
        if not state.dreamdrifter_active:
            raise ValueError(f'skill_cancel requires {DREAMDRIFTER_TERM}')
        end_dreamdrifter(state, '再次施放元素战技')
    elif key == 'cloud':
        if not state.dreamdrifter_active:
            raise ValueError(f'Dreamdrifter attacks require {DREAMDRIFTER_TERM}')
        effects.damages = [DEFINITION.damage('cloud', state.skill_level, 'final')]
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_level, state.snack_pickup = level, parse_flag(params, 'pickup')
        state.c4_energy_left = C4_TIMES if member is not None and cons_of(member) >= 4 else 0
        effects.damages = [DEFINITION.damage('burst', level, 'final')]
        effects.periodic_effects.append(PeriodicEffect(
            effect_id='yumemizukimizuki.snack', source_id=ID, name=SNACK_TERM, target='enemy',
            duration=DEFINITION.named_parameter('burst_duration', level) + 2,
            action=DEFINITION.action('snack', level, 'final'),
            # 生成时刻、间隔与次数见 timings.json；每枚点心在生成时锁定面板（battle.prepare_inputs）。
            interval=None))
        record_rule('burst', True, f'施放{BURST_NAME}，召唤小貘', level=level, pickup=state.snack_pickup)
    elif key == 'snack':
        snack_effects(request, effects, state)
    else:
        raise ValueError(f'Unsupported Yumemizuki Mizuki action: {key}')
    return effects


# ---- 反应与 Buff -----------------------------------------------------------------------------------

def prepare_reaction_damage(request, damage, effects) -> None:
    """梦浮扩散增伤、一命二十三夜待（移除并附加伤害）与六命暴击；成功结算时才提交二十三夜待的移除。"""
    if damage.reaction not in SWIRL_REACTIONS:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    swirl = damage.reaction == Reaction.SWIRL
    cons = cons_of(member)
    modifiers = []
    if state.dreamdrifter_active:
        ratio = DEFINITION.named_parameter('swirl_bonus_per_mastery' if swirl else 'stellar_swirl_bonus_per_mastery',
                                           state.skill_level)
        bonus = ratio * own_mastery(request)
        modifiers.append(ReactionModifier(name=f'{DREAMDRIFTER_TERM}·扩散增伤', origin=origin('swirl_bonus'),
                                          reactions={damage.reaction}, damage_bonus=bonus))
        record_rule('swirl_bonus', True, f'{DREAMDRIFTER_TERM}：提升扩散伤害', reaction=damage.reaction.value,
                    bonus=bonus)
        if cons >= 6:
            fields = (dict(fixed_crit_rate=C6_CRIT_RATE, fixed_crit_damage=C6_CRIT_DAMAGE) if swirl
                      else dict(crit_rate=C6_STELLAR_CRIT_RATE, crit_damage=C6_STELLAR_CRIT_DAMAGE))
            modifiers.append(ReactionModifier(name=C6_NAME, origin=origin('c6'), reactions={damage.reaction}, **fields))
            record_rule('c6', True, f'{C6_NAME}：扩散反应伤害可以暴击', reaction=damage.reaction.value)
    if cons >= 1 and state.c1_mark and (swirl or damage.element == Element.ANEMO):
        addition = (C1_SWIRL_RATIO if swirl else C1_STELLAR_RATIO) / 100 * state.c1_mastery
        state.c1_mark = False
        modifiers.append(ReactionModifier(name=C1_NAME, origin=origin('c1'), reactions={damage.reaction},
                                          additive_base_damage=addition))
        record_rule('c1', True, f'{C1_NAME}：移除{C1_TERM}，提升此次扩散伤害', addition=addition)
    for contribution in damage.contributors:
        contribution.modifiers.extend(m.model_copy(deep=True) for m in modifiers)


def on_event(request, event, effects) -> None:
    """突破一：梦浮状态下梦见月瑞希触发扩散或星扩散，梦浮延长 2.5 秒（每 0.3 秒一次，每次梦浮至多两次）。"""
    if not isinstance(event, ReactionEvent) or event.source_id != ID or event.reaction not in SWIRL_REACTIONS:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1 or not state.dreamdrifter_active:
        return
    if state.a1_extensions >= A1_MAX_EXTENSIONS:
        record_rule('a1', False, f'{A1_NAME}：本次{DREAMDRIFTER_TERM}已延长两次')
        return
    if not state.a1_ready:
        record_rule('a1', False, f'{A1_NAME}：间隔中')
        return
    state.a1_ready = False
    state.a1_extensions += 1
    state_event(effects, 'a1_icd', 'refresh', A1_ICD)
    state_event(effects, 'dreamdrifter', 'extend', A1_EXTENSION)
    record_rule('a1', True, f'{A1_NAME}：触发扩散，{DREAMDRIFTER_TERM}延长', seconds=A1_EXTENSION,
                extensions=state.a1_extensions)


def trigger_a4(request, element, effects) -> None:
    """突破四：梦浮状态下其他队员的攻击命中（gcsim 先进入 0.3 秒间隔再判断元素），火/水/冰/雷时元素精通 +100。"""
    index, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 4 or not state.dreamdrifter_active:
        return
    if not state.a4_ready:
        return
    state.a4_ready = False
    state_event(effects, 'a4_icd', 'refresh', A4_ICD)
    name = getattr(element, 'name', str(element)).lower()
    if name not in A4_ELEMENTS:
        record_rule('a4', False, f'{A4_NAME}：其他队员的{name}攻击不触发', element=name)
        return
    effects.applied_effects.append(AppliedEffect(
        effect_id='yumemizukimizuki.a4', source_id=ID, target='member', target_index=index, duration=A4_DURATION,
        buff=_buff('a4', name=A4_NAME, elemental_mastery=A4_MASTERY), origin=origin('a4')))
    record_rule('a4', True, f'{A4_NAME}：其他队员的{name}攻击命中，元素精通提升', mastery=A4_MASTERY)


def on_party_damage(request, event, effects) -> None:
    if event.source_id == ID:
        return
    trigger_a4(request, event.skill.element, effects)


def on_reaction_damage(request, event, effects) -> None:
    """其他队员触发的剧变反应伤害也是该元素的攻击（gcsim OnEnemyHit 的反应攻击）。"""
    if event.source_id == ID:
        return
    trigger_a4(request, event.result.breakdown.element, effects)


def collect_buffs(request, index) -> list[Buff]:
    """二命：梦浮期间其他队员火/水/冰/雷元素伤害加成。只读。"""
    own_index, member = owner(request)
    state = state_of(request)
    if (member is None or state is None or index == own_index or cons_of(member) < 2
            or not state.dreamdrifter_active or state.c2_bonus <= 0):
        return []
    return [_buff('c2', name=C2_NAME,
                  elemental_damage_bonus={Element[e.upper()]: state.c2_bonus for e in C2_ELEMENTS})]


# ---- 到期 ---------------------------------------------------------------------------------------

def expire_in_place(request, key: str) -> None:
    if key not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Yumemizuki Mizuki expiry window {key!r}')
    state = state_of(request)
    if state is None:
        return
    if key == 'dreamdrifter':
        end_dreamdrifter(state, '持续时间结束')
    elif key == 'a1_icd':
        state.a1_ready = True
    elif key == 'a4_icd':
        state.a4_ready = True
    elif key == 'c1_mark':
        state.c1_mark = False


def expire(request: ActionRequest, key: str) -> ActionRequest:
    """结束指定状态并返回新请求：dreamdrifter、a1_icd、a4_icd、c1_mark。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def apply_c1_mark(request) -> float:
    """一命：对敌人施加二十三夜待并记录当前元素精通；返回记录值（按帧适配器调用）。"""
    state = state_of(request)
    state.c1_mark = True
    state.c1_mastery = own_mastery(request)
    record_rule('c1', True, f'{C1_NAME}：施加{C1_TERM}', mastery=state.c1_mastery, duration=C1_DURATION)
    return state.c1_mastery
