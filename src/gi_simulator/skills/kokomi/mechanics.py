"""珊瑚宫心海：动作效果、化海月、仪来羽衣与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/sangonomiyakokomi.json、constellations/sangonomiyakokomi.json；
命中帧、化海月跳数和突破一的重置时机参考 gcsim。仪来羽衣的伤害提升按命中时的生命值上限读取。
不模拟施放战技时自身的潮湿状态、游泳体力与四命的攻击速度提升。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import cast_jellyfish_tick
from .definition import (CHARACTER_ID, DEFINITION, BURST_NAME, A4_NAME, PASSIVE_NAME, C1_NAME, C2_NAME, C6_NAME,
                         JELLYFISH_NAME, GARMENT_NAME, PASSIVE_HEALING_BONUS, PASSIVE_CRIT_RATE,
                         A4_HEALING_BONUS_RATIO, C2_THRESHOLD, C2_JELLYFISH_BONUS, C2_GARMENT_BONUS, C6_THRESHOLD,
                         C6_HYDRO_BONUS, C6_DURATION)
from .models import KokomiState

ID = CHARACTER_ID
SOURCE = 'character:sangonomiyakokomi'
GARMENT_HEAL_NAME = f'{GARMENT_NAME}·命中治疗'
BASIC_ATTACKS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack',
                 'plunge_collision', 'low_plunge', 'high_plunge')
GARMENT_BONUS = {'normal': 'burst_normal_bonus', 'charged': 'burst_charged_bonus'}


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
    effects.state_events.append(StateEvent(source_id=ID, key=f'kokomi.{key}', operation=operation,
                                           duration=duration))


def own_stats(request):
    index, _ = owner(request)
    return resolve_member_stats(request, index)


def is_caster(request):
    return request.party[request.caster_index].character.id == ID


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, KokomiState())
    if not isinstance(state, KokomiState):
        raise ValueError('Invalid Kokomi state')


def collect_buffs(request, index):
    """庙算无遗：常驻治疗加成与暴击率降低。只读查询。"""
    own, member = owner(request)
    if member is None or index != own:
        return []
    return [_buff('passive', name=PASSIVE_NAME, healing_bonus=PASSIVE_HEALING_BONUS, crit_rate=PASSIVE_CRIT_RATE)]


# ---- 元素战技：化海月 -------------------------------------------------------------------

def jellyfish_heal(level):
    return HealingEffect(target='active', healing=Healing(
        name=JELLYFISH_NAME, scaling_stat=ScalingStat.HP,
        multiplier=DEFINITION.named_parameter('jellyfish_heal_percent', level) * 100,
        flat=DEFINITION.named_parameter('jellyfish_heal_flat', level)))


def jellyfish_effect(request, level):
    return PeriodicEffect(
        effect_id='kokomi.jellyfish', source_id=ID, name=JELLYFISH_NAME, target='enemy',
        duration=DEFINITION.named_parameter('jellyfish_duration', level),
        action=cast_jellyfish_tick(level=request.action.level, level_mode=request.action.level_mode),
        # 首跳与间隔见 battle_timings.json periods；伤害与治疗锁定召唤时的面板（gcsim 同）。
        interval=None, snapshot=True)


def summon_jellyfish(request, effects, state, level):
    """召唤时立即造成一次伤害与治疗，之后作为持续效果；新的召唤替换旧的。"""
    state.jellyfish_active, state.jellyfish_level = True, level
    record_rule('jellyfish', True, '召唤化海月', level=level)
    effects.damages.append(DEFINITION.damage('jellyfish', level, 'final'))
    effects.healings.append(jellyfish_heal(level))
    effects.periodic_effects.append(jellyfish_effect(request, level))


def refresh_jellyfish(request, effects, state, member):
    """突破一：施放海人化羽时，在场的化海月重置存在时间。"""
    if member.character.ascension < 1 or not state.jellyfish_active:
        record_rule('a1', False, '未解锁突破一或化海月不在场')
        return
    record_rule('a1', True, '重置化海月的存在时间')
    effects.periodic_effects.append(jellyfish_effect(request, state.jellyfish_level))


# ---- 元素爆发：仪来羽衣 ------------------------------------------------------------------

def start_garment(request, effects, state, level):
    duration = DEFINITION.named_parameter('burst_duration', level)
    state.garment_active, state.garment_level = True, level
    record_rule('garment', True, '进入仪来羽衣', duration=duration, level=level)
    state_event(effects, 'garment', 'refresh', duration)


def leave_field(request):
    """退场：仪来羽衣解除。"""
    state = request.character_states.get(ID)
    if state is not None and state.garment_active:
        state.garment_active = False
        record_rule('garment', True, f'退场，{GARMENT_NAME}解除')


def apply_garment_damage(request, resolution, context, effects):
    """仪来羽衣：普攻、重击与化海月按生命值上限追加基础伤害；突破四再按治疗加成追加。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    source = skill.source
    if (state is None or not state.garment_active or not is_caster(request) or source is None
            or source.character_id != ID):
        return
    if source.key == 'jellyfish':
        parameter = 'burst_jellyfish_bonus'
    elif skill.damage_type in GARMENT_BONUS and source.key in BASIC_ATTACKS:
        parameter = GARMENT_BONUS[skill.damage_type]
    else:
        return
    stats = own_stats(request)
    addition = DEFINITION.named_parameter(parameter, state.garment_level) * stats['hp']
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=f'{GARMENT_NAME}·伤害提升', origin=origin('garment_damage'), recipient_id=ID,
        values={'additive_base_damage': addition}, category='modifier'))
    record_rule('garment_damage', True, '仪来羽衣按生命值上限提升伤害', addition=addition)
    _, member = owner(request)
    if parameter != 'burst_jellyfish_bonus' and member.character.ascension >= 4:
        a4 = stats['healing_bonus'] * A4_HEALING_BONUS_RATIO / 100 * stats['hp']
        resolution.additive_base_damage += a4
        resolution.modifier_usages.append(BuffUsage(
            name=A4_NAME, origin=origin('a4'), recipient_id=ID, values={'additive_base_damage': a4},
            category='modifier'))
        record_rule('a4', True, '真珠御呗按治疗加成追加伤害', addition=a4)


def garment_heal(request, resolution, context, effects):
    """仪来羽衣：普通攻击与重击命中敌人时治疗全队，每次动作一次。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (state is None or not state.garment_active or not is_caster(request) or not context.hit
            or skill.damage_type not in GARMENT_BONUS or skill.source is None or skill.source.key not in BASIC_ATTACKS):
        return
    if any(h.healing.name == GARMENT_HEAL_NAME for h in effects.healings):
        return
    level = state.garment_level
    effects.healings.append(HealingEffect(target='party', healing=Healing(
        name=GARMENT_HEAL_NAME, scaling_stat=ScalingStat.HP,
        multiplier=DEFINITION.named_parameter('burst_heal_percent', level) * 100,
        flat=DEFINITION.named_parameter('burst_heal_flat', level))))
    record_rule('garment_heal', True, '仪来羽衣命中治疗全队')


# ---- 二命、六命 ------------------------------------------------------------------------------

def _health_ratio(request, identity):
    health = request.health_states.get(identity)
    return 1.0 if health is None else health.current / health.maximum


def apply_c2(request, phase, healing, index, effects):
    """二命：对生命值不高于百分之五十的角色，化海月与仪来羽衣的回复量追加。"""
    _, member = owner(request)
    if member is None or not is_caster(request) or cons_of(member) < 2:
        return
    ratio = {JELLYFISH_NAME: C2_JELLYFISH_BONUS, GARMENT_HEAL_NAME: C2_GARMENT_BONUS}.get(healing.name)
    target = request.party[index].character.id
    if ratio is None or _health_ratio(request, target) > C2_THRESHOLD / 100:
        return
    extra = ratio / 100 * own_stats(request)['hp'] * (1 + healing.healing_bonus + healing.incoming_healing_bonus)
    healing.amount += extra
    record_rule('c2', True, '目标生命值不高于百分之五十，回复量提升', target=target, extra=extra)


def apply_c6(request, phase, effects):
    """六命：仪来羽衣的命中治疗之后，若有角色生命值不低于百分之八十，获得水元素伤害加成。"""
    index, member = owner(request)
    if (member is None or not is_caster(request) or cons_of(member) < 6
            or not any(h.healing.name == GARMENT_HEAL_NAME for h in effects.healings)):
        return
    if not any(_health_ratio(request, m.character.id) >= C6_THRESHOLD / 100 for m in request.party):
        record_rule('c6', False, '没有生命值不低于百分之八十的角色')
        return
    record_rule('c6', True, '治疗生命值较高的角色，获得水元素伤害加成', bonus=C6_HYDRO_BONUS)
    effects.applied_effects.append(AppliedEffect(
        effect_id='kokomi.c6', source_id=ID, target='member', target_index=index, duration=C6_DURATION,
        origin=origin('c6'), buff=_buff('c6', name=C6_NAME, elemental_damage_bonus={Element.HYDRO: C6_HYDRO_BONUS})))


# ---- 到期 ---------------------------------------------------------------------------------

EXPIRY_KEYS = ('jellyfish', 'garment')


def expire_kokomi(request, key):
    """结束指定状态并返回新请求：jellyfish（化海月消失）或 garment（仪来羽衣结束）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None:
        return
    if key == 'jellyfish':
        state.jellyfish_active = False
    elif key == 'garment':
        state.garment_active = False
    else:
        raise ValueError(f'Unknown Kokomi effect: {key}')
    record_rule('jellyfish' if key == 'jellyfish' else 'garment', True, f'珊瑚宫心海状态 {key} 结束')


# ---- 动作入口 -------------------------------------------------------------------------------

def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != ID or request.action.character_id != ID:
        raise ValueError('Kokomi actions require Kokomi as caster')
    key = request.action.key
    member = request.party[request.caster_index]
    cons = cons_of(member)
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        effects.damages.append(DEFINITION.damage(key, level, 'final'))
        if key == 'normal_attack_3' and cons >= 1 and state.garment_active:
            record_rule('c1', True, '普攻最后一击额外释放游鱼')
            effects.damages.append(DEFINITION.damage('c1_fish', level_mode='final').model_copy(
                update={'name': f'{BURST_NAME}·{C1_NAME}'}))
    elif key == 'skill':
        summon_jellyfish(request, effects, state, DEFINITION.action_level(request, 'combat2'))
    elif key == 'jellyfish_tick':
        if not state.jellyfish_active:
            raise ValueError('Jellyfish tick requires an active Bake-Kurage')
        effects.damages.append(DEFINITION.damage('jellyfish', state.jellyfish_level, 'final'))
        effects.healings.append(jellyfish_heal(state.jellyfish_level))
    elif key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects.damages.append(DEFINITION.damage('burst', level, 'final'))
        start_garment(request, effects, state, level)
        refresh_jellyfish(request, effects, state, member)
    else:
        raise ValueError(f'Unsupported Kokomi action: {key}')
    return effects
