"""Furina action ordering and dynamic team modifiers."""
import math

from gi_simulator.engine.action_log import explained
from .definition import parameter as semantic_parameter
from .buffs import fanfare_bonus, overflow_hp_bonus, salon_hp_bonus
from gi_simulator.extensions.registry import character_input
from gi_simulator.skills.furina.models import FurinaState
from gi_simulator.models.health import HealthChange
from gi_simulator.models.actions import ActionEffects, HealingEffect, PeriodicEffect
from gi_simulator.models.healing import Healing
from gi_simulator.models.events import StateEvent
from gi_simulator.models.constellations import constellation_level
from enka.enums.gi import Element
from . import actions as furina
from .definition import (CHARACTER_ID, DEFINITION, PASSIVE_HEAL_PERCENT, C6_HEAL_PERCENT,
                         SINGER_NAME, OVERFLOW_HEAL_NAME, SALON_MEMBER_NAME, C6_STATE_NAME)
from .definition import (
    SALON_HEALTH_THRESHOLD, SALON_BONUS_PER_MEMBER, SINGER_INTERVAL_REDUCTION_PER_1000,
    SINGER_INTERVAL_REDUCTION_CAP, PASSIVE_HEAL_DURATION, PASSIVE_HEAL_INTERVAL,
    C1_INITIAL_FANFARE, C1_FANFARE_CAP_BONUS, C2_FANFARE_GAIN, C2_OVERFLOW_CAP, C4_ENERGY,
    C6_CHARGES, C6_DURATION, C6_HP_DAMAGE, C6_PNEUMA_HP_DAMAGE, C6_PNEUMA_HP_COST,
    C6_HEAL_DURATION, C6_HEAL_INTERVAL,
)
from gi_simulator.catalog.characters import FURINA
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import EnergyEvent

ID = CHARACTER_ID
SALON = {
    "usher": "usher_hp_cost",
    "chevalmarin": "chevalmarin_hp_cost",
    "crabaletta": "crabaletta_hp_cost"
}


def member(request):
    return next((m for m in request.party if m.character.id == ID), None)


def initialize_state(request):
    m = member(request)
    if m is None:
        return
    state = request.character_states.setdefault(ID, FurinaState())
    cons = constellation_level(m.character, m.constellation)
    if (
        (state.overflow and cons < 2)
        or (state.c6_remaining and cons < 6)
        or (state.c6_healing_duration and cons < 6)
    ):
        raise ValueError("Furina state requires corresponding constellation")
    if not state.burst_active and (state.fanfare or state.overflow):
        raise ValueError("Fanfare requires active burst")
    if state.fanfare > semantic_parameter('fanfare_cap', state.burst_level) + (C1_FANFARE_CAP_BONUS if cons >= 1 else 0):
        raise ValueError("Fanfare exceeds constellation cap")


def collect_buffs(request, index):
    state = request.character_states.get(ID)
    if state is None:
        return []
    result = []
    if state.burst_active:
        result.append(
            fanfare_bonus(
                state.fanfare,
                semantic_parameter('fanfare_damage_per_point', state.burst_level),
                semantic_parameter('fanfare_healing_per_point', state.burst_level)
            )
        )
        if request.party[index].character.id == ID and state.overflow:
            result.append(overflow_hp_bonus(state.overflow))
    return result


def singer_interval_multiplier(hp):
    """无人听的自白：按生命上限缩短众水的歌者治疗间隔。"""
    return 1 - min(SINGER_INTERVAL_REDUCTION_CAP, hp / 1000 * SINGER_INTERVAL_REDUCTION_PER_1000)


def periodic(effects, key, duration, target="party", interval=None):
    effects.periodic_effects.append(
        PeriodicEffect(
            effect_id="furina." + key,
            source_id=ID,
            name=key,
            target=target,
            duration=duration,
            interval=interval,
            action=furina.action(key),
        )
    )


def build_effects(request):
    from gi_simulator.engine.health import require_health

    require_health(request)
    m = member(request)
    state = request.character_states[ID]
    a = request.action
    key = a.key
    cons = constellation_level(m.character, m.constellation)
    combat = (
        "combat2" if key in (*SALON, "skill", "singer_tick") else "combat3" if key == "burst" else "combat1"
    )
    level = DEFINITION.action_level(request, combat)
    effects = ActionEffects()
    if key == "skill":
        summon_salon(request, effects, state, m, cons, level)
    elif key == "burst":
        # Initial hit uses the previous window; the new window starts after it.
        effects.damages = [furina.damage(key, level, "final")]
    elif key in SALON:
        if not state.salon_active or state.alignment != "ousia":
            raise ValueError("Salon attack requires active Ousia salon")
        effects.damages = [furina.damage(key, state.skill_level, "final")]
    elif key in ("singer_tick", "passive_tick", "c6_healing_tick"):
        if key == "singer_tick":
            if not state.salon_active or state.alignment != "pneuma":
                raise ValueError("Singer requires active Pneuma salon")
            healing = Healing(
                name=SINGER_NAME,
                scaling_stat="hp",
                multiplier=DEFINITION.named_parameter("singer_heal_percent", state.skill_level) * 100,
                flat=DEFINITION.named_parameter("singer_heal_flat", state.skill_level),
            )
            effects.healings = [HealingEffect(healing=healing, target="active")]
        elif key == "c6_healing_tick":
            if state.c6_healing_duration <= 0:
                raise ValueError("No C6 healing window")
            effects.healings = [
                HealingEffect(
                    healing=Healing(name=C6_STATE_NAME + "治疗", scaling_stat="hp",
                                    multiplier=C6_HEAL_PERCENT), target="party"
                )
            ]
        else:
            if not state.passive_healing_active:
                raise ValueError("No passive healing window")
            effects.healings = [
                HealingEffect(
                    healing=Healing(name=OVERFLOW_HEAL_NAME, scaling_stat="hp",
                                    multiplier=PASSIVE_HEAL_PERCENT),
                    target="party",
                    scaling_owner="target",
                )
            ]
    elif key in DEFINITION.components and key != "skill_initial":
        if key == "arkhe" and not gate(character_input(request, ID).arkhe_ready, "Arkhe"):
            return effects
        effects.damages = [furina.damage(key, level, "final")]
    else:
        raise ValueError(f"Unsupported Furina action: {key}")
    return effects


def apply_cast_hp(request, resolution, context, effects):
    """沙龙成员、荒性泡沫与万众狂欢的基础伤害按出手时的生命值上限计算；增伤、暴击等仍在命中时读取（gcsim）。"""
    if request.party[request.caster_index].character.id != ID:
        return
    from gi_simulator.engine.member_stats import resolve_member_stats
    skill = resolution.skill
    key = skill.source.key if skill.source else ''
    cast_hp = getattr(character_input(request, ID), 'cast_hp', None)
    if cast_hp is None or key not in (*SALON, 'skill_initial', 'burst'):
        record_rule('cast_hp', False, '没有出手时的生命值上限记录或本段不按生命值上限计算')
        return
    ratio = cast_hp / resolve_member_stats(request, request.caster_index)['hp']
    if not math.isclose(ratio, 1):
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        resolution.talent_multiplier *= ratio
        resolution.modifier_usages.append(BuffUsage(name='出手时的生命值上限', recipient_id=ID,
            origin=BuffOrigin(source='character:furina', mechanism_id='character:furina.cast_hp', owner_id=ID),
            values={'talent_multiplier': ratio}, category='modifier'))
    record_rule('cast_hp', True, '基础伤害按出手时的生命值上限计算', cast_hp=cast_hp)


def apply_salon_damage_bonus(request, resolution, context, effects):
    """沙龙成员按半血以上队友人数增伤，突破四追加生命值增伤。"""
    if request.party[request.caster_index].character.id != ID:
        return
    skill = resolution.skill
    key = skill.source.key if skill.source else ''
    if key not in SALON:
        record_rule('salon_damage', False, '本段不是沙龙成员攻击')
        return
    from gi_simulator.engine.health import require_health
    from gi_simulator.engine.member_stats import resolve_member_stats
    require_health(request)
    launched = getattr(character_input(request, ID), 'salon_count', None)
    count = launched if launched is not None else salon_member_count(request)
    resolution.talent_multiplier *= 1 + SALON_BONUS_PER_MEMBER * count
    if count:
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        resolution.modifier_usages.append(BuffUsage(name=SALON_MEMBER_NAME + '·生命消耗倍率', recipient_id=ID,
            origin=BuffOrigin(source='character:furina', mechanism_id='character:furina.salon_damage', owner_id=ID),
            values={'talent_multiplier': 1 + SALON_BONUS_PER_MEMBER * count}, category='modifier'))
    if member(request).character.ascension >= 4:
        hp = resolve_member_stats(request, request.caster_index)['hp']
        resolution.buffs.append(salon_hp_bonus(hp))
    record_rule('salon_damage', count > 0 or member(request).character.ascension >= 4,
                '沙龙攻击按队友生命值与施放者生命值获得增伤', healthy_members=count)


def apply_c6_infusion(request, resolution, context, effects):
    """万众瞩目：剩余次数内的普攻、重击、下落攻击水附魔与生命值附加伤害。"""
    if request.party[request.caster_index].character.id != ID:
        return
    from gi_simulator.engine.health import require_health
    from gi_simulator.engine.member_stats import resolve_member_stats
    require_health(request)
    state = request.character_states[ID]
    skill = resolution.skill
    key = skill.source.key if skill.source else ''
    if not state.c6_remaining or skill.damage_type not in ('normal', 'charged', 'plunge'):
        record_rule('c6_infusion', False, '没有万众瞩目次数或本段攻击类型不适用')
        return
    cast_hp = getattr(character_input(request, ID), 'cast_hp', None)  # 下落攻击按施放时的生命值上限
    hp = cast_hp if cast_hp is not None else resolve_member_stats(request, request.caster_index)['hp']
    # 始基力攻击同样获得 18% 生命值加伤，但不参与每 0.1 秒一次的触发效果。
    # 芒性的额外 25% 属于触发效果，与次数消耗共用同一间隔确认。
    triggered = (state.alignment == 'pneuma' and key not in ('plunge_collision', 'arkhe')
                 and character_input(request, ID).c6_ready is True)
    addition = hp * (C6_HP_DAMAGE + (C6_PNEUMA_HP_DAMAGE if triggered else 0))
    resolution.skill = skill.model_copy(deep=True, update={'element': Element.HYDRO})
    resolution.additive_base_damage += addition
    if addition:
        from gi_simulator.models.trace import BuffUsage, BuffOrigin
        resolution.modifier_usages.append(BuffUsage(name=C6_STATE_NAME + '·生命附加伤害', recipient_id=ID,
            origin=BuffOrigin(source='character:furina', mechanism_id='character:furina.c6_infusion', owner_id=ID),
            values={'additive_base_damage': addition}, category='modifier'))
    record_rule('c6_infusion', True, '水附魔并追加生命值倍率伤害', additive_base_damage=addition)


def salon_member_count(request):
    """生命值高于一半的队友人数（沙龙攻击的增伤人数）。"""
    return sum(h.current / h.maximum > SALON_HEALTH_THRESHOLD for h in request.health_states.values())


def salon_health_cost(request, state, key):
    """只构造本段扣血，待命中阶段统一结算，避免提前触发生命通知。"""
    changes = []
    trigger = character_input(request, ID)
    iframe = getattr(trigger, 'iframe_id', None)
    for identity, health in request.health_states.items():
        if identity == iframe:
            record_rule('salon_health', False, '当前场上角色处于元素爆发无敌帧，不扣血', target=identity)
            continue
        if health.current / health.maximum > SALON_HEALTH_THRESHOLD:
            changes.append(HealthChange(
                source_id=ID, target_id=identity,
                amount=-health.maximum * semantic_parameter(SALON[key], state.skill_level),
                reason='drain'))
    record_rule('salon_health', bool(changes),
                '沙龙成员攻击消耗半血以上队友生命值' if changes else '没有半血以上队友可扣血',
                targets=[change.target_id for change in changes])
    return changes


def c6_health_effects(request, state, effects):
    """芒性扣除全队当前生命，荒性安排治疗；仍不提前结算生命事件。"""
    if state.alignment == 'pneuma':
        changes = [HealthChange(source_id=ID, target_id=identity,
                                amount=-health.current * C6_PNEUMA_HP_COST, reason='drain')
                   for identity, health in request.health_states.items()]
        record_rule('c6_health', True, '万众瞩目芒性命中扣除全队当前生命的百分之一')
        return changes
    periodic(effects, 'c6_healing_tick', state.c6_healing_duration, interval=C6_HEAL_INTERVAL)
    record_rule('c6_health', True, '万众瞩目荒性命中安排全队持续治疗',
                duration=state.c6_healing_duration)
    return []


def resolve_hit_triggers(request, resolution, context, effects, health_events):
    from gi_simulator.engine.health import settle_health
    if request.party[request.caster_index].character.id != ID:
        return
    skill = resolution.skill
    state = request.character_states[ID]
    cons = constellation_level(member(request).character, member(request).constellation)
    key = skill.source.key if skill.source else ''
    changes = []
    if key in SALON:
        if not getattr(character_input(request, ID), 'salon_drained', False):
            changes = salon_health_cost(request, state, key)
        restore_c4_energy(request, effects, cons)
    if skill.damage_type in ('normal', 'charged', 'plunge') and c6_after_hit(request, state, key):
        changes = c6_health_effects(request, state, effects)
    if changes:
        health_events.extend(settle_health(request, changes, effects))


def toggle_arkhe_alignment(request, effects):
    """重击完成后切换芒荒始基力。"""
    if request.party[request.caster_index].character.id != ID or getattr(request.action, 'key', None) != 'charged_attack':
        return
    state = request.character_states[ID]
    state.alignment = 'pneuma' if state.alignment == 'ousia' else 'ousia'
    effects.state_events.append(StateEvent(source_id=ID, key='alignment', operation='refresh'))
    record_rule('arkhe_alignment', True, '重击完成后切换始基力', alignment=state.alignment)


def start_fanfare_window(request, effects):
    """施放爆发时（按帧战斗在第 95 帧，早于初始伤害）刷新气氛值窗口，一命改变初始气氛值。"""
    if request.party[request.caster_index].character.id != ID or getattr(request.action, 'key', None) != 'burst':
        return
    state = request.character_states[ID]
    cons = constellation_level(member(request).character, member(request).constellation)
    state.burst_active = True
    state.burst_level = DEFINITION.action_level(request, 'combat3')
    c1_on_burst(state, cons)
    effects.state_events.append(StateEvent(source_id=ID, key='burst_active', operation='refresh',
        duration=semantic_parameter('burst_duration', state.burst_level)))
    record_rule('fanfare_window', True, '重置气氛值，开启普世欢腾（初始伤害也享受）', initial_fanfare=state.fanfare)


def restore_energy_after_singer(request, effects):
    if request.party[request.caster_index].character.id == ID and getattr(request.action, 'key', None) == 'singer_tick':
        cons = constellation_level(member(request).character, member(request).constellation)
        restore_c4_energy(request, effects, cons)


def accumulate_fanfare_from_health(request, events, effects):
    state = request.character_states.get(ID)
    m = member(request)
    if state is None:
        return
    cons = constellation_level(m.character, m.constellation)
    if not state.burst_active:
        record_rule('fanfare_gain', False, '普世欢腾窗口未开启')
        return
    if state.burst_active:
        points = sum(abs(e.after - e.before) / e.maximum * 100 for e in events)
        if state.defer_fanfare:
            # 按帧战斗：交给适配器延迟结算（gcsim 的气氛值获取延迟与合并窗口）。
            if points > 0:
                state.fanfare_pending += points
                from gi_simulator.models.events import StateEvent
                effects.state_events.append(StateEvent(source_id=ID, key='fanfare_pending', operation='activate'))
            return
        grant_fanfare(state, cons, points, fanfare_cap(state, cons))


def fanfare_cap(state, cons):
    return semantic_parameter('fanfare_cap', state.burst_level) + (C1_FANFARE_CAP_BONUS if cons >= 1 else 0)


def start_overflow_healing(request, events, effects):
    """其他角色对前台溢出治疗时，开启停不了的圆舞全队治疗。"""
    state = request.character_states.get(ID)
    m = member(request)
    if state is None:
        return
    active = request.party[request.active_index].character.id
    if m.character.ascension < 1:
        record_rule('overflow_healing', False, '未解锁突破一天赋')
        return
    if any(
        e.reason == "healing" and e.source_id != ID and e.target_id == active and e.overflow > 0
        for e in events
    ):
        state.passive_healing_active = True
        record_rule('overflow_healing', True, '其他角色为前台溢出治疗，开启四秒全队持续治疗')
        periodic(effects, "passive_tick", PASSIVE_HEAL_DURATION, interval=PASSIVE_HEAL_INTERVAL)
    else:
        record_rule('overflow_healing', False, '本批事件没有其他角色对前台的溢出治疗')


def expire_window_in_place(request, window):
    """Clear an owned state without copying, scheduling or emitting events."""
    state = request.character_states[ID]
    if window == "burst":
        state.fanfare = 0
        state.overflow = 0
        state.burst_active = False
    elif window == "salon":
        state.salon_active = False
    elif window == "c6":
        state.c6_remaining = 0
    elif window == "c6_healing":
        state.c6_healing_duration = 0
    elif window == "passive_healing":
        state.passive_healing_active = False
    else:
        raise ValueError("Unknown Furina window")


@explained('expiry')
def expire_furina(request, window):
    updated = request.model_copy(deep=True)
    from gi_simulator.models.registered import normalize_extensions
    normalize_extensions(updated)
    expire_window_in_place(updated, window)
    from gi_simulator.engine.health import sync_health

    sync_health(updated)
    record_rule('window_expire', True, '按调用方确认结束指定角色效果窗口', window=window)
    return updated


def gate(value, name):
    if value is None:
        raise ValueError(f"Explicit {name} confirmation required")
    return value


def c1_on_burst(state, cons):
    state.fanfare = C1_INITIAL_FANFARE if cons >= 1 else 0
    state.overflow = 0


def grant_fanfare(state, cons, points, cap):
    previous = (state.fanfare, state.overflow)
    total = state.fanfare + points * (C2_FANFARE_GAIN if cons >= 2 else 1)
    if cons >= 2:
        state.overflow = min(C2_OVERFLOW_CAP, state.overflow + max(0, total - cap))
    state.fanfare = min(cap, total)
    record_rule(
        'fanfare_gain',
        previous != (state.fanfare, state.overflow),
        '生命值变化转为气氛值，二命提高获取并将溢出转为生命加成',
        fanfare=state.fanfare,
        overflow=state.overflow
    )


def restore_c4_energy(request, effects, cons):
    if cons < 4:
        record_rule('c4_energy', False, '未解锁四命')
        return
    if not gate(character_input(request, FURINA.character_id).c4_ready, 'Furina C4'):
        record_rule('c4_energy', False, '未通过五秒回能间隔确认')
        return
    state = request.equipment_states.setdefault(ID, EquipmentState())
    if state.energy is None:
        raise ValueError('C4 requires explicit current energy')
    from gi_simulator.extensions.registry import character_registration
    maximum = character_registration(ID).energy_max
    restored = min(C4_ENERGY, maximum - state.energy)
    state.energy = min(maximum, state.energy + C4_ENERGY)
    record_rule('c4_energy', restored > 0,
                '恢复元素能量' if restored else '当前元素能量已满', restored=restored)
    if restored > 0:
        effects.energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=ID, target_id=ID, amount=restored,
            reason='芙宁娜四命', applied=True))
    effects.state_events.append(StateEvent(
        source_id=ID, key='energy', operation='activate', amount=restored))


def c6_on_skill(state, cons):
    state.c6_remaining = C6_CHARGES if cons >= 6 else 0
    record_rule('c6_window', cons >= 6, '施放战技刷新万众瞩目的六次强化攻击', remaining=state.c6_remaining)


def c6_after_hit(request, state, key):
    if not state.c6_remaining or key == "arkhe" or key == "plunge_collision":
        record_rule('c6_consume', False, '没有次数或命中段不适用')
        return False
    if not gate(character_input(request, FURINA.character_id).c6_ready, "Furina C6"):
        record_rule('c6_consume', False, '未通过万众瞩目的触发间隔确认')
        return False
    state.c6_remaining -= 1
    record_rule('c6_consume', True, '万众瞩目命中消耗一次，根据始基力执行治疗或扣血', remaining=state.c6_remaining)
    if state.alignment == "ousia":
        state.c6_healing_duration += C6_HEAL_DURATION
    return True


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace('character_mechanism', 'character:furina', message,
               mechanism_id='character:furina.' + key,
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def summon_salon(request, effects, state, m, cons, level):
    """施放战技：召唤沙龙成员或歌者，六命刷新万众瞩目次数。"""
    state.salon_active = True
    record_rule('salon_summon', True, '开启沙龙，按始基力安排成员攻击或歌者治疗', alignment=state.alignment)
    state.skill_level = level
    c6_on_skill(state, cons)
    if cons >= 6:
        effects.state_events.append(
            StateEvent(source_id=ID, key="c6_remaining", operation="refresh", duration=C6_DURATION, amount=C6_CHARGES)
        )
    duration = semantic_parameter('salon_duration', level)
    for tick in (SALON if state.alignment == "ousia" else ["singer_tick"]):
        periodic(effects, tick, duration, "enemy" if tick in SALON else "active")
        if tick == "singer_tick" and m.character.ascension >= 4:
            from gi_simulator.engine.member_stats import resolve_member_stats

            record_rule('singer_interval', True, '无人听的自白按生命上限缩短歌者治疗间隔')
            effects.periodic_effects[-1].interval_multiplier = singer_interval_multiplier(
                resolve_member_stats(request, request.caster_index)["hp"])
    if state.alignment == "ousia":
        effects.damages = [furina.damage("skill_initial", level, "final")]
