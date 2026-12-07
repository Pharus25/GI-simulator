"""迪奥娜：动作效果与规则。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    HealingEffect,
    PeriodicEffect,
    SkillAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from .actions import (
    aimed_shot,
    burst_field,
    burst_initial,
    charged_attack,
    high_plunge,
    icy_paw,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5,
    plunge_collision,
)
from .definition import (
    BURST_FIELD_NAME,
    BURST_TICK_FIRST_FRAME,
    BURST_TICK_INTERVAL_FRAMES,
    BURST_TOTAL_FRAMES,
    C2_NAME,
    C2_SHIELD_BONUS,
    C2_SKILL_DMG_BONUS,
    C6_BUFF_DURATION_SECONDS,
    C6_EM_BONUS,
    C6_HP_THRESHOLD,
    C6_INCOMING_HEAL_BONUS,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_TRAVEL,
    DEFINITION,
    SKILL_HOLD_PAWS,
    SKILL_HOLD_SHIELD_BONUS,
    SKILL_NAME,
    SKILL_TAP_PAWS,
)
from .models import DionaInputs, DionaState

NORMALS = {
    'normal_attack_1': normal_attack_1,
    'normal_attack_2': normal_attack_2,
    'normal_attack_3': normal_attack_3,
    'normal_attack_4': normal_attack_4,
    'normal_attack_5': normal_attack_5,
}
PLUNGES = {
    'plunge_collision': plunge_collision,
    'low_plunge': low_plunge,
    'high_plunge': high_plunge,
}
EXPIRY_KEYS = frozenset(('burst_field',))


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_rule', str(CHARACTER_ID), mechanism_id=f'character:diona.{mechanism}',
               triggered=triggered, reason=reason, **details)


def initialize(request: ActionRequest) -> None:
    request.character_states.setdefault(CHARACTER_ID, DionaState())


def _state(request: ActionRequest) -> DionaState:
    existing = request.character_states.get(CHARACTER_ID)
    if isinstance(existing, DionaState):
        return existing
    state = DionaState()
    request.character_states[CHARACTER_ID] = state
    return state


def _inputs(request: ActionRequest) -> DionaInputs:
    existing = request.character_inputs.get(CHARACTER_ID)
    return existing if isinstance(existing, DionaInputs) else DionaInputs()


def _cons(request: ActionRequest) -> int:
    member = request.party[request.caster_index]
    return constellation_level(member.character, member.constellation)


def parse_travel(params: dict[str, int]) -> int:
    travel = params.get('travel', DEFAULT_TRAVEL)
    if travel < 0:
        raise ValueError(f'diona travel must be >= 0, got {travel}')
    return travel


def parse_aim_params(params: dict[str, int], *, default_hold: int = 1) -> tuple[int, int, int]:
    hold = params.get('hold', default_hold)
    if hold not in (0, 1):
        raise ValueError(f'diona charged_attack hold must be 0 or 1, got {hold}')
    travel = parse_travel(params)
    weakspot = params.get('weakspot', 0)
    return hold, travel, weakspot


def parse_skill_params(params: dict[str, int], *, default_hold: int = 0) -> tuple[int, int]:
    hold = params.get('hold', default_hold)
    if hold not in (0, 1):
        raise ValueError(f'diona skill hold must be 0 or 1, got {hold}')
    travel = parse_travel(params)
    return hold, travel


def compute_shield_absorption(request: ActionRequest, skill_level: int, hold: int) -> float:
    """计算猫爪冻冻护盾的基础吸收量（含长按 1.75 倍与二命 15% 加成，不含护盾强效）。"""
    max_hp = resolve_member_stats(request, request.caster_index)['hp']
    ratio = DEFINITION.named_parameter('shield_hp_ratio', skill_level)
    flat = DEFINITION.named_parameter('shield_flat', skill_level)
    absorption = (ratio * max_hp + flat) * (SKILL_HOLD_SHIELD_BONUS if hold else 1.0)
    if _cons(request) >= 2:
        absorption *= 1.0 + C2_SHIELD_BONUS
    return absorption


def c6_applied_effect(request: ActionRequest, active_index: int) -> AppliedEffect:
    """根据当前场上角色生命值比例生成六命领域增益（>50% 精通+200，<=50% 受治疗加成+30%）。"""
    active_member = request.party[active_index]
    active_id = active_member.character.id
    health = request.health_states.get(active_id)
    ratio = 1.0 if health is None or health.maximum <= 0 else health.current / health.maximum
    if ratio > C6_HP_THRESHOLD:
        buff = Buff(name=C6_NAME, elemental_mastery=C6_EM_BONUS)
        register_buff_source(buff, source=C6_NAME, mechanism_id='character:diona.c6')
        return AppliedEffect(
            source_id=CHARACTER_ID,
            effect_id='diona.c6_em',
            target='member',
            target_index=active_index,
            duration=C6_BUFF_DURATION_SECONDS,
            buff=buff,
        )
    buff = Buff(name=C6_NAME, incoming_healing_bonus=C6_INCOMING_HEAL_BONUS)
    register_buff_source(buff, source=C6_NAME, mechanism_id='character:diona.c6')
    return AppliedEffect(
        source_id=CHARACTER_ID,
        effect_id='diona.c6_heal',
        target='member',
        target_index=active_index,
        duration=C6_BUFF_DURATION_SECONDS,
        buff=buff,
    )


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = request.character_states.get(CHARACTER_ID)
    if not isinstance(state, DionaState):
        return
    if key == 'burst_field':
        state.burst_field_active = False


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = dict(getattr(request.action, 'params', {}) or {})

    if key in NORMALS:
        parse_travel(params)
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[NORMALS[key](level=level, level_mode='final')])

    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[PLUNGES[key](level=level, level_mode='final')])

    if key in ('aimed_shot', 'charged_attack'):
        inputs = _inputs(request)
        default_hold = 0 if key == 'aimed_shot' else (inputs.hold if inputs.hold is not None else 1)
        hold, _, _ = parse_aim_params(params, default_hold=default_hold)
        level = DEFINITION.action_level(request, 'combat1')
        skill = aimed_shot(level=level, level_mode='final') if hold == 0 else charged_attack(level=level, level_mode='final')
        record_rule('aimed_shot', True, '瞄准射击', hold=hold)
        return ActionEffects(damages=[skill])

    state = _state(request)
    cons = _cons(request)

    if key in ('skill', 'skill_hold'):
        inputs = _inputs(request)
        default_hold = 1 if key == 'skill_hold' else (inputs.hold if inputs.hold is not None else 0)
        hold, _ = parse_skill_params(params, default_hold=default_hold)
        skill_level = DEFINITION.action_level(request, 'combat2')
        paw_count = SKILL_HOLD_PAWS if hold else SKILL_TAP_PAWS
        damages = [icy_paw(level=skill_level, level_mode='final') for _ in range(paw_count)]
        emitted_events = []
        if not state.battle_managed:
            absorption = compute_shield_absorption(request, skill_level, hold)
            dur_per_paw = DEFINITION.named_parameter('shield_duration_per_paw', skill_level)
            emitted_events.append(
                ShieldEvent(
                    source_id=CHARACTER_ID,
                    key='diona.skill',
                    element='cryo',
                    absorption=absorption,
                    duration=paw_count * dur_per_paw,
                )
            )
        record_rule('skill', True, '施放猫爪冻冻', hold=hold, paws=paw_count)
        return ActionEffects(damages=damages, emitted_events=emitted_events)

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        state.burst_field_active = True
        state.burst_level = burst_level
        applied = []
        if not state.battle_managed and cons >= 6:
            applied.append(c6_applied_effect(request, request.active_index))
        record_rule('burst', True, '施放最烈特调', burst_level=burst_level)
        return ActionEffects(
            damages=[burst_initial(level=burst_level, level_mode='final')],
            applied_effects=applied,
            state_events=[
                StateEvent(
                    source_id=CHARACTER_ID,
                    key='diona.burst_field',
                    operation='activate',
                    duration=BURST_TOTAL_FRAMES / 60.0,
                )
            ],
            periodic_effects=[
                PeriodicEffect(
                    source_id=CHARACTER_ID,
                    effect_id='diona.field_tick',
                    name=BURST_FIELD_NAME,
                    target='enemy',
                    action=SkillAction(character_key='diona', character_id=CHARACTER_ID, key='field_tick'),
                    interval=BURST_TICK_INTERVAL_FRAMES / 60.0,
                    duration=BURST_TOTAL_FRAMES / 60.0,
                    snapshot=True,
                )
            ],
        )

    if key == 'field_tick':
        burst_level = state.burst_level if isinstance(request.character_states.get(CHARACTER_ID), DionaState) else DEFINITION.action_level(request, 'combat3')
        heal_ratio = DEFINITION.named_parameter('burst_heal_hp_ratio', burst_level)
        heal_flat = DEFINITION.named_parameter('burst_heal_flat', burst_level)
        return ActionEffects(
            damages=[burst_field(level=burst_level, level_mode='final')],
            healings=[
                HealingEffect(
                    target='active',
                    healing=Healing(
                        name=BURST_FIELD_NAME,
                        scaling_stat=ScalingStat.HP,
                        multiplier=heal_ratio * 100.0,
                        flat=heal_flat,
                    ),
                )
            ],
        )

    raise ValueError(f'Unsupported diona action: {key}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    skill = resolution.skill
    if skill.source is None or skill.source.character_id != CHARACTER_ID:
        return
    if skill.source.key == 'icy_paw' and _cons(request) >= 2:
        record_rule('c2', True, '二命猫爪冻冻伤害提高', bonus=C2_SKILL_DMG_BONUS)
        buff = Buff(name=C2_NAME, damage_bonus=C2_SKILL_DMG_BONUS)
        register_buff_source(buff, source=C2_NAME, mechanism_id='character:diona.c2')
        resolution.buffs.append(buff)
