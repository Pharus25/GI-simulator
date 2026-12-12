"""绮良良：动作效果与规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.skills.runtime import HitResolution
from .actions import (
    burst_hit, c4_cardamom, cardamom, charged_attack_1, charged_attack_2, charged_attack_3,
    high_plunge, low_plunge, normal_attack_1, normal_attack_2, normal_attack_3_hit_1,
    normal_attack_3_hit_2, normal_attack_4, plunge_collision, skill_flipclaw, skill_kick,
    skill_parcel_hit,
)
from .definition import (
    A1_MAX_STACKS, A1_STACK_RATIO, A4_BURST_BONUS, A4_HP_STEP, A4_NAME, A4_SKILL_BONUS,
    BURST_BASE_CARDAMOMS, C1_HP_STEP, C1_MAX_EXTRA, C2_ABSORPTION_RATIO, C2_DURATION,
    C2_SHIELD_KEY, C6_DURATION, C6_EFFECT_ID, C6_ELEMENTAL_BONUS, C6_NAME, CHARACTER_ID,
    DEFINITION, SHIELD_KEY, SKILL_HOLD_FIRST_PARCEL, SKILL_HOLD_PARCEL_END_OFFSET,
    SKILL_HOLD_PARCEL_INTERVAL, SKILL_MAX_HOLD_FRAMES, SOURCE,
)
from .models import KiraraInputs, KiraraState

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3_hit_1, normal_attack_3_hit_2),
    'normal_attack_4': (normal_attack_4,),
    'charged_attack': (charged_attack_1, charged_attack_2, charged_attack_3),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def owner(request: ActionRequest):
    for index, member in enumerate(request.party):
        if member.character.id == CHARACTER_ID:
            return index, member
    return None, None


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=CHARACTER_ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=CHARACTER_ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace(
        'character_mechanism', SOURCE, reason,
        status='triggered' if triggered else 'skipped',
        mechanism_id=f'{SOURCE}.{mechanism}', owner_id=CHARACTER_ID, **details,
    )


def _live_stats(request: ActionRequest, index: int) -> dict:
    if request.stat_snapshot is not None:
        request = request.model_copy(update={'stat_snapshot': None})
    return resolve_member_stats(request, index)


def shield_hp(request: ActionRequest, skill_level: int) -> float:
    idx, _ = owner(request)
    if idx is None:
        return 0.0
    max_hp = _live_stats(request, idx)['hp']
    pct = DEFINITION.named_parameter('shield_hp_percent', skill_level)
    flat = DEFINITION.named_parameter('shield_flat', skill_level)
    return pct * max_hp + flat


def max_shield_hp(request: ActionRequest, skill_level: int) -> float:
    idx, _ = owner(request)
    if idx is None:
        return 0.0
    max_hp = _live_stats(request, idx)['hp']
    pct = DEFINITION.named_parameter('shield_max_hp_percent', skill_level)
    flat = DEFINITION.named_parameter('shield_max_flat', skill_level)
    return pct * max_hp + flat


def skill_shield_event(
    request: ActionRequest,
    skill_level: int,
    *,
    existing_hp: float = 0.0,
    ratio: float = 1.0,
) -> ShieldEvent:
    base = shield_hp(request, skill_level) * ratio
    cap = max_shield_hp(request, skill_level)
    amount = min(existing_hp + base, cap)
    duration = DEFINITION.named_parameter('shield_duration', skill_level)
    record_rule(
        'skill_shield', True, '生成安全运输护盾',
        base=base, existing_hp=existing_hp, absorption=amount, cap=cap,
    )
    return ShieldEvent(
        source_id=CHARACTER_ID,
        key=SHIELD_KEY,
        element='dendro',
        absorption=amount,
        duration=duration,
        protects='active',
    )


def a1_shield_event(
    request: ActionRequest,
    skill_level: int,
    stacks: int,
    *,
    existing_hp: float = 0.0,
) -> ShieldEvent | None:
    _, member = owner(request)
    if member is None or member.character.ascension < 1 or stacks <= 0:
        return None
    clamped = min(stacks, A1_MAX_STACKS)
    return skill_shield_event(
        request, skill_level,
        existing_hp=existing_hp, ratio=A1_STACK_RATIO * clamped,
    )


def c2_shield_events(
    request: ActionRequest,
    skill_level: int,
    target_indices: tuple[int, ...],
) -> list[ShieldEvent]:
    """二命：猫箱急件冲撞触及队伍中其他角色时施加安全运输护盾·要件（联机机制，gcsim 未实现）。"""
    caster_idx, member = owner(request)
    if member is None or cons_of(member) < 2 or not target_indices:
        return []
    absorption = max_shield_hp(request, skill_level) * C2_ABSORPTION_RATIO
    events: list[ShieldEvent] = []
    seen: set[int] = set()
    for target_index in target_indices:
        if target_index == caster_idx or not (0 <= target_index < len(request.party)) or target_index in seen:
            continue
        seen.add(target_index)
        target_id = request.party[target_index].character.id
        events.append(ShieldEvent(
            source_id=CHARACTER_ID,
            key=C2_SHIELD_KEY,
            element='dendro',
            absorption=absorption,
            duration=C2_DURATION,
            protects='target',
            target_id=target_id,
        ))
    if events:
        record_rule('c2', True, '施加安全运输护盾·要件', targets=len(events), absorption=absorption)
    return events


def c6_effects(request: ActionRequest) -> list[AppliedEffect]:
    _, member = owner(request)
    if member is None or cons_of(member) < 6:
        return []
    buff = _buff('c6', name=C6_NAME, all_elemental_damage_bonus=C6_ELEMENTAL_BONUS)
    record_rule('c6', True, f'{C6_NAME}：全队全元素伤害加成 +{C6_ELEMENTAL_BONUS}%')
    return [
        AppliedEffect(
            effect_id=C6_EFFECT_ID,
            source_id=CHARACTER_ID,
            target='member',
            target_index=i,
            duration=C6_DURATION,
            origin=_origin('c6'),
            buff=buff,
        )
        for i in range(len(request.party))
    ]


def apply_a4_bonus(
    request: ActionRequest,
    resolution: HitResolution,
    hit_context,
    effects: ActionEffects,
) -> None:
    """突破四：每 1000 点生命值上限提升 0.4% 战技伤害、0.3% 爆发伤害（实时读取）。"""
    del hit_context, effects
    skill = resolution.skill
    if skill.source is None or skill.source.character_id != CHARACTER_ID:
        return
    if skill.damage_type not in ('skill', 'burst'):
        return
    idx, member = owner(request)
    if member is None or member.character.ascension < 4:
        return
    max_hp = _live_stats(request, idx)['hp']
    rate = A4_SKILL_BONUS if skill.damage_type == 'skill' else A4_BURST_BONUS
    bonus = (max_hp / A4_HP_STEP) * rate
    resolution.buffs.append(_buff('a4', name=A4_NAME, damage_bonus=bonus))


def parcel_hit_frames(hold: int, short_hold: int) -> list[int]:
    if short_hold:
        return [17]
    clamped = min(max(hold, 1), SKILL_MAX_HOLD_FRAMES)
    return list(range(SKILL_HOLD_FIRST_PARCEL, clamped + SKILL_HOLD_PARCEL_END_OFFSET + 1, SKILL_HOLD_PARCEL_INTERVAL))


def _kirara_inputs(request: ActionRequest) -> KiraraInputs:
    raw = request.character_inputs.get(CHARACTER_ID)
    return raw if isinstance(raw, KiraraInputs) else KiraraInputs()


def _kirara_state(request: ActionRequest) -> KiraraState:
    raw = request.character_states.get(CHARACTER_ID)
    return raw.model_copy(deep=True) if isinstance(raw, KiraraState) else KiraraState()


def _build_skill(request: ActionRequest) -> ActionEffects:
    level = DEFINITION.action_level(request, 'combat2')
    params = request.action.params
    hold = params.get('hold', 0)
    short_hold = params.get('short_hold', 0)
    if request.action.key == 'skill_hold' and hold <= 0 and short_hold == 0:
        short_hold = 1
    inputs = _kirara_inputs(request)

    if short_hold != 0 or hold > 0:
        hits = parcel_hit_frames(hold, short_hold)
        damages = [skill_parcel_hit(level=level, level_mode='final') for _ in hits]
        damages.append(skill_flipclaw(level=level, level_mode='final'))
        emitted: list = []
        if not inputs.defer_shield:
            existing = 0.0
            shield_ev = skill_shield_event(request, level, existing_hp=existing)
            emitted.append(shield_ev)
            if inputs.a1_stacks:
                a1_ev = a1_shield_event(request, level, inputs.a1_stacks, existing_hp=shield_ev.absorption)
                if a1_ev is not None:
                    emitted.append(a1_ev)
            if inputs.c2_target_indices:
                emitted.extend(c2_shield_events(request, level, inputs.c2_target_indices))
        return ActionEffects(
            damages=damages,
            immediate_effects=c6_effects(request),
            emitted_events=emitted,
        )

    emitted_tap = [] if inputs.defer_shield else [skill_shield_event(request, level)]
    return ActionEffects(
        damages=[skill_kick(level=level, level_mode='final')],
        immediate_effects=c6_effects(request),
        emitted_events=emitted_tap,
    )


def burst_cardamom_count(request: ActionRequest) -> int:
    idx, member = owner(request)
    if member is None:
        return BURST_BASE_CARDAMOMS
    count = BURST_BASE_CARDAMOMS
    if cons_of(member) >= 1:
        max_hp = _live_stats(request, idx)['hp']
        count += min(int(max_hp // C1_HP_STEP), C1_MAX_EXTRA)
    return count


def _build_burst(request: ActionRequest) -> ActionEffects:
    level = DEFINITION.action_level(request, 'combat3')
    inputs = _kirara_inputs(request)
    state = _kirara_state(request)
    count = burst_cardamom_count(request)
    state.cardamoms = count
    followups: list[FollowupAction] = []
    if inputs.cardamom_hits is not None and inputs.cardamom_hits > 0:
        hits = min(inputs.cardamom_hits, count)
        card_skill = cardamom(level=level, level_mode='final')
        for _ in range(hits):
            followups.append(FollowupAction(action=card_skill))
        state.cardamoms = count - hits
    request.character_states[CHARACTER_ID] = state
    return ActionEffects(
        damages=[burst_hit(level=level, level_mode='final')],
        immediate_effects=c6_effects(request),
        followups=followups,
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key in ('skill', 'skill_hold'):
        return _build_skill(request)
    if key == 'burst':
        return _build_burst(request)
    if key == 'cardamom':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[cardamom(level=level, level_mode='final')])
    if key == 'c4_cardamom':
        return ActionEffects(damages=[c4_cardamom()])
    raise ValueError(f'Unsupported kirara action: {key}')
