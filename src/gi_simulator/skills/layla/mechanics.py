"""莱依拉：动作效果与规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    PeriodicEffect,
    SkillAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ShieldEndEvent, ShieldEvent
from gi_simulator.skills.runtime import HitResolution
from .actions import (
    charged_1,
    charged_2,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    shooting_star,
    skill_initial,
    starlight_slug,
)
from .definition import (
    A1_BUFF_NAME,
    A1_MAX_STACKS,
    A1_NAME,
    A1_SHIELD_STRENGTH_PER_STACK,
    A4_HP_RATIO,
    A4_NAME,
    BURST_FIRST_SEARCH_FRAME,
    BURST_NAME,
    BURST_SEARCH_INTERVAL_FRAMES,
    C1_NAME,
    C1_SHIELD_MULTIPLIER,
    C2_ENERGY_RESTORE,
    C2_NAME,
    C4_BUFF_NAME,
    C4_DURATION_SECONDS,
    C4_EFFECT_ID,
    C4_HP_RATIO,
    C4_NAME,
    C6_DMG_BONUS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SHIELD_KEY,
    SHIELD_NAME,
    SKILL_NAME,
    STAR_MAX,
)
from .models import LaylaInputs, LaylaState

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'charged_attack': (charged_1, charged_2),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_rule',
        str(CHARACTER_ID),
        mechanism_id=f'character:layla.{mechanism}',
        triggered=triggered,
        reason=reason,
        **details,
    )


def _member_index(request: ActionRequest) -> int | None:
    for idx, member in enumerate(request.party):
        if member.character.id == CHARACTER_ID:
            return idx
    return None


def _cons(request: ActionRequest) -> int:
    idx = _member_index(request)
    if idx is None:
        return 0
    member = request.party[idx]
    return constellation_level(member.character, member.constellation)


def _ascension(request: ActionRequest) -> int:
    idx = _member_index(request)
    if idx is None:
        return 0
    return request.party[idx].character.ascension


def _state(request: ActionRequest) -> LaylaState:
    existing = request.character_states.get(CHARACTER_ID)
    if isinstance(existing, LaylaState):
        return existing
    state = LaylaState()
    request.character_states[CHARACTER_ID] = state
    return state


def _inputs(request: ActionRequest) -> LaylaInputs:
    existing = request.character_inputs.get(CHARACTER_ID)
    return existing if isinstance(existing, LaylaInputs) else LaylaInputs()


def initialize(request: ActionRequest) -> None:
    request.character_states.setdefault(CHARACTER_ID, LaylaState())


def compute_shield_absorption(request: ActionRequest, skill_level: int) -> float:
    idx = _member_index(request)
    if idx is None:
        return 0.0
    stats = resolve_member_stats(request, idx)
    ratio = DEFINITION.named_parameter('shield_hp_ratio', skill_level)
    flat = DEFINITION.named_parameter('shield_hp_flat', skill_level)
    absorption = ratio * stats['hp'] + flat
    if _cons(request) >= 1:
        absorption *= C1_SHIELD_MULTIPLIER
        record_rule('c1', True, f'{C1_NAME}使{SHIELD_NAME}吸收量提高 20%', absorption=absorption)
    return absorption


def shield_event(
    request: ActionRequest,
    skill_level: int,
    *,
    existing_hp: float | None = None,
) -> ShieldEvent:
    absorption = (
        existing_hp
        if existing_hp is not None
        else compute_shield_absorption(request, skill_level)
    )
    duration = DEFINITION.named_parameter('shield_duration', skill_level)
    active_id = request.party[request.active_index].character.id
    return ShieldEvent(
        source_id=CHARACTER_ID,
        target_id=active_id,
        element='cryo',
        absorption=absorption,
        duration=duration,
        protects='active',
        key=SHIELD_KEY,
    )


def add_night_stars_to_state(state: LaylaState, count: int, *, ascension: int) -> int:
    """向状态添加晚星；按本地描述，突破一每实际获得 1 枚晚星叠 1 层深眠（至多 4 层）。

    与 gcsim 差异：
    1) gcsim addNightStars 每次调用仅 a1Stack++（加 2 星也只加 1 层），此处按本地描述「每获得一枚晚星时」计实际获得数；
    2) gcsim 在 stars 已满 4 时仍会执行 a1Stack++，此处按「获得」理解，未增加晚星时不叠层。
    """
    if state.shooting_stars or count <= 0:
        return 0
    gained = min(count, STAR_MAX - state.night_stars)
    if gained <= 0:
        return 0
    state.night_stars += gained
    if ascension >= 1:
        state.a1_stacks = min(A1_MAX_STACKS, state.a1_stacks + gained)
    return gained


def c4_applied_effects(request: ActionRequest) -> list[AppliedEffect]:
    """为全队所有队员生成四命「启明」效果（3 秒）。"""
    origin = BuffOrigin(source=C4_NAME, mechanism_id='character:layla.c4')
    return [
        AppliedEffect(
            effect_id=C4_EFFECT_ID,
            source_id=CHARACTER_ID,
            target='member',
            target_index=idx,
            duration=C4_DURATION_SECONDS,
            buff=Buff(name=C4_BUFF_NAME),
            origin=origin,
        )
        for idx, _member in enumerate(request.party)
    ]


def _has_c4_effect(request: ActionRequest, target_index: int) -> bool:
    return any(
        isinstance(entry, AppliedEffect)
        and entry.source_id == CHARACTER_ID
        and entry.effect_id == C4_EFFECT_ID
        for entry in request.party[target_index].buffs
    )


def skill_effects(request: ActionRequest) -> ActionEffects:
    level = DEFINITION.action_level(request, 'combat2')
    effects = ActionEffects(damages=[skill_initial(level=level, level_mode='final')])
    inputs = _inputs(request)
    if not inputs.defer_shield:
        state = _state(request)
        existing_hp = None
        state.shield_active = True
        effects.emitted_events.append(shield_event(request, level, existing_hp=existing_hp))
        record_rule('skill_shield', True, f'施放{SKILL_NAME}展开{SHIELD_NAME}')
    return effects


def burst_effects(request: ActionRequest) -> ActionEffects:
    level = DEFINITION.action_level(request, 'combat3')
    effects = ActionEffects()
    state = _state(request)
    if not state.battle_managed:
        duration = DEFINITION.named_parameter('burst_duration', level)
        effects.periodic_effects.append(
            PeriodicEffect(
                effect_id='layla.starlight_slug',
                source_id=CHARACTER_ID,
                action=DEFINITION.action('starlight_slug', level, 'final'),
                duration=duration,
                interval=BURST_SEARCH_INTERVAL_FRAMES / 60.0,
                first_delay=BURST_FIRST_SEARCH_FRAME / 60.0,
                max_ticks=8,
            )
        )
    record_rule('burst', True, f'施放{BURST_NAME}')
    return effects


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'skill':
        return skill_effects(request)
    if key == 'shooting_star':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[shooting_star(level=level, level_mode='final')])
    if key == 'burst':
        return burst_effects(request)
    if key == 'starlight_slug':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[starlight_slug(level=level, level_mode='final')])
    raise ValueError(f'Unsupported layla action: {key}')


def collect_buffs(request: ActionRequest, member_index: int) -> list[Buff]:
    """突破一：安眠帷幕护盾存在时，为受护盾庇护的当前场上角色提供护盾强效。"""
    state = request.character_states.get(CHARACTER_ID)
    if not isinstance(state, LaylaState):
        return []
    if not state.shield_active or state.a1_stacks <= 0 or _ascension(request) < 1:
        return []
    if member_index != request.active_index:
        return []
    buff = Buff(name=A1_BUFF_NAME, shield_strength=A1_SHIELD_STRENGTH_PER_STACK * state.a1_stacks)
    register_buff_source(buff, A1_NAME, 'character:layla.a1_deep_sleep')
    return [buff]


def before_hit(
    request: ActionRequest,
    resolution: HitResolution,
    hit_context,
    effects: ActionEffects,
) -> None:
    del effects
    if not hit_context.hit:
        return
    idx = _member_index(request)
    if idx is None:
        return
    skill = resolution.skill
    source = skill.source
    inputs = _inputs(request)
    cons = _cons(request)
    asc = _ascension(request)

    if source is not None and source.character_id == CHARACTER_ID:
        if source.key == 'shooting_star':
            if asc >= 4:
                hp = (
                    inputs.shooting_star_hp
                    if inputs.shooting_star_hp is not None
                    else resolve_member_stats(request, idx)['hp']
                )
                flat_bonus = A4_HP_RATIO * hp
                resolution.additive_base_damage += flat_bonus
                resolution.modifier_usages.append(
                    BuffUsage(
                        name=A4_NAME,
                        origin=BuffOrigin(source=A4_NAME, mechanism_id='character:layla.a4_sweet_slumber'),
                        recipient_id=CHARACTER_ID,
                        values={'additive_base_damage': flat_bonus},
                        category='modifier',
                    )
                )
                record_rule('a4_sweet_slumber', True, f'{A4_NAME}提高飞星伤害', bonus=flat_bonus)
            if cons >= 6:
                buff = Buff(name=C6_NAME, damage_bonus=C6_DMG_BONUS)
                register_buff_source(buff, C6_NAME, 'character:layla.c6')
                resolution.buffs.append(buff)
        elif source.key == 'starlight_slug':
            if inputs.burst_cast_hp is not None:
                # gcsim 在施放爆发时计算 FlatDmg = burst[lvl] * c.MaxHP()；若与快照时 HP 不同则补差值
                snap_hp = resolve_member_stats(request, idx)['hp']
                hp_diff = inputs.burst_cast_hp - snap_hp
                if abs(hp_diff) > 1e-6:
                    resolution.additive_base_damage += resolution.skill.multiplier * hp_diff
            if cons >= 6:
                buff = Buff(name=C6_NAME, damage_bonus=C6_DMG_BONUS)
                register_buff_source(buff, C6_NAME, 'character:layla.c6')
                resolution.buffs.append(buff)

    # 四命「启明」：任意队员的普攻或重击命中时，附加莱依拉实时生命值上限 5% 的基础伤害
    if cons >= 4 and resolution.skill.damage_type in ('normal', 'charged'):
        caster_id = request.party[request.caster_index].character.id
        if _has_c4_effect(request, request.caster_index):
            hp = resolve_member_stats(request, idx)['hp']
            flat_bonus = C4_HP_RATIO * hp
            resolution.additive_base_damage += flat_bonus
            resolution.modifier_usages.append(
                BuffUsage(
                    name=C4_BUFF_NAME,
                    origin=BuffOrigin(source=C4_NAME, mechanism_id='character:layla.c4'),
                    recipient_id=caster_id,
                    values={'additive_base_damage': flat_bonus},
                    category='modifier',
                )
            )
            record_rule('c4', True, f'{C4_BUFF_NAME}提高普攻/重击伤害', target=str(caster_id), bonus=flat_bonus)


def after_hit(
    request: ActionRequest,
    resolution: HitResolution,
    hit_context,
    effects: ActionEffects,
    health_events,
) -> None:
    del health_events
    if not hit_context.hit:
        return
    source = resolution.skill.source
    if source is not None and source.character_id == CHARACTER_ID and source.key == 'shooting_star':
        if _cons(request) >= 2:
            effects.energy_events.append(
                EnergyEvent(
                    kind='direct_energy',
                    source_id=CHARACTER_ID,
                    target_id=CHARACTER_ID,
                    amount=C2_ENERGY_RESTORE,
                    reason=C2_NAME,
                )
            )
            record_rule('c2', True, f'{C2_NAME}恢复 {C2_ENERGY_RESTORE:g} 点能量')


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    del effects
    if isinstance(event, ShieldEndEvent) and event.source_id == CHARACTER_ID and event.key == SHIELD_KEY:
        state = request.character_states.get(CHARACTER_ID)
        if isinstance(state, LaylaState):
            state.shield_active = False
            state.a1_stacks = 0
            if not state.shooting_stars:
                state.night_stars = 0
            record_rule('skill_shield', True, f'{SHIELD_NAME}结束', end_reason=event.reason)
