"""坎蒂丝：动作效果与规则。"""
import math

from enka.enums.gi import Element

from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import (
    burst_initial, charged_attack, high_plunge, low_plunge, normal_attack_1, normal_attack_2, normal_attack_3_hit_1,
    normal_attack_3_hit_2, normal_attack_4, overflow, plunge_collision, skill_charged, skill_tap, wave,
)
from .definition import (
    A1_NAME, A4_BONUS_PER_1000_HP, A4_NAME, BURST_NAME, C1_EXTRA_SECONDS, C1_NAME, C2_DURATION, C2_HP_PERCENT, C2_NAME,
    C6_NAME, CHARACTER_ID as ID, CROWN_NAME, DEFINITION, INFUSION_DAMAGE_TYPES, MELEE_WEAPONS, PERFECT_WINDUP_FRAMES,
    SKILL_HOLD_HITMARK, SKILL_NAME,
)
from .models import CandaceInputs, CandaceState

SOURCE = "character:candace"
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3_hit_1, normal_attack_3_hit_2),
    "normal_attack_4": (normal_attack_4,),
    "charged_attack": (charged_attack,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}
# 基础伤害在出手时按生命值上限算好的攻击。
CAST_HP_COMPONENTS = frozenset(("skill_tap", "skill_charged", "burst_initial", "wave", "overflow"))


def record_rule(rule: str, triggered: bool, reason: str, **details) -> None:
    emit_trace("character_rule", SOURCE, mechanism_id=f"{SOURCE}.{rule}", triggered=triggered, reason=reason, **details)


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> CandaceState:
    existing = request.character_states.get(ID)
    if not isinstance(existing, CandaceState):
        existing = request.character_states[ID] = CandaceState()
    return existing


def initialize_state(request: ActionRequest) -> None:
    if owner(request)[1] is not None:
        state_of(request)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def perfect_hold(params) -> bool:
    """``skill_hold[perfect=1]``：长按期间受到攻击（突破一）。"""
    value = params.get("perfect", 0)
    if value not in (0, 1):
        raise ValueError(f"candace.skill_hold perfect must be 0 or 1, got {value}")
    return value == 1


def crown_duration(level: int, constellation: int) -> float:
    """赤冕祝祷持续时间（秒）：本地 9 秒，一命 +3 秒。"""
    return DEFINITION.named_parameter("burst_duration", level) + (C1_EXTRA_SECONDS if constellation >= 1 else 0)


def shield_event(request: ActionRequest, level: int, frames: int) -> ShieldEvent:
    hp = resolve_member_stats(request, request.caster_index)["hp"]
    absorption = DEFINITION.named_parameter("shield_hp_ratio", level) * hp + DEFINITION.named_parameter("shield_flat", level)
    return ShieldEvent(source_id=ID, target_id=ID, protects="target", key="candace.skill", element="hydro",
                       absorption=absorption, duration=frames / 60)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]])
    if key == "skill":
        level = DEFINITION.action_level(request, "combat2")
        return ActionEffects(damages=[skill_tap(level=level, level_mode="final")])
    if key == "skill_hold":
        perfect = perfect_hold(request.action.params)
        if perfect and member.character.ascension < 1:
            raise ValueError(f"{A1_NAME} 需要突破等级 1")
        if perfect:
            record_rule("a1", True, f"{A1_NAME}：长按期间受到攻击，立即完成蓄力")
        level = DEFINITION.action_level(request, "combat2")
        frames = SKILL_HOLD_HITMARK - (PERFECT_WINDUP_FRAMES if perfect else 0)
        return ActionEffects(damages=[skill_charged(level=level, level_mode="final")],
                             emitted_events=[shield_event(request, level, frames)])
    if key == "burst":
        level = DEFINITION.action_level(request, "combat3")
        state = state_of(request)
        events = []
        if not state.battle_managed:  # 按帧战斗在命中帧由适配器开启
            state.crown_active, state.crown_level = True, level
            duration = crown_duration(level, cons_of(member))
            events.append(StateEvent(source_id=ID, key="candace.crown", operation="refresh", duration=duration))
            record_rule("crown_infusion", True, f"施放{BURST_NAME}，赋予{CROWN_NAME}", duration=duration)
        return ActionEffects(damages=[burst_initial(level=level, level_mode="final")], state_events=events)
    if key == "wave":
        level = DEFINITION.action_level(request, "combat3")
        return ActionEffects(damages=[wave(level=level, level_mode="final")])
    if key == "overflow":
        if cons_of(member) < 6:
            raise ValueError(f"{C6_NAME} 需要 6 命")
        return ActionEffects(damages=[overflow()])
    raise ValueError(f"Unsupported candace action: {key}")


def is_infused(request: ActionRequest, state: CandaceState, member) -> bool:
    if state.battle_managed:
        return member.character.id in state.infused_members
    return state.crown_active and request.party[request.active_index].character.id == member.character.id


def apply_cast_hp(request: ActionRequest, resolution) -> None:
    """基础伤害按出手时的生命值上限计算；增伤、暴击仍在命中时读取。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in CAST_HP_COMPONENTS:
        return
    inputs = request.character_inputs.get(ID)
    cast_hp = inputs.cast_hp if isinstance(inputs, CandaceInputs) else None
    if cast_hp is None:
        return
    ratio = cast_hp / resolve_member_stats(request, request.caster_index)["hp"]
    if math.isclose(ratio, 1):
        return
    resolution.talent_multiplier *= ratio
    resolution.modifier_usages.append(BuffUsage(
        name="出手时的生命值上限", recipient_id=ID, values={"talent_multiplier": ratio}, category="modifier",
        origin=BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.cast_hp", owner_id=ID)))
    record_rule("cast_hp", True, "基础伤害按出手时的生命值上限计算", cast_hp=cast_hp)


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    index, member = owner(request)
    if member is None:
        return
    attacker = request.party[request.caster_index]
    if attacker.character.id == ID:
        apply_cast_hp(request, resolution)
    state = state_of(request)
    skill = resolution.skill
    if skill.reaction_damage is not None:
        return
    if (skill.element == Element.NONE and skill.damage_type in INFUSION_DAMAGE_TYPES
            and skill.source is not None and skill.source.character_id == attacker.character.id
            and is_infused(request, state, attacker)
            and read_character_weapon_type(attacker.character.id, name=attacker.character.name) in MELEE_WEAPONS):
        resolution.skill = skill.model_copy(update={"element": Element.HYDRO})
        record_rule("crown_infusion", True, f"{CROWN_NAME}：近战角色获得水元素附魔", target=attacker.character.id)
    if state.crown_active and skill.damage_type == "normal":
        # gcsim 只看爆发是否存在，不要求攻击者仍在场（如法器角色切下场后才命中的普攻）。
        # 全元素增伤只对元素伤害生效，后续其他角色的附魔转换同样计入。
        bonus = DEFINITION.named_parameter("crown_damage_bonus", state.crown_level) * 100
        resolution.buffs.append(_buff("crown_bonus", name=CROWN_NAME, all_elemental_damage_bonus=bonus))
        if member.character.ascension >= 4:
            hp = resolve_member_stats(request, index)["hp"]
            resolution.buffs.append(_buff("a4", name=A4_NAME, all_elemental_damage_bonus=A4_BONUS_PER_1000_HP * hp / 1000))


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """二命：战技命中后生命值上限 +20%，持续 15 秒。"""
    source = resolution.skill.source
    if not context.hit or source is None or source.character_id != ID or source.key not in ("skill_tap", "skill_charged"):
        return
    member = request.party[request.caster_index]
    if cons_of(member) < 2:
        return
    effects.applied_effects.append(AppliedEffect(
        source_id=ID, effect_id="candace.c2", target="member", target_index=request.caster_index,
        duration=C2_DURATION,
        origin=BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.c2", owner_id=ID),
        buff=_buff("c2", name=C2_NAME, hp_percent=C2_HP_PERCENT)))
    record_rule("c2", True, f"{C2_NAME}：{SKILL_NAME}命中，生命值上限提升")


def expire_candace(request: ActionRequest) -> ActionRequest:
    """显式接口：结束赤冕祝祷并返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, "crown")
    return request


def expire_in_place(request: ActionRequest, key: str) -> bool:
    state = request.character_states.get(ID)
    if key != "crown" or not isinstance(state, CandaceState):
        return False
    state.crown_active = False
    state.infused_members.clear()
    return True
