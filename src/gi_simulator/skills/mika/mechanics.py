"""米卡：星霜的流旋、苍翎的颂愿、侦明叠层、治疗与命座规则；不推进时钟、不抽随机数。"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.skill import Skill, SkillSource
from .actions import (
    cast_eagleplume_heal,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4_hit_1,
    normal_attack_4_hit_2,
    normal_attack_5,
    plunge_collision,
    skill_flowfrost_arrow,
    skill_rimestar_flare,
    skill_rimestar_shard,
)
from .definition import (
    A1_BASE_MAX_STACKS,
    A1_PHYSICAL_BONUS_PER_STACK,
    A4_EXTRA_MAX_STACKS,
    BURST_NAME,
    C4_ENERGY,
    C4_MAX_PROCS,
    C4_NAME,
    C6_EXTRA_MAX_STACKS,
    C6_NAME,
    C6_PHYSICAL_CRIT_DAMAGE,
    CHARACTER_ID,
    DEFINITION,
    DETECTOR_NAME,
    EAGLEPLUME_NAME,
    SKILL_NAME,
)
from .models import MikaInputs, MikaState

ID = CHARACTER_ID
SOURCE = "character:mika"
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
    "normal_attack_4": (normal_attack_4_hit_1, normal_attack_4_hit_2),
    "normal_attack_5": (normal_attack_5,),
    "charged_attack": (charged_attack,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}
EXPIRY_KEYS = ("soulwind", "eagleplume")


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request) -> MikaState | None:
    return request.character_states.get(ID)


def inputs_of(request) -> MikaInputs | None:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, MikaInputs) else None


def is_caster(request) -> bool:
    return request.party[request.caster_index].character.id == ID


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace("character_mechanism", SOURCE, message, mechanism_id=f"{SOURCE}.{key}",
               status="triggered" if applied else "skipped", owner_id=ID, **details)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def max_detector_stacks(member) -> int:
    if member.character.ascension < 1:
        return 0
    cap = A1_BASE_MAX_STACKS
    if member.character.ascension >= 4:
        cap += A4_EXTRA_MAX_STACKS
    if cons_of(member) >= 6:
        cap += C6_EXTRA_MAX_STACKS
    return cap


def add_detector_stacks(state: MikaState, member, count: int = 1) -> int:
    cap = max_detector_stacks(member)
    if cap <= 0 or count <= 0:
        return 0
    before = state.detector_stacks
    state.detector_stacks = min(cap, state.detector_stacks + count)
    return state.detector_stacks - before


def eagleplume_heal_icd_frames(state: MikaState, member) -> int:
    base = round(DEFINITION.named_parameter("eagleplume_interval", state.eagleplume_level) * 60)
    if cons_of(member) >= 1 and state.soulwind_active:
        atk_spd = DEFINITION.named_parameter("skill_atk_spd", state.skill_level)
        return int(base * (1.0 - atk_spd))
    return base


def eagleplume_heal_effect(level: int, target_index: int | None = None) -> HealingEffect:
    pct = DEFINITION.named_parameter("eagleplume_heal_percent", level) * 100
    flat = DEFINITION.named_parameter("eagleplume_heal_flat", level)
    target = "member" if target_index is not None else "active"
    return HealingEffect(
        target=target,
        target_index=target_index,
        healing=Healing(name=EAGLEPLUME_NAME, scaling_stat=ScalingStat.HP, multiplier=pct, flat=flat),
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, MikaState())


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """侦明（物理伤害加成）与六命（物理暴击伤害加成），仅对处于灵风状态下的当前场上角色生效。只读查询。"""
    _, member = owner(request)
    state = state_of(request)
    if (member is None or state is None or not state.soulwind_active
            or index != request.active_index):
        return []
    result: list[Buff] = []
    if state.detector_stacks > 0 and member.character.ascension >= 1:
        result.append(_buff(
            "a1",
            name=DETECTOR_NAME,
            elemental_damage_bonus={Element.NONE: A1_PHYSICAL_BONUS_PER_STACK * state.detector_stacks},
        ))
    if cons_of(member) >= 6:
        result.append(_buff(
            "c6",
            name=C6_NAME,
            elemental_crit_damage={Element.NONE: C6_PHYSICAL_CRIT_DAMAGE},
        ))
    return result


def cast_skill(request: ActionRequest, *, hold: bool = False) -> ActionEffects:
    """星霜的流旋：点按发射霜流矢 / 长按发射冰星信标与破片，重置并刷新灵风状态。"""
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, MikaState())
    state.soulwind_active = True
    state.skill_level = level
    state.detector_stacks = 0
    state.a4_triggered = False
    duration = DEFINITION.named_parameter("skill_duration", level)

    inputs = inputs_of(request)
    if hold:
        damages = [skill_rimestar_flare(level=level, level_mode="final")]
        shard_count = inputs.rimestar_shard_count if inputs is not None else 0
        for _ in range(shard_count):
            damages.append(skill_rimestar_shard(level=level, level_mode="final"))
    else:
        damages = [skill_flowfrost_arrow(level=level, level_mode="final")]

    record_rule("skill", True, f"施放{SKILL_NAME}（{'长按' if hold else '点按'}）",
                level=level, hold=hold, duration=duration)
    return ActionEffects(
        damages=damages,
        state_events=[StateEvent(source_id=ID, key="mika.soulwind", operation="refresh", duration=duration)],
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    """苍翎的颂愿：治疗全队并施加持续 15 秒的鹰翎状态。"""
    level = DEFINITION.action_level(request, "combat3")
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = request.character_states.setdefault(ID, MikaState())
    state.eagleplume_active = True
    state.eagleplume_level = level
    state.c4_remaining = C4_MAX_PROCS if cons >= 4 else 0
    duration = DEFINITION.named_parameter("eagleplume_duration", level)

    healing = HealingEffect(
        target="party",
        healing=Healing(
            name=BURST_NAME,
            scaling_stat=ScalingStat.HP,
            multiplier=DEFINITION.named_parameter("burst_heal_percent", level) * 100,
            flat=DEFINITION.named_parameter("burst_heal_flat", level),
        ),
    )
    record_rule("burst", True, f"施放{BURST_NAME}并开启{EAGLEPLUME_NAME}", level=level, duration=duration)
    return ActionEffects(
        healings=[healing],
        state_events=[StateEvent(source_id=ID, key="mika.eagleplume", operation="refresh", duration=duration)],
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]])
    if key == "skill":
        return cast_skill(request, hold=False)
    if key == "skill_hold":
        return cast_skill(request, hold=True)
    if key == "burst":
        return cast_burst(request)
    if key == "eagleplume_heal":
        state = state_of(request)
        level = state.eagleplume_level if state is not None else DEFINITION.action_level(request, "combat3")
        _, member = owner(request)
        energy_events: list[EnergyEvent] = []
        if state is not None and member is not None and cons_of(member) >= 4 and state.c4_remaining > 0:
            state.c4_remaining -= 1
            energy_events.append(EnergyEvent(
                kind="direct_energy", source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
            ))
        return ActionEffects(healings=[eagleplume_heal_effect(level)], energy_events=energy_events)
    raise ValueError(f"Unsupported mika action: {key}")


def on_hit_effects(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """战技命中时触发二命（首段/信标叠层）与突破一（多目标霜流矢/冰星破片叠层）。"""
    state = state_of(request)
    _, member = owner(request)
    skill = resolution.skill
    if (state is None or member is None or not state.soulwind_active or not is_caster(request)
            or not context.hit or skill.source is None or skill.source.character_id != ID):
        return
    if member.character.ascension < 1:
        return
    comp_key = skill.source.key
    cons = cons_of(member)
    if comp_key == "skill_flowfrost_arrow":
        if cons >= 2:
            gained = add_detector_stacks(state, member, 1)
            if gained:
                record_rule("c2", True, "二命：霜流矢首次命中产生 1 层侦明", stacks=state.detector_stacks)
        inputs = inputs_of(request)
        if inputs is not None and inputs.extra_enemies_hit > 0:
            gained = add_detector_stacks(state, member, inputs.extra_enemies_hit)
            if gained:
                record_rule("a1", True, "突破一：霜流矢额外命中敌人产生侦明",
                            extra=inputs.extra_enemies_hit, stacks=state.detector_stacks)
    elif comp_key == "skill_rimestar_flare":
        if cons >= 2:
            gained = add_detector_stacks(state, member, 1)
            if gained:
                record_rule("c2", True, "二命：冰星信标命中产生 1 层侦明", stacks=state.detector_stacks)
    elif comp_key == "skill_rimestar_shard":
        gained = add_detector_stacks(state, member, 1)
        if gained:
            record_rule("a1", True, "突破一：冰星破片命中产生 1 层侦明", stacks=state.detector_stacks)


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """突破四（鹰翎+灵风期间暴击叠侦明）与显式模式鹰翎普攻治疗。"""
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None:
        return

    if (state.soulwind_active and state.eagleplume_active and not state.a4_triggered
            and member.character.ascension >= 4 and member.character.ascension >= 1
            and event.critical and event.source_id == event.active_id):
        gained = add_detector_stacks(state, member, 1)
        state.a4_triggered = True
        record_rule("a4", True, "突破四：鹰翎与灵风期间暴击产生 1 层侦明",
                    gained=gained, stacks=state.detector_stacks)

    if (not state.battle_managed and state.eagleplume_active
            and event.skill.damage_type == "normal" and event.source_id == event.active_id):
        if event.source_id not in state.eagleplume_icd_targets:
            state.eagleplume_icd_targets.add(event.source_id)
            icd = eagleplume_heal_icd_frames(state, member) / 60.0
            effects.state_events.append(StateEvent(
                source_id=ID, key=f"mika.eagleplume_icd.{event.source_id}", operation="refresh", duration=icd,
            ))
            effects.followups.append(FollowupAction(
                source_id=ID,
                skill=Skill(
                    name=EAGLEPLUME_NAME,
                    multiplier=0,
                    element="cryo",
                    source=SkillSource(
                        character_id=ID, character_key="mika", key="eagleplume_heal", level=state.eagleplume_level,
                    ),
                ),
                reason=EAGLEPLUME_NAME,
                phase="after_hit",
            ))


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == "soulwind":
        if state.soulwind_active:
            state.soulwind_active = False
            state.detector_stacks = 0
            state.a4_triggered = False
            record_rule("skill", True, "灵风状态结束")
    elif key == "eagleplume":
        if state.eagleplume_active:
            state.eagleplume_active = False
            state.c4_remaining = 0
            state.eagleplume_icd_targets.clear()
            record_rule("burst", True, "鹰翎状态结束")
    elif key.startswith("eagleplume_icd."):
        target_id = int(key.removeprefix("eagleplume_icd."))
        state.eagleplume_icd_targets.discard(target_id)
