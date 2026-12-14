"""旅行者（火）：动作效果、夜魂加持、焰烈/灼火之槛、突破天赋与命座规则。

说明：
- 突破一「爁炎的真火」（超过 20 点夜魂值时扩大焰烈/灼火之槛范围）在单目标模型中无伤害影响。
- 灼火之槛触发条件按本地描述实现为「当前场上处于灼火之槛中的角色对敌人造成伤害时」（gcsim 为任意角色伤害均触发）。
"""
from enka.enums.gi import Element

from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, EnergyEvent, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import CombatStatus, NightsoulBurstEvent, ReactionEvent, StateEvent
from gi_simulator.skills.nightsoul import consumed, generated
from gi_simulator.skills.runtime import collect_party_values
from gi_simulator.skills.traveler import BASIC_ATTACKS, basic_attack_damages
from .actions import blazing_threshold, burst, scorching_threshold, skill_hold
from .definition import (
    A4_BURST_ENERGY,
    A4_NAME,
    A4_REACTION_ENERGY,
    A4_REACTION_ICD_SECONDS,
    BURST_NIGHTSOUL_GAIN,
    C1_BASE_BONUS,
    C1_NAME,
    C1_NIGHTSOUL_BONUS,
    C2_DURATION_SECONDS,
    C2_MAX_ACTIVATIONS,
    C2_NAME,
    C2_NIGHTSOUL_GAIN,
    C4_DURATION_SECONDS,
    C4_NAME,
    C4_PYRO_BONUS,
    C6_CRIT_DAMAGE,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    NIGHTSOUL_DURATION,
    NIGHTSOUL_EXIT_THRESHOLD,
    NIGHTSOUL_GAIN_SKILL,
    SCORCHING_ICD_SECONDS,
    SKILL_NAME,
)
from .models import ThresholdKind, TravelerPyroInputs, TravelerPyroState

ID = CHARACTER_ID
SOURCE = 'character:travelerpyro'
EXPIRY_KEYS = ('blessing', 'scorching_icd', 'a4_icd', 'c2', 'c4')
INFUSION_DAMAGE_TYPES = ('normal', 'charged', 'plunge')
PYRO_AMPLIFYING_OR_TRANSFORMATIVE = frozenset({
    Reaction.VAPORIZE,
    Reaction.MELT,
    Reaction.OVERLOADED,
    Reaction.BURGEON,
})


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> TravelerPyroState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> TravelerPyroInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, TravelerPyroInputs) else TravelerPyroInputs()


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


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


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(
        StateEvent(source_id=ID, key=f'travelerpyro.{key}', operation=operation, duration=duration)
    )


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = TravelerPyroState()


def statuses(request: ActionRequest) -> list[CombatStatus]:
    state = state_of(request)
    if state is not None and state.blessing:
        return [CombatStatus(key='nightsoul_blessing', target_id=ID, source_id=ID)]
    return []


def expire_in_place(request: ActionRequest, name: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if name == 'blessing':
        exit_blessing(state)
    elif name == 'scorching_icd':
        state.scorching_ready = True
    elif name == 'a4_icd':
        state.a4_reaction_ready = True
    elif name == 'c2':
        state.c2_active = False
        state.c2_activations = 0
    elif name == 'c4':
        state.c4_active = False


def enter_blessing(
    state: TravelerPyroState,
    effects: ActionEffects,
    threshold: ThresholdKind,
    skill_level: int,
) -> float:
    max_points = DEFINITION.named_parameter('nightsoul_max', skill_level)
    points = NIGHTSOUL_GAIN_SKILL if state.blessing else min(max_points, state.nightsoul + NIGHTSOUL_GAIN_SKILL)
    state.blessing = True
    state.nightsoul = points
    state.threshold = threshold
    state.skill_level = skill_level
    state_event(effects, 'blessing', NIGHTSOUL_DURATION)
    record_rule('skill', True, f'进入夜魂加持（{threshold}）', nightsoul=points)
    return points


def exit_blessing(state: TravelerPyroState) -> bool:
    if not state.blessing:
        return False
    state.blessing = False
    state.nightsoul = 0.0
    state.threshold = None
    record_rule('skill', True, '夜魂加持结束，清空夜魂值并移除槛')
    return True


def generate_nightsoul(state: TravelerPyroState, effects: ActionEffects, amount: float, *, level: int = 10) -> float:
    max_points = DEFINITION.named_parameter('nightsoul_max', level)
    before = state.nightsoul
    state.nightsoul = min(max_points, before + amount)
    delta = state.nightsoul - before
    generated(effects, ID, delta)
    return delta


def consume_nightsoul(state: TravelerPyroState, effects: ActionEffects, amount: float) -> float:
    before = state.nightsoul
    state.nightsoul = max(0.0, before - amount)
    delta = before - state.nightsoul
    consumed(effects, ID, delta)
    if state.nightsoul <= NIGHTSOUL_EXIT_THRESHOLD and state.blessing:
        exit_blessing(state)
    return delta


def _activate_c2_window(state: TravelerPyroState, member, effects: ActionEffects) -> None:
    if cons_of(member) >= 2:
        state.c2_active = True
        state.c2_activations = 0
        state_event(effects, 'c2', C2_DURATION_SECONDS)
        record_rule('c2', True, f'{C2_NAME}：开启 12 秒夜魂恢复窗口')


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    _, member = owner(request)
    state = state_of(request)
    if key in BASIC_ATTACKS:
        damages = basic_attack_damages(DEFINITION, request)
        if member is not None and state is not None and state.blessing and cons_of(member) >= 6:
            # 六命：出手时决定是否转为火元素（gcsim），加持在命中前结束也不变回物理；火元素伤害不会再被其他附魔覆盖。
            damages = [
                skill if skill.source is not None and skill.source.key == 'plunge_collision'
                else skill.model_copy(update={'element': Element.PYRO, 'nightsoul': True})
                for skill in damages
            ]
            record_rule('c6', True, f'{C6_NAME}：普攻、重击与下落攻击转为火元素夜魂伤害')
        return ActionEffects(damages=damages)

    if member is None or state is None:
        raise ValueError('Traveler (Pyro) is not initialized in party')

    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects = ActionEffects()
        # 点按施放时移除已有的灼火之槛（同 gcsim DeleteStatus(scoringThresholdKey)）
        if state.threshold == 'scorching':
            state.threshold = None
        _activate_c2_window(state, member, effects)
        if not state.battle_managed:
            enter_blessing(state, effects, 'blazing', level)
        else:
            record_rule('skill', True, f'施放{SKILL_NAME}（点按），等待进入夜魂加持')
        return effects

    if key == 'skill_hold':
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        effects = ActionEffects(damages=[skill_hold(level=level, level_mode='final')])
        _activate_c2_window(state, member, effects)
        if not state.battle_managed:
            enter_blessing(state, effects, 'scorching', level)
        else:
            record_rule('skill', True, f'施放{SKILL_NAME}（长按），等待进入夜魂加持')
        return effects

    if key == 'blazing_threshold':
        level = state.skill_level if state.battle_managed else DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[blazing_threshold(level=level, level_mode='final')])

    if key == 'scorching_threshold':
        level = state.skill_level if state.battle_managed else DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[scorching_threshold(level=level, level_mode='final')])

    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[burst(level=level, level_mode='final')])
        if cons_of(member) >= 4:
            state.c4_active = True
            state_event(effects, 'c4', C4_DURATION_SECONDS)
            record_rule('c4', True, f'{C4_NAME}：获得 {C4_PYRO_BONUS}% 火元素伤害加成', duration=C4_DURATION_SECONDS)
        if not state.battle_managed:
            for _ in range(4):
                generate_nightsoul(state, effects, BURST_NIGHTSOUL_GAIN, level=state.skill_level)
        record_rule('burst', True, '施放灼火燎原')
        return effects

    raise ValueError(f'Unsupported travelerpyro action: {key}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：四命元素爆发后 9 秒 +20% 火元素伤害加成（StatMod）。"""
    state = state_of(request)
    own, member = owner(request)
    if state is None or member is None or index != own:
        return []
    if state.c4_active and cons_of(member) >= 4:
        return [_buff('c4', name=C4_NAME, elemental_damage_bonus={Element.PYRO: C4_PYRO_BONUS})]
    return []


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """一命（实时读取）：槛存在期间场上角色 +6%/+15% 增伤；六命：夜魂加持中普攻/重击/下落不可覆盖火附魔与 +40% 暴伤。"""
    state = state_of(request)
    own, member = owner(request)
    if state is None or member is None:
        return

    skill = resolution.skill
    caster = request.party[request.caster_index]

    # 六命：出手时已转为夜魂性质火元素的普攻、重击与下落攻击暴伤 +40%
    if (
        caster.character.id == ID
        and cons_of(caster) >= 6
        and skill.nightsoul
        and skill.damage_type in INFUSION_DAMAGE_TYPES
    ):
        resolution.buffs.append(_buff('c6', name=C6_NAME, crit_damage=C6_CRIT_DAMAGE))
        record_rule('c6', True, f'{C6_NAME}：暴击伤害 +{C6_CRIT_DAMAGE}%')

    # 一命：槛存在期间（夜魂加持中且有槛），当前场上角色增伤 +6%，若自身处于夜魂加持则再 +9%（snapshot: live）
    if (
        cons_of(member) >= 1
        and state.blessing
        and state.threshold is not None
        and request.caster_index == request.active_index
    ):
        active_id = request.party[request.active_index].character.id
        active_blessing = any(
            s.key == 'nightsoul_blessing' and s.active and s.target_id == active_id
            for s in collect_party_values(request, 'statuses')
        )
        bonus = C1_BASE_BONUS + (C1_NIGHTSOUL_BONUS if active_blessing else 0.0)
        resolution.buffs.append(_buff('c1', name=C1_NAME, damage_bonus=bonus))
        record_rule('c1', True, f'{C1_NAME}：场上角色增伤 +{bonus}%', active_blessing=active_blessing)


def _resolved_damage(event) -> float:
    res = event.result
    if hasattr(res, 'damage'):
        return res.damage
    return res.critical if event.critical else res.non_critical


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """灼火之槛：当前场上处于灼火之槛中的角色对敌人造成伤害时协同攻击（3 秒限频）。"""
    state = state_of(request)
    own, member = owner(request)
    if state is None or member is None or not state.blessing or state.threshold != 'scorching':
        return
    active_id = request.party[request.active_index].character.id
    # 本地描述写「当前场上处于灼火之槛中的角色对敌人造成伤害时」，以本地为准（gcsim 为任意角色伤害都触发）。
    if event.source_id != active_id:
        return
    if _resolved_damage(event) <= 0:
        return
    if hasattr(event, 'skill'):
        if event.skill.reaction_damage == Reaction.BURNING:
            return
        if event.skill.reaction_damage == Reaction.SWIRL and event.skill.element == Element.HYDRO:
            return
    elif hasattr(event, 'reaction'):
        if event.reaction == Reaction.BURNING:
            return
        if event.reaction == Reaction.SWIRL and event.result.breakdown.element == Element.HYDRO:
            return
    inputs = inputs_of(request)
    if not state.scorching_ready or (not state.battle_managed and not inputs.scorching_ready):
        record_rule('skill', False, '灼火之槛处于 3 秒限频冷却中')
        return
    state.scorching_ready = False
    state_event(effects, 'scorching_icd', SCORCHING_ICD_SECONDS)
    followup_skill = scorching_threshold(level=state.skill_level, level_mode='final')
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            skill=followup_skill,
            reason='灼火之槛协同攻击',
            phase='after_hit',
        )
    )
    record_rule('skill', True, '触发灼火之槛协同攻击')


def _is_pyro_reaction(event: ReactionEvent) -> bool:
    if event.reaction in PYRO_AMPLIFYING_OR_TRANSFORMATIVE:
        return True
    if event.reaction == Reaction.BURNING:
        return not event.ongoing
    if event.reaction in (Reaction.SWIRL, Reaction.CRYSTALLIZE):
        return Element.PYRO in event.elements
    return False


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """突破四（反应回能与夜魂迸发回能）与二命（战技后 12 秒火相关反应回夜魂）。"""
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None:
        return

    if isinstance(event, NightsoulBurstEvent):
        if member.character.ascension >= 4:
            effects.energy_events.append(
                EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=A4_BURST_ENERGY, reason=A4_NAME)
            )
            record_rule('a4', True, f'{A4_NAME}：夜魂迸发恢复 {A4_BURST_ENERGY} 点能量')
        return

    if not isinstance(event, ReactionEvent) or not _is_pyro_reaction(event):
        return

    # 突破四：当前场上处于槛中的角色触发火相关反应时恢复 5 点能量（12 秒限频）
    if member.character.ascension >= 4:
        active_id = request.party[request.active_index].character.id
        inputs = inputs_of(request)
        if (
            state.blessing
            and state.threshold is not None
            and event.source_id == active_id
            and state.a4_reaction_ready
            and (state.battle_managed or inputs.a4_reaction_ready)
        ):
            state.a4_reaction_ready = False
            state_event(effects, 'a4_icd', A4_REACTION_ICD_SECONDS)
            effects.energy_events.append(
                EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=A4_REACTION_ENERGY, reason=A4_NAME)
            )
            record_rule('a4', True, f'{A4_NAME}：场上角色触发火反应恢复 {A4_REACTION_ENERGY} 点能量')

    # 二命：施放流火剑后 12 秒内，队伍角色触发火相关反应恢复 14 点夜魂值，每次施放至多 2 次
    if cons_of(member) >= 2 and state.c2_active and state.c2_activations < C2_MAX_ACTIVATIONS:
        state.c2_activations += 1
        delta = generate_nightsoul(state, effects, C2_NIGHTSOUL_GAIN, level=state.skill_level)
        record_rule(
            'c2',
            True,
            f'{C2_NAME}：触发火反应恢复 {delta} 点夜魂值（{state.c2_activations}/{C2_MAX_ACTIVATIONS}）',
        )
