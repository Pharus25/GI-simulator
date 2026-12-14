"""旅行者（雷）的技能、丰穰勾玉、突破天赋与命座机制。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    EnergyEvent,
    FollowupAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import burst_initial, falling_thunder, skill_blade
from .definition import (
    A1_NAME,
    A4_ER_SHARE_RATIO,
    A4_NAME,
    AMULET_MIN_DELAY_FRAMES,
    BURST_NAME,
    C1_MAX_AMULETS,
    C1_NAME,
    C2_DURATION,
    C2_ELECTRO_RES_SHRED,
    C2_NAME,
    C4_ENERGY_MULTIPLIER,
    C4_ENERGY_THRESHOLD,
    C4_NAME,
    C6_DAMAGE_MULTIPLIER,
    C6_EXTRA_ENERGY,
    C6_NAME,
    C6_TRIGGER_INTERVAL,
    CHARACTER_ID,
    DEFINITION,
    SKILL_DEFAULT_HITS,
    SKILL_MAX_AMULETS,
    SKILL_MAX_HITS,
    SKILL_NAME,
    SKILL_PARAMS,
)
from .models import TravelerElectroInputs, TravelerElectroState

ID = CHARACTER_ID
SOURCE = 'character:travelerelectro'
EXPIRY_KEYS = frozenset({'burst'})


def owner(request: ActionRequest):
    for index, member in enumerate(request.party):
        if member.character.id == ID:
            return index, member
    return None, None


def state_of(request: ActionRequest) -> TravelerElectroState | None:
    state = request.character_states.get(ID)
    return state if isinstance(state, TravelerElectroState) else None


def inputs_of(request: ActionRequest) -> TravelerElectroInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerElectroInputs) else TravelerElectroInputs()


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, *, name: str, **kwargs) -> Buff:
    return register_buff_source(Buff(name=name, **kwargs), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(rule: str, triggered: bool, summary: str, **details) -> None:
    emit_trace(
        'character_mechanism',
        SOURCE,
        summary,
        mechanism_id=f'{SOURCE}.{rule}',
        status='triggered' if triggered else 'skipped',
        owner_id=ID,
        **details,
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, TravelerElectroState())


def parse_skill_params(params: dict | None) -> tuple[int, int | None, int]:
    data = params or {}
    unknown = set(data) - SKILL_PARAMS
    if unknown:
        raise ValueError(f'Traveler (Electro) skill does not accept parameters: {", ".join(sorted(unknown))}')
    hits = data.get('hits', SKILL_DEFAULT_HITS)
    if type(hits) is not int or hits < 1 or hits > SKILL_MAX_HITS:
        raise ValueError(f'Traveler (Electro) skill hits must be an integer between 1 and {SKILL_MAX_HITS}, got {hits!r}')
    max_amulets = data.get('max_amulets')
    if max_amulets is not None and (type(max_amulets) is not int or max_amulets < 0):
        raise ValueError(f'Traveler (Electro) max_amulets must be a non-negative integer, got {max_amulets!r}')
    amulet_delay = data.get('amulet_delay', AMULET_MIN_DELAY_FRAMES)
    if type(amulet_delay) is not int or amulet_delay < 0:
        raise ValueError(f'Traveler (Electro) amulet_delay must be a non-negative integer, got {amulet_delay!r}')
    return hits, max_amulets, max(amulet_delay, AMULET_MIN_DELAY_FRAMES)


def _collector_below_c4_threshold(request: ActionRequest, collector_id: int) -> bool:
    eq_state = request.equipment_states.get(collector_id)
    cur_energy = eq_state.energy if eq_state is not None else None
    if cur_energy is None:
        return False
    try:
        reg = character_registration(collector_id)
    except ValueError:
        reg = None
    max_energy = reg.energy_max if reg is not None else None
    if not max_energy or max_energy <= 0:
        return False
    return (cur_energy / max_energy) < C4_ENERGY_THRESHOLD


def collect_amulets_effects(request: ActionRequest, collector_index: int) -> ActionEffects:
    """拾取场上所有丰穰勾玉，返回充能增益（Extra）与元素能量恢复事件。"""
    state = state_of(request)
    own_idx, member = owner(request)
    if state is None or state.amulets <= 0 or member is None or own_idx is None:
        return ActionEffects()
    if collector_index < 0 or collector_index >= len(request.party):
        raise ValueError(f'Invalid collector_index: {collector_index}')

    count = state.amulets
    skill_level = state.skill_level
    collector = request.party[collector_index]
    collector_id = collector.character.id

    per_amulet = DEFINITION.named_parameter('skill_energy', skill_level)
    energy_amount = per_amulet * count
    if cons_of(member) >= 4 and _collector_below_c4_threshold(request, collector_id):
        energy_amount *= C4_ENERGY_MULTIPLIER
        record_rule('c4', True, f'{C4_NAME}：拾取者能量低于 35%，勾玉回能翻倍',
                    collector=collector_id, energy=energy_amount)

    base_er_percent = DEFINITION.named_parameter('skill_er_bonus', skill_level) * 100.0
    a4_er_percent = 0.0
    if member.character.ascension >= 4:
        non_extra_er = resolve_member_stats(request, own_idx, non_extra=True)['energy_recharge']
        a4_er_percent = non_extra_er * (A4_ER_SHARE_RATIO * 100.0)
        record_rule('a4', True, f'{A4_NAME}：额外分享旅行者非 Extra 充能的 10%',
                    non_extra_er=non_extra_er, bonus_percent=a4_er_percent)

    total_er_percent = base_er_percent + a4_er_percent
    er_duration = DEFINITION.named_parameter('skill_er_duration', skill_level)
    state.amulets = 0

    record_rule('skill', True, f'拾取 {count} 枚丰穰勾玉',
                collector=collector_id, energy=energy_amount, er_percent=total_er_percent, duration=er_duration)
    return ActionEffects(
        applied_effects=[
            AppliedEffect(
                effect_id='travelerelectro.amulet_er',
                source_id=ID,
                target='member',
                target_index=collector_index,
                duration=er_duration,
                origin=_origin('skill'),
                buff=_buff('skill', name=f'{SKILL_NAME}·丰穰勾玉', energy_recharge=total_er_percent, extra=True),
            )
        ],
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=ID,
                target_id=collector_id,
                amount=energy_amount,
                reason=f'{SOURCE}.amulet',
            )
        ],
    )


def cast_skill(request: ActionRequest) -> ActionEffects:
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None:
        raise ValueError('Traveler (Electro) must be in party to cast skill')
    hits, max_amulets_param, _ = parse_skill_params(getattr(request.action, 'params', None))
    skill_level = DEFINITION.action_level(request, 'combat2')
    cons = cons_of(member)
    max_amulets = C1_MAX_AMULETS if cons >= 1 else SKILL_MAX_AMULETS
    if max_amulets_param is not None:
        max_amulets = min(max_amulets, max_amulets_param)
    if cons >= 1:
        record_rule('c1', True, f'{C1_NAME}：丰穰勾玉上限提升至 3 枚', max_amulets=max_amulets)

    # 施放时清除此前未拾取的丰穰勾玉
    state.skill_level = skill_level
    state.amulets = 0
    state.max_amulets = max_amulets

    damages = [skill_blade(level=skill_level, level_mode='final') for _ in range(hits)]
    applied_effects: list[AppliedEffect] = []
    energy_events: list[EnergyEvent] = []

    if not state.battle_managed:
        inputs = inputs_of(request)
        if inputs.skill_hit:
            state.amulets = min(hits, max_amulets)
        if inputs.pickup_amulets and state.amulets > 0:
            collector_index = inputs.collector_index if inputs.collector_index is not None else request.active_index
            pickup = collect_amulets_effects(request, collector_index)
            applied_effects.extend(pickup.applied_effects)
            energy_events.extend(pickup.energy_events)

    record_rule('skill', True, f'施放{SKILL_NAME}', hits=hits, max_amulets=max_amulets)
    return ActionEffects(
        damages=damages,
        applied_effects=applied_effects,
        energy_events=energy_events,
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None:
        raise ValueError('Traveler (Electro) must be in party to cast burst')
    burst_level = DEFINITION.action_level(request, 'combat3')
    duration = DEFINITION.named_parameter('burst_duration', burst_level)
    state.burst_active = True
    state.burst_level = burst_level
    record_rule('burst', True, f'施放{BURST_NAME}，开启雷霆绕身', level=burst_level, duration=duration)
    return ActionEffects(
        damages=[burst_initial(level=burst_level, level_mode='final')],
        state_events=[
            StateEvent(
                source_id=ID,
                key='travelerelectro.burst',
                operation='refresh',
                duration=duration,
            )
        ],
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        return ActionEffects(damages=basic_attack_damages(DEFINITION, request))
    if key == 'skill':
        return cast_skill(request)
    if key == 'burst':
        return cast_burst(request)
    if key == 'falling_thunder':
        state = state_of(request)
        if state is None or (not state.burst_active and not state.battle_managed):
            raise ValueError('Traveler (Electro) falling_thunder requires Lightning Shroud (雷霆绕身) to be active')
        return ActionEffects(damages=[falling_thunder(level=state.burst_level, level_mode='final')])
    raise ValueError(f'Unsupported travelerelectro action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """六命「撼世的神雷」：每第 3 次威光落雷造成 200% 伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != 'falling_thunder':
        return
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None or cons_of(member) < 6:
        return
    next_hits = state.c6_hits + 1
    if next_hits >= C6_TRIGGER_INTERVAL:
        state.c6_hits = 0
        state.c6_pending_energy = True
        resolution.talent_multiplier *= C6_DAMAGE_MULTIPLIER
        record_rule('c6', True, f'{C6_NAME}：本次威光落雷造成 200% 伤害')
    else:
        state.c6_hits = next_hits


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """威光落雷命中：为当前场上角色恢复能量；二命降低雷抗 15%；六命第 3 次额外回能 1 点。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != 'falling_thunder':
        return
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None:
        return
    if not context.hit:
        state.c6_pending_energy = False
        return

    active_member = request.party[request.active_index]
    active_id = active_member.character.id
    regen = DEFINITION.named_parameter('burst_energy_regen', state.burst_level)
    effects.energy_events.append(
        EnergyEvent(
            kind='direct_energy',
            source_id=ID,
            target_id=active_id,
            amount=regen,
            reason=f'{SOURCE}.falling_thunder',
        )
    )
    if state.c6_pending_energy:
        state.c6_pending_energy = False
        if cons_of(member) >= 6:
            effects.energy_events.append(
                EnergyEvent(
                    kind='direct_energy',
                    source_id=ID,
                    target_id=active_id,
                    amount=C6_EXTRA_ENERGY,
                    reason=f'{SOURCE}.c6',
                )
            )
            record_rule('c6', True, f'{C6_NAME}：威光落雷额外恢复 {C6_EXTRA_ENERGY} 点能量', target=active_id)

    if cons_of(member) >= 2:
        effects.applied_effects.append(
            AppliedEffect(
                effect_id='travelerelectro.c2_shred',
                source_id=ID,
                target='enemy',
                duration=C2_DURATION,
                origin=_origin('c2'),
                buff=_buff(
                    'c2',
                    name=C2_NAME,
                    elemental_resistance_shred={Element.ELECTRO: C2_ELECTRO_RES_SHRED},
                ),
            )
        )
        record_rule('c2', True, f'{C2_NAME}：威光落雷命中降低敌人 15% 雷抗', duration=C2_DURATION)


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """显式接口：雷霆绕身期间，当前场上角色普攻或重击命中时追加威光落雷（按帧战斗由 battle.py 限频并锁面板）。"""
    state = state_of(request)
    if state is None or state.battle_managed or not state.burst_active:
        return
    if event.source_id != event.active_id:
        return
    if event.skill.damage_type not in ('normal', 'charged'):
        return
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            skill=falling_thunder(level=state.burst_level, level_mode='final'),
            reason=f'{BURST_NAME}·威光落雷',
            phase='after_hit',
        )
    )
    record_rule('burst', True, f'{BURST_NAME}：雷霆绕身触发威光落雷', damage_type=event.skill.damage_type)


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'burst':
        if state.burst_active:
            state.burst_active = False
            record_rule('burst', True, '雷霆绕身状态结束')
    else:
        raise ValueError(f'Unknown travelerelectro expiry key: {key}')
