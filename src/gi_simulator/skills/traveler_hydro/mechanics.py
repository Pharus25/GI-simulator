"""旅行者（水）：动作效果与机制规则。"""
from gi_simulator.engine.action_log import emit_trace
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.sourcewater import available_droplets, take_droplets
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import burst_tick, skill_dewdrop, skill_torrent, spiritbreath_thorn
from .definition import (
    A1_DROPLET_MAX_PER_SKILL,
    A1_HEAL_PERCENT,
    A1_NAME,
    A4_BONUS_CAP,
    A4_DRAIN_BONUS_RATIO,
    A4_NAME,
    BURST_BASE_TICKS,
    C1_ENERGY_RESTORE,
    C1_NAME,
    C2_BURST_TICKS,
    C2_NAME,
    C4_NAME,
    C4_SHIELD_HP_RATIO,
    C4_SHIELD_KEY,
    C4_SHIELD_NAME,
    C6_HEAL_PERCENT,
    C6_NAME,
    CHARACTER_ID as ID,
    DEFINITION,
    DROPLET_DURATION,
    DROPLET_MAX_COUNT,
    SKILL_DEFAULT_TRAVEL,
    SKILL_HOLD_DEFAULT_TICKS,
    SKILL_HOLD_TICKS_MAX,
    SKILL_HOLD_TICKS_MIN,
    SKILL_NAME,
    SOURCE,
)
from .models import TravelerHydroInputs, TravelerHydroState

EXPIRY_KEYS = ('droplets',)


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TravelerHydroState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> TravelerHydroInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerHydroInputs) else TravelerHydroInputs()


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        reason,
        status='triggered' if triggered else 'skipped',
        mechanism_id=f'{SOURCE}.{mechanism}',
        owner_id=ID,
        **details,
    )


def state_event(effects: ActionEffects, key: str, operation: str = 'refresh', duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'travelerhydro.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = TravelerHydroState()


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'droplets':
        state.droplets = 0
    else:
        raise ValueError(f'Unknown TravelerHydro effect: {key}')


def parse_skill_params(key: str, params: dict) -> tuple[bool, int, int]:
    """解析战技参数：(是否长按, hold_ticks 0..22, travel >= 0)。"""
    hold_ticks = params.get('hold_ticks')
    hold_flag = params.get('hold', 0) == 1
    if hold_ticks is not None:
        if not isinstance(hold_ticks, int) or isinstance(hold_ticks, bool) or hold_ticks < SKILL_HOLD_TICKS_MIN:
            raise ValueError(f'travelerhydro: hold_ticks must be an integer >= 0, got {hold_ticks!r}')
    if key == 'skill_hold':
        is_hold = True
        ticks = SKILL_HOLD_DEFAULT_TICKS if hold_ticks is None else min(SKILL_HOLD_TICKS_MAX, hold_ticks)
    elif key == 'skill':
        if hold_flag:
            is_hold = True
            ticks = SKILL_HOLD_DEFAULT_TICKS if hold_ticks is None else min(SKILL_HOLD_TICKS_MAX, hold_ticks)
        elif hold_ticks is not None and hold_ticks > 0:
            is_hold = True
            ticks = min(SKILL_HOLD_TICKS_MAX, hold_ticks)
        else:
            is_hold = False
            ticks = 0
    else:
        raise ValueError(f'Not a skill key: {key}')

    travel = params.get('travel', SKILL_DEFAULT_TRAVEL)
    if not isinstance(travel, int) or isinstance(travel, bool) or travel < 0:
        raise ValueError(f'travelerhydro: travel must be an integer >= 0, got {travel!r}')
    return is_hold, ticks, travel


def parse_pickup_droplets(params: dict) -> int:
    count = params.get('pickup_droplets', 0)
    if not isinstance(count, int) or isinstance(count, bool) or count < 0:
        raise ValueError(f'travelerhydro: pickup_droplets must be an integer >= 0, got {count!r}')
    return count


def burst_hits(params: dict, cons: int) -> int:
    """浮水泡沫命中段数：默认全部命中（8 段，二命 14 段）；``hits`` 指定泡沫飘离目标前命中的段数。"""
    ticks = C2_BURST_TICKS if cons >= 2 else BURST_BASE_TICKS
    hits = params.get('hits', ticks)
    if not isinstance(hits, int) or isinstance(hits, bool) or hits < 0:
        raise ValueError(f'travelerhydro: burst hits must be an integer >= 0, got {hits!r}')
    return min(ticks, hits)


def make_c4_shield_event(request: ActionRequest, duration: float) -> ShieldEvent | None:
    idx, member = owner(request)
    if idx is None or member is None or cons_of(member) < 4:
        return None
    max_hp = resolve_member_stats(request, idx)['hp']
    absorption = max_hp * C4_SHIELD_HP_RATIO
    return ShieldEvent(
        source_id=ID,
        target_id=ID,
        protects='target',
        element='hydro',
        absorption=absorption,
        duration=duration,
        key=C4_SHIELD_KEY,
    )


def apply_suffusion_drain(request: ActionRequest, effects: ActionEffects, level: int) -> float:
    """充盈：生命值高于 50% 时消耗 4% 生命值上限，返回本次露滴附加的基础伤害；未初始化生命状态时跳过扣血。"""
    idx, member = owner(request)
    state = state_of(request)
    if idx is None or member is None or state is None:
        return 0.0
    health = request.health_states.get(ID)
    threshold = DEFINITION.named_parameter('suffusion_hp_threshold', level)
    if health is None or health.maximum <= 0:
        return 0.0, []
    if health.current / health.maximum <= threshold:
        record_rule('suffusion', False, f'{SKILL_NAME}·充盈：生命值未高于 50%', ratio=health.current / health.maximum)
        return 0.0, []
    cost_pct = DEFINITION.named_parameter('suffusion_hp_cost', level)
    cost = health.maximum * cost_pct
    events = []
    if cost > 0:
        events = settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-cost, reason='drain')], effects)
        if member.character.ascension >= 4:
            state.a4_bonus = min(A4_BONUS_CAP, state.a4_bonus + cost * A4_DRAIN_BONUS_RATIO)
    max_hp = resolve_member_stats(request, idx)['hp']
    bonus_pct = DEFINITION.named_parameter('suffusion_bonus_hp', level)
    flat_bonus = max_hp * bonus_pct
    record_rule('suffusion', True, f'{SKILL_NAME}·充盈：消耗生命值并提高露滴伤害', drain=cost, flat_bonus=flat_bonus)
    return flat_bonus, events


def spawn_droplet(request: ActionRequest, effects: ActionEffects) -> bool:
    """突破一：生成 1 枚源水之滴。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1:
        return False
    state.droplets = min(DROPLET_MAX_COUNT, state.droplets + 1)
    state_event(effects, 'droplets', 'refresh', DROPLET_DURATION)
    record_rule('a1', True, f'{A1_NAME}：生成{A1_NAME}源水之滴', droplets=state.droplets)
    return True


def _lowest_hp_member_index(request: ActionRequest, fallback_index: int) -> int:
    if not request.health_states:
        return fallback_index
    lowest_idx = fallback_index
    lowest_ratio = float('inf')
    for i, member in enumerate(request.party):
        h = request.health_states.get(member.character.id)
        if h is None or h.maximum <= 0:
            continue
        ratio = h.current / h.maximum
        if ratio < lowest_ratio:
            lowest_ratio = ratio
            lowest_idx = i
    return lowest_idx


def apply_single_droplet_effects(request: ActionRequest, effects: ActionEffects) -> None:
    """单枚源水之滴拾取效果：突破一 7% 治疗、一命 2 能量、六命最低血量队友 6% 治疗。"""
    idx, member = owner(request)
    if idx is None or member is None:
        return
    cons = cons_of(member)
    effects.healings.append(
        HealingEffect(
            target='caster',
            healing=Healing(name=A1_NAME, scaling_stat=ScalingStat.HP, multiplier=A1_HEAL_PERCENT),
        )
    )
    if cons >= 1:
        effects.energy_events.append(
            EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY_RESTORE, reason=C1_NAME)
        )
        record_rule('c1', True, f'{C1_NAME}：拾取源水之滴恢复能量', energy=C1_ENERGY_RESTORE)
    if cons >= 6:
        lowest_idx = _lowest_hp_member_index(request, idx)
        effects.healings.append(
            HealingEffect(
                target='member',
                target_index=lowest_idx,
                scaling_owner='target',
                healing=Healing(name=C6_NAME, scaling_stat=ScalingStat.HP, multiplier=C6_HEAL_PERCENT),
            )
        )
        record_rule('c6', True, f'{C6_NAME}：为生命值百分比最低的角色恢复生命', target_index=lowest_idx)


def pickup_droplets(request: ActionRequest, effects: ActionEffects, count: int) -> int:
    """拾取至多 count 枚源水之滴（含那维莱特、希格雯生成的）。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1 or count <= 0:
        return 0
    if available_droplets(request.character_states, ID) <= 0:
        return 0
    picked = take_droplets(request.character_states, ID, count)
    for _ in range(picked):
        apply_single_droplet_effects(request, effects)
    record_rule('a1', True, f'{A1_NAME}：拾取 {picked} 枚源水之滴', picked=picked)
    return picked


def apply_hit_modifiers(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """命中前附加充盈基础伤害（露滴）与突破四基础伤害（喷发激流）。"""
    caster = request.party[request.caster_index]
    if caster.character.id != ID:
        return
    source = resolution.skill.source
    if source is None:
        return
    if source.key == 'skill_dewdrop':
        inputs = inputs_of(request)
        hit_bonus = inputs.dewdrop_hit_bonuses.pop(0) if inputs.dewdrop_hit_bonuses else 0.0
        bonus = inputs.dewdrop_flat_bonus + hit_bonus
        if bonus > 0:
            resolution.additive_base_damage += bonus
    elif source.key == 'skill_torrent':
        state = state_of(request)
        if state is not None and caster.character.ascension >= 4 and state.a4_bonus > 0:
            bonus = state.a4_bonus
            state.a4_bonus = 0.0
            resolution.additive_base_damage += bonus
            record_rule('a4', True, f'{A4_NAME}：喷发激流伤害提高', flat_bonus=bonus)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = state_of(request)
    if state is None:
        state = TravelerHydroState()
        request.character_states[ID] = state
    cons = cons_of(member)
    effects = ActionEffects()

    if key in BASIC_ATTACKS:
        effects.damages = basic_attack_damages(DEFINITION, request)
        return effects

    if key == 'dewdrop':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_dewdrop(level=level, level_mode='final'))
        return effects

    if key == 'torrent_surge':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(skill_torrent(level=level, level_mode='final'))
        return effects

    if key == 'spiritbreath_thorn':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(spiritbreath_thorn(level=level, level_mode='final'))
        return effects

    if key in ('skill', 'skill_hold'):
        is_hold, ticks, _ = parse_skill_params(key, request.action.params)
        level = DEFINITION.action_level(request, 'combat2')
        if state.battle_managed:
            if not is_hold or ticks == 0:
                effects.damages.append(skill_torrent(level=level, level_mode='final'))
            record_rule('skill', True, f'施放{SKILL_NAME}', hold=is_hold, hold_ticks=ticks)
            return effects

        # 显式动作接口（calculate_action）
        state.a4_bonus = 0.0
        if cons >= 4:
            duration = DEFINITION.named_parameter('skill_hold_max_duration', level) if is_hold else 0.75
            shield = make_c4_shield_event(request, duration)
            if shield is not None:
                effects.emitted_events.append(shield)
                record_rule('c4', True, f'{C4_NAME}：生成{C4_SHIELD_NAME}', absorption=shield.absorption)

        if is_hold and ticks > 0:
            last_suffusion = -100
            droplets_count = 0
            hit_bonuses: list[float] = []
            for k in range(ticks):
                effects.damages.append(skill_dewdrop(level=level, level_mode='final'))
                bonus_k = 0.0
                # 每 0.9 秒（54 帧）一次，露滴间隔 15 帧，故第 0, 4, 8... 枚触发充盈
                if k - last_suffusion >= 4:
                    flat_bonus, _ = apply_suffusion_drain(request, effects, level)
                    if flat_bonus > 0:
                        last_suffusion = k
                        bonus_k = flat_bonus
                hit_bonuses.append(bonus_k)
                # 突破一：每秒（60 帧）至多 1 枚，每次施放至多 4 枚
                if member.character.ascension >= 1 and droplets_count < A1_DROPLET_MAX_PER_SKILL and k % 4 == 0:
                    if spawn_droplet(request, effects):
                        droplets_count += 1
            if any(hit_bonuses):
                existing = inputs_of(request)
                request.character_inputs[ID] = existing.model_copy(update={'dewdrop_hit_bonuses': hit_bonuses})

        effects.damages.append(skill_torrent(level=level, level_mode='final'))
        effects.damages.append(spiritbreath_thorn(level=level, level_mode='final'))
        record_rule('skill', True, f'施放{SKILL_NAME}', hold=is_hold, hold_ticks=ticks)
        return effects

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        ticks = burst_hits(request.action.params, cons)
        effects.damages = [burst_tick(level=level, level_mode='final') for _ in range(ticks)]
        if cons >= 2:
            record_rule('c2', True, f'{C2_NAME}：浮水泡沫持续时间延长')
        return effects

    if key == 'dash':
        count = parse_pickup_droplets(request.action.params)
        if not state.battle_managed and count > 0:
            pickup_droplets(request, effects, count)
        return effects

    raise ValueError(f'Unknown TravelerHydro action: {key}')
