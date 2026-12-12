"""多莉：动作效果与规则。"""
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.action_log import emit_trace
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from .actions import (
    burst_connector,
    c2_jinni_toop,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2_hit_1,
    normal_attack_2_hit_2,
    normal_attack_3,
    plunge_collision,
    skill_after_sales,
    skill_shot,
)
from .definition import (
    A1_NAME,
    A4_ENERGY_CAP,
    A4_ENERGY_PER_100_ER,
    A4_NAME,
    BURST_NAME,
    C1_EXTRA_ROUNDS,
    C1_NAME,
    C2_NAME,
    C4_DURATION_SECONDS,
    C4_ENERGY_THRESHOLD,
    C4_ER_BONUS,
    C4_HEAL_BONUS_THRESHOLD,
    C4_INCOMING_HEAL_BONUS,
    C4_NAME,
    C6_HEAL_HP_PERCENT,
    C6_INFUSION_DURATION_SECONDS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_AFTER_SALES_COUNT,
    SKILL_NAME,
)
from .models import DoriInputs, DoriState

BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2_hit_1, normal_attack_2_hit_2),
    "normal_attack_3": (normal_attack_3,),
    "charged_attack": (charged_attack,),
    "charged_attack_final": (charged_attack_final,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}

INFUSION_DAMAGE_TYPES = frozenset({"normal", "charged", "plunge"})
BURST_HEAL_NAME = f"{BURST_NAME} · 持续治疗"
C6_HEAL_NAME = f"{C6_NAME} · 普攻治疗"

A1_REACTIONS = frozenset({
    Reaction.ELECTRO_CHARGED,
    Reaction.LUNAR_CHARGED,
    Reaction.SUPERCONDUCT,
    Reaction.STELLAR_CONDUCT,
    Reaction.OVERLOADED,
    Reaction.QUICKEN,
    Reaction.AGGRAVATE,
    Reaction.HYPERBLOOM,
})


def record_rule(rule: str, triggered: bool, reason: str, **details):
    emit_trace("character_rule", str(CHARACTER_ID), mechanism_id=f"character:dori.{rule}", triggered=triggered, reason=reason, **details)


def owner_member(request: ActionRequest):
    for idx, member in enumerate(request.party):
        if member.character.id == CHARACTER_ID:
            return idx, member
    return None, None


def state_of(request: ActionRequest) -> DoriState:
    existing = request.character_states.get(CHARACTER_ID)
    return existing if isinstance(existing, DoriState) else DoriState()


def inputs_of(request: ActionRequest) -> DoriInputs:
    supplied = request.character_inputs.get(CHARACTER_ID)
    return supplied if isinstance(supplied, DoriInputs) else DoriInputs()


def is_a1_reaction(event: ReactionEvent) -> bool:
    if event.ongoing:
        return False
    if event.reaction in A1_REACTIONS:
        return True
    if event.reaction in (Reaction.SWIRL, Reaction.CRYSTALLIZE):
        return Element.ELECTRO in event.elements
    return False


def expire_in_place(state: DoriState | None, key: str) -> bool:
    if state is None:
        return False
    if key == "dori.c6_infusion":
        state.c6_infusion = False
        return True
    if key == "dori.jinni":
        state.jinni_active = False
        return True
    return False


def a4_energy_amount(energy_recharge: float) -> float:
    return min(A4_ENERGY_CAP, max(0.0, energy_recharge) * A4_ENERGY_PER_100_ER)


def a4_energy_event(energy_recharge: float) -> EnergyEvent:
    return EnergyEvent(
        kind="direct_energy",
        source_id=CHARACTER_ID,
        target_id=CHARACTER_ID,
        amount=a4_energy_amount(energy_recharge),
        reason=f"{A4_NAME}：元素能量恢复",
    )


def burst_healing_effect(level: int) -> HealingEffect:
    percent = DEFINITION.named_parameter("burst_heal_percent", level) * 100.0
    flat = DEFINITION.named_parameter("burst_heal_flat", level)
    return HealingEffect(
        target="active",
        healing=Healing(
            name=BURST_HEAL_NAME,
            scaling_stat="hp",
            multiplier=percent,
            flat=flat,
        ),
    )


def burst_energy_event(target_id: int, level: int) -> EnergyEvent:
    amount = DEFINITION.named_parameter("burst_energy_regen", level)
    return EnergyEvent(
        kind="direct_energy",
        source_id=CHARACTER_ID,
        target_id=target_id,
        amount=amount,
        reason=f"{BURST_NAME}：元素能量恢复",
    )


def c4_heal_effect(target_index: int) -> AppliedEffect:
    return AppliedEffect(
        source_id=CHARACTER_ID,
        effect_id="dori.c4_heal",
        target="member",
        target_index=target_index,
        duration=C4_DURATION_SECONDS,
        buff=Buff(
            name=f"{C4_NAME} · 受治疗加成",
            incoming_healing_bonus=C4_INCOMING_HEAL_BONUS,
        ),
    )


def c4_er_effect(target_index: int) -> AppliedEffect:
    return AppliedEffect(
        source_id=CHARACTER_ID,
        effect_id="dori.c4_er",
        target="member",
        target_index=target_index,
        duration=C4_DURATION_SECONDS,
        buff=Buff(
            name=f"{C4_NAME} · 元素充能效率",
            energy_recharge=C4_ER_BONUS,
        ),
    )


def c6_healing_effect() -> HealingEffect:
    return HealingEffect(
        target="party",
        healing=Healing(
            name=C6_HEAL_NAME,
            scaling_stat="hp",
            multiplier=C6_HEAL_HP_PERCENT,
        ),
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    caster = request.party[request.caster_index]
    cons = constellation_level(caster.character, caster.constellation)
    state = state_of(request)
    inputs = inputs_of(request)

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        damages = [factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        return ActionEffects(damages=damages)

    if key == "skill":
        level = DEFINITION.action_level(request, "combat2")
        damages = [skill_shot(level=level, level_mode="final")]
        new_state = state_of(request)
        if CHARACTER_ID not in request.character_states:
            request.character_states[CHARACTER_ID] = new_state
        state_events: list[StateEvent] = []
        energy_events: list[EnergyEvent] = []

        # 显式接口下可通过 inputs.after_sales_hits 直接计算售后服务弹；按帧战斗由适配器定时触发
        if not new_state.battle_managed:
            max_rounds = SKILL_AFTER_SALES_COUNT + (C1_EXTRA_ROUNDS if cons >= 1 else 0)
            rounds = min(max(0, inputs.after_sales_hits), max_rounds)
            for _ in range(rounds):
                damages.append(skill_after_sales(level=level, level_mode="final"))
            if cons >= 1 and rounds > SKILL_AFTER_SALES_COUNT:
                record_rule("c1", True, f"{C1_NAME}：额外售后服务弹", rounds=rounds)
            if inputs.trigger_a4 and caster.character.ascension >= 4:
                er = resolve_member_stats(request, request.caster_index)["energy_recharge"]
                energy_events.append(a4_energy_event(er))
                record_rule("a4", True, f"{A4_NAME}：战技命中恢复能量", energy_recharge=er)

        if cons >= 6:
            new_state.c6_infusion = True
            state_events.append(
                StateEvent(
                    source_id=CHARACTER_ID,
                    key="dori.c6_infusion",
                    operation="activate",
                    duration=C6_INFUSION_DURATION_SECONDS,
                )
            )
            record_rule("c6", True, f"{C6_NAME}：获得雷元素附魔")

        return ActionEffects(
            damages=damages,
            state_events=state_events,
            energy_events=energy_events,
        )

    if key == "after_sales_round":
        level = DEFINITION.action_level(request, "combat2")
        return ActionEffects(damages=[skill_after_sales(level=level, level_mode="final")])

    if key == "burst":
        level = DEFINITION.action_level(request, "combat3")
        new_state = state_of(request)
        if CHARACTER_ID not in request.character_states:
            request.character_states[CHARACTER_ID] = new_state
        healings: list[HealingEffect] = []
        energy_events: list[EnergyEvent] = []
        state_events: list[StateEvent] = []

        if not new_state.battle_managed:
            new_state.jinni_active = True
            duration = DEFINITION.named_parameter("burst_duration", level)
            state_events.append(
                StateEvent(
                    source_id=CHARACTER_ID,
                    key="dori.jinni",
                    operation="activate",
                    duration=duration,
                )
            )
            healings.append(burst_healing_effect(level))
            active_id = request.party[request.active_index].character.id
            energy_events.append(burst_energy_event(active_id, level))
            record_rule("burst_jinni", True, f"{BURST_NAME}：召唤灯中幽精")

        return ActionEffects(
            healings=healings,
            energy_events=energy_events,
            state_events=state_events,
        )

    if key == "jinni_connector":
        level = DEFINITION.action_level(request, "combat3")
        return ActionEffects(damages=[burst_connector(level=level, level_mode="final")])

    if key == "c2_jinni_toop":
        if cons < 2:
            raise ValueError(f"{C2_NAME} 需要 2 命")
        return ActionEffects(damages=[c2_jinni_toop()])

    raise ValueError(f"Unsupported dori action: {key}")
