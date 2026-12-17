"""米卡的时间相关特例：灵风普攻攻速加成、鹰翎普攻命中治疗与四命回能、状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import C4_ENERGY, C4_NAME, CHARACTER_ID, DEFINITION, EAGLEPLUME_NAME
from .mechanics import (
    EXPIRY_KEYS,
    eagleplume_heal_effect,
    eagleplume_heal_icd_frames,
    expire_in_place,
    record_rule,
)

ID = CHARACTER_ID


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def party_attack_speed(ctx, actor) -> float:
        state = ctx.state
        if state is None or not state.soulwind_active or actor != ctx.active_id:
            return 0.0
        return DEFINITION.named_parameter("skill_atk_spd", state.skill_level)

    def observe_hit(ctx, execution, skill) -> None:
        state = ctx.state
        if (state is None or not state.eagleplume_active
                or skill.damage_type != "normal" or execution.actor != ctx.active_id):
            return
        gate_key = f"eagleplume_icd.{execution.actor}"
        if not ctx.ready(gate_key):
            return
        icd_frames = eagleplume_heal_icd_frames(state, ctx.member)
        ctx.gate(gate_key, icd_frames, inclusive=True)
        attacker_idx = next((i for i, m in enumerate(ctx.world.party) if m.character.id == execution.actor), None)
        if attacker_idx is None:
            return
        healings = [eagleplume_heal_effect(state.eagleplume_level, attacker_idx)]
        energy_events: list[EnergyEvent] = []
        if _cons(ctx) >= 4 and state.c4_remaining > 0:
            state.c4_remaining -= 1
            energy_events.append(EnergyEvent(
                kind="direct_energy", source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
            ))
            record_rule("c4", True, "四命：鹰翎治疗恢复元素能量",
                        energy=C4_ENERGY, remaining=state.c4_remaining)
        ctx.run_effects(ActionEffects(healings=healings, energy_events=energy_events), EAGLEPLUME_NAME)
        record_rule("eagleplume_heal", True, "鹰翎：普攻命中恢复场上角色生命值", target_id=execution.actor)

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix("mika.")
        if not key.startswith("mika.") or (name not in EXPIRY_KEYS and not name.startswith("eagleplume_icd.")):
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        initialize=initialize,
        party_attack_speed=party_attack_speed,
        observe_hit=observe_hit,
        expire_state=expire_state,
    )
