"""赛索斯：动作效果与规则。"""
from enka.enums.gi import Element

from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    aimed_shot, charged_attack_1, high_plunge, low_plunge, normal_attack_1, normal_attack_2_hit_1,
    normal_attack_2_hit_2, normal_attack_3, plunge_collision, shadowpiercing_shot, skill_hit,
)
from .definition import (
    A1_LEVEL_1_RATIO, A1_MAX_ENERGY, A1_NAME, A4_DURATION, A4_INTERVAL, A4_MASTERY_RATIO, A4_MAX_HITS, A4_NAME,
    AIMED_KEYS, C1_CRIT_RATE, C1_NAME, C2_DURATION, C2_ELECTRO_BONUS, C2_MAX_STACKS, C2_NAME,
    C6_INTERVAL, C6_NAME, CHARACTER_ID as ID, DEFINITION, DUSK_BOLT_NAME, HOT_SAND_NAME, NORMAL_HITS, SHADOW_NAME,
    SKILL_NAME, STATE_NAME,
)
from .models import SethosState

SOURCE = "character:sethos"
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2_hit_1, normal_attack_2_hit_2),
    "normal_attack_3": (normal_attack_3,),
    "aimed_shot": (aimed_shot,),
    "charged_attack_1": (charged_attack_1,),
    "charged_attack": (shadowpiercing_shot,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}
# 超绽放由命中草原核触发；雷元素攻击不会触发扩散，故不列出。
REFUND_REACTIONS = frozenset((
    Reaction.ELECTRO_CHARGED, Reaction.LUNAR_CHARGED, Reaction.SUPERCONDUCT, Reaction.STELLAR_CONDUCT,
    Reaction.OVERLOADED, Reaction.QUICKEN, Reaction.AGGRAVATE, Reaction.HYPERBLOOM,
))


def record_rule(rule: str, triggered: bool, reason: str, **details) -> None:
    emit_trace("character_rule", SOURCE, mechanism_id=f"{SOURCE}.{rule}", triggered=triggered, reason=reason, **details)


def owner_of(request: ActionRequest):
    return next((m for m in request.party if m.character.id == ID), None)


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> SethosState:
    existing = request.character_states.get(ID)
    if not isinstance(existing, SethosState):
        existing = request.character_states[ID] = SethosState()
    return existing


def initialize_state(request: ActionRequest) -> None:
    if owner_of(request) is not None:
        state_of(request)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def _timed(effects: ActionEffects, key: str, duration: float) -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f"sethos.{key}", operation="refresh", duration=duration))


def _energy(effects: ActionEffects, kind: str, amount: float, reason: str) -> None:
    effects.energy_events.append(EnergyEvent(kind=kind, source_id=ID, target_id=ID, amount=amount, reason=reason))


def counted_energy(request: ActionRequest) -> float:
    """突破一计入的能量（至多 20 点）；能量未知时为 0。"""
    member, equipment = owner_of(request), request.equipment_states.get(ID)
    if member.character.ascension < 1 or equipment is None or equipment.energy is None:
        return 0.0
    return min(equipment.energy, A1_MAX_ENERGY)


def add_c2_stack(request: ActionRequest, effects: ActionEffects, name: str) -> None:
    if cons_of(owner_of(request)) < 2:
        return
    setattr(state_of(request), name, True)
    _timed(effects, name, C2_DURATION)
    record_rule("c2", True, f"{C2_NAME}：雷元素伤害加成提升", stack=name)


def consume_energy(request: ActionRequest, effects: ActionEffects, key: str, counted: float) -> None:
    """突破一：出手时消耗计入的能量。没有能量可消耗时不视为「消耗元素能量」（gcsim 仍给二命层数）。"""
    amount = counted * {"charged_attack": 1.0, "charged_attack_1": A1_LEVEL_1_RATIO}.get(key, 0.0)
    if amount <= 0:
        return
    _energy(effects, "energy_drain", amount, A1_NAME)
    record_rule("a1", True, f"{A1_NAME}：消耗计入的元素能量", amount=amount)
    add_c2_stack(request, effects, "c2_consume")


def build_effects(request: ActionRequest) -> ActionEffects:
    key, state, effects = request.action.key, state_of(request), ActionEffects()
    if key in AIMED_KEYS and state.burst_active:
        raise ValueError(f"{STATE_NAME}期间赛索斯无法进行瞄准射击")
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        effects.damages = [factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        if key == "charged_attack" and not state.battle_managed:  # 按帧战斗由适配器在出手帧消耗
            consume_energy(request, effects, key, counted_energy(request))
    elif key == "skill":
        effects.damages = [skill_hit(level=DEFINITION.action_level(request, "combat2"), level_mode="final")]
        state.skill_refund_ready = True
    elif key == "burst":
        state.burst_active, state.burst_level = True, DEFINITION.action_level(request, "combat3")
        _timed(effects, "burst", DEFINITION.named_parameter("burst_duration", state.burst_level))
        add_c2_stack(request, effects, "c2_burst")
    else:
        raise ValueError(f"Unsupported sethos action: {key}")
    return effects


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """二命：三种条件各 15% 雷元素伤害加成，至多 2 层。"""
    state, member = request.character_states.get(ID), request.party[index]
    if member.character.id != ID or not isinstance(state, SethosState) or cons_of(member) < 2:
        return []
    stacks = min(C2_MAX_STACKS, state.c2_consume + state.c2_regain + state.c2_burst)
    if not stacks:
        return []
    return [_buff("c2", name=C2_NAME, elemental_damage_bonus={Element.ELECTRO: C2_ELECTRO_BONUS * stacks})]


def _add_mastery_damage(request, resolution, rule, name, ratio) -> None:
    addition = ratio * resolve_member_stats(request, request.caster_index)["elemental_mastery"]
    if not addition:
        return
    resolution.additive_base_damage += addition
    resolution.modifier_usages.append(BuffUsage(
        name=name, origin=BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.{rule}", owner_id=ID), recipient_id=ID,
        values={"additive_base_damage": addition}, category="modifier"))
    record_rule(rule, True, f"{name}：提升基础伤害", additive_base_damage=addition)


def _own_key(request: ActionRequest, skill) -> str | None:
    if skill.source is None or skill.source.character_id != ID or request.party[request.caster_index].character.id != ID:
        return None
    return skill.source.key


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    key = _own_key(request, resolution.skill)
    state, inputs = state_of(request) if key else None, context.character_inputs.get(ID)
    if key in NORMAL_HITS:
        sampled = getattr(inputs, "dusk_bolt", None)
        if not (state.burst_active if sampled is None else sampled):
            return
        resolution.skill = resolution.skill.model_copy(update={
            "element": Element.ELECTRO, "damage_type": "charged",
            "name": f"{resolution.skill.name}（{DUSK_BOLT_NAME}）"})
        _add_mastery_damage(request, resolution, "dusk_bolt", DUSK_BOLT_NAME,
                            DEFINITION.named_parameter("dusk_bolt_mastery", state.burst_level))
    elif key == "shadowpiercing_shot":
        member = request.party[request.caster_index]
        _add_mastery_damage(request, resolution, "shadowpiercing_shot", SHADOW_NAME,
                            DEFINITION.named_parameter("shadowpiercing_mastery", resolution.skill.source.level))
        sampled = getattr(inputs, "hot_sand", None)
        if member.character.ascension >= 4 and (state.hot_sand if sampled is None else sampled):
            _add_mastery_damage(request, resolution, "a4", HOT_SAND_NAME, A4_MASTERY_RATIO)
        if cons_of(member) >= 1:
            resolution.buffs.append(_buff("c1", name=C1_NAME, crit_rate=C1_CRIT_RATE))


def shadow_hit(request: ActionRequest, effects: ActionEffects, counted: float) -> None:
    """贯影箭命中：突破四计次与计时、六命返还能量。"""
    state, member = state_of(request), owner_of(request)
    if member.character.ascension >= 4 and state.hot_sand:
        if state.hot_sand_hits == 0:
            _timed(effects, "a4", A4_DURATION)
            _timed(effects, "a4_ready", A4_INTERVAL)
        state.hot_sand_hits += 1
        if state.hot_sand_hits >= A4_MAX_HITS:
            state.hot_sand = False
        record_rule("a4", True, f"{A4_NAME}：贯影箭命中", hits=state.hot_sand_hits)
    if cons_of(member) >= 6 and state.c6_ready and counted > 0:
        state.c6_ready = False
        _timed(effects, "c6_ready", C6_INTERVAL)
        _energy(effects, "direct_energy", counted, C6_NAME)
        record_rule("c6", True, f"{C6_NAME}：返还消耗的元素能量", amount=counted)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    key = _own_key(request, resolution.skill)
    if not context.hit or key is None:
        return
    inputs = context.character_inputs.get(ID)
    if key == "shadowpiercing_shot":
        sampled = getattr(inputs, "counted_energy", None)
        shadow_hit(request, effects, counted_energy(request) if sampled is None else sampled)
    elif key == "charged_attack_1" and not state_of(request).battle_managed:
        consume_energy(request, effects, key, counted_energy(request))


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """战技触发雷元素相关反应时恢复能量，每次施放至多一次。"""
    state = request.character_states.get(ID)
    if (not isinstance(event, ReactionEvent) or event.source_id != ID or event.damage_type != "skill"
            or event.reaction not in REFUND_REACTIONS or not isinstance(state, SethosState)
            or not state.skill_refund_ready):
        return
    state.skill_refund_ready = False
    _energy(effects, "direct_energy", DEFINITION.named_parameter("skill_energy", 1), SKILL_NAME)
    record_rule("skill_energy", True, f"{SKILL_NAME}：触发{event.reaction.value}，恢复元素能量")
    add_c2_stack(request, effects, "c2_regain")


EXPIRY_KEYS = frozenset(("burst", "a4", "a4_ready", "c2_consume", "c2_regain", "c2_burst", "c6_ready"))


def expire_sethos(request: ActionRequest, key: str = "burst") -> ActionRequest:
    """显式接口：结束计时状态（``a4_ready`` / ``c6_ready`` 为重新可用）并返回新请求。"""
    if key not in EXPIRY_KEYS:
        raise ValueError(f"Unsupported sethos expiry key: {key}")
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if key == "burst":
        state.burst_active = False
    elif key == "a4":
        state.hot_sand = False
    elif key == "a4_ready":
        state.hot_sand, state.hot_sand_hits = True, 0
    elif key == "c6_ready":
        state.c6_ready = True
    else:
        setattr(state, key, False)
