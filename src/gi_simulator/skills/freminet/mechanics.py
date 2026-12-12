"""菲米尼：浮冰增压（佩伊刻计、霜寒、高压粉碎、灵息之刺）、猎影潜袭、突破与命座规则。

规则来源：genshin-db ChineseSimplified/talents/freminet.json、constellations/freminet.json；
帧数、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/freminet/。
重击在 gcsim 中未实现，按帧战斗使用暂定帧；突破三（水中耐力消耗）不模拟。
佩伊刻计到期时按本地描述清零压力阶级（gcsim 到期不清零、下次上挑才清零）。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, Reaction, ReactionEvent, StateEvent
from .actions import (
    burst,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_frost,
    skill_pressure_lv0_cryo,
    skill_pressure_lv1_cryo,
    skill_pressure_lv1_phys,
    skill_pressure_lv2_cryo,
    skill_pressure_lv2_phys,
    skill_pressure_lv3_cryo,
    skill_pressure_lv3_phys,
    skill_pressure_lv4_phys,
    skill_spiritbreath_thorn,
    skill_upward_thrust,
)
from .definition import (
    A1_NAME,
    A4_DURATION,
    A4_NAME,
    A4_PRESSURE_DMG_BONUS,
    BURST_NAME,
    C1_NAME,
    C1_PRESSURE_CRIT_RATE,
    C2_ENERGY_BASE,
    C2_ENERGY_LV4,
    C2_NAME,
    C4_ATK_PER_STACK,
    C4_C6_DURATION,
    C4_C6_ICD_FRAMES,
    C4_MAX_STACKS,
    C4_NAME,
    C6_CD_PER_STACK,
    C6_MAX_STACKS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    FROST_TERM,
    MAX_SKILL_STACKS,
    PERS_TIME_DURATION,
    PERS_TIME_TERM,
    PRESSURE_KEYS,
    PRESSURE_TERM,
    SKILL_NAME,
    SPIRITBREATH_TERM,
    STALKING_DURATION,
    STALKING_FROST_MULTIPLIER,
    STALKING_TERM,
)
from .models import FreminetInputs, FreminetState

ID = CHARACTER_ID
SOURCE = "character:freminet"

EXPIRY_KEYS = frozenset((
    "freminet.pers_time",
    "freminet.stalking",
    "freminet.a4",
    "freminet.c4",
    "freminet.c6",
    "freminet.c4_c6_icd",
))

C4_C6_REACTIONS = frozenset((
    Reaction.FREEZE,
    Reaction.SHATTER,
    Reaction.SUPERCONDUCT,
    Reaction.STELLAR_CONDUCT,
))

NORMALS = {
    "normal_attack_1": normal_attack_1,
    "normal_attack_2": normal_attack_2,
    "normal_attack_3": normal_attack_3,
    "normal_attack_4": normal_attack_4,
}

BASIC_ATTACKS = {
    "charged_attack": (charged_attack,),
    "charged_attack_final": (charged_attack_final,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> FreminetState | None:
    return request.character_states.get(ID)


def _buff(rule: str, name: str, **values) -> Buff:
    return register_buff_source(Buff(name=name, **values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace(
        "character_mechanism",
        SOURCE,
        message,
        mechanism_id=f"{SOURCE}.{key}",
        status="triggered" if applied else "skipped",
        owner_id=ID,
        **details,
    )


def state_event(effects: ActionEffects, key: str, operation: str, duration: float | None = None) -> None:
    effects.state_events.append(
        StateEvent(
            source_id=ID,
            target_id=ID,
            key=f"freminet.{key}",
            operation=operation,
            duration=duration,
        )
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None and ID not in request.character_states:
        request.character_states[ID] = FreminetState()


def expire_in_place(state: FreminetState | None, key: str) -> bool:
    if state is None or key not in EXPIRY_KEYS:
        return False
    if key == "freminet.pers_time":
        # 本地描述「处于佩伊刻计状态下」才替换普攻与施放高压粉碎，到期一并清零压力阶级。
        state.pers_time = False
        state.skill_stacks = 0
    elif key == "freminet.stalking":
        state.stalking = False
    elif key == "freminet.a4":
        state.a4_active = False
    elif key == "freminet.c4":
        state.c4_stacks = 0
    elif key == "freminet.c6":
        state.c6_stacks = 0
    elif key == "freminet.c4_c6_icd":
        state.c4_c6_icd_active = False
    record_rule("expire", True, f"菲米尼状态到期：{key}", state_key=key)
    return True


def _pressure_damages(stacks: int, level: int) -> list:
    if stacks == 0:
        return [skill_pressure_lv0_cryo(level=level, level_mode="final")]
    if stacks == 1:
        return [
            skill_pressure_lv1_cryo(level=level, level_mode="final"),
            skill_pressure_lv1_phys(level=level, level_mode="final"),
        ]
    if stacks == 2:
        return [
            skill_pressure_lv2_cryo(level=level, level_mode="final"),
            skill_pressure_lv2_phys(level=level, level_mode="final"),
        ]
    if stacks == 3:
        return [
            skill_pressure_lv3_cryo(level=level, level_mode="final"),
            skill_pressure_lv3_phys(level=level, level_mode="final"),
        ]
    return [skill_pressure_lv4_phys(level=level, level_mode="final")]


def _cast_shattering_pressure(request: ActionRequest, state: FreminetState, member, effects: ActionEffects) -> None:
    skill_level = DEFINITION.action_level(request, "combat2")
    stacks = state.skill_stacks
    effects.damages = _pressure_damages(stacks, skill_level)
    if member.character.ascension >= 1 and stacks < MAX_SKILL_STACKS:
        record_rule("a1.cooldown_reduction", True, f"{A1_NAME}：未满四阶高压粉碎缩短战技冷却", stacks=stacks)
    if cons_of(member) >= 2:
        energy = C2_ENERGY_LV4 if stacks == MAX_SKILL_STACKS else C2_ENERGY_BASE
        effects.energy_events.append(
            EnergyEvent(
                kind="direct_energy",
                source_id=ID,
                target_id=ID,
                amount=energy,
                reason=C2_NAME,
            )
        )
        record_rule("c2.energy", True, f"{C2_NAME}：高压粉碎恢复元素能量", stacks=stacks, energy=energy)
    state.pers_time = False
    state.skill_stacks = 0
    state_event(effects, "pers_time", "clear")
    record_rule("skill.shattering_pressure", True, f"{SKILL_NAME}：施放{stacks}阶{PRESSURE_TERM}", stacks=stacks)


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()

    if key in NORMALS:
        if state.pers_time and state.skill_stacks >= MAX_SKILL_STACKS:
            _cast_shattering_pressure(request, state, member, effects)
            return effects
        normal_level = DEFINITION.action_level(request, "combat1")
        effects.damages = [NORMALS[key](level=normal_level, level_mode="final")]
        if state.pers_time:
            gain = 2 if state.stalking else 1
            state.skill_stacks = min(MAX_SKILL_STACKS, state.skill_stacks + gain)
            record_rule(
                "skill.frost",
                True,
                f"{PERS_TIME_TERM}：普攻提升压力阶级并释放{FROST_TERM}",
                gain=gain,
                stacks=state.skill_stacks,
                stalking=state.stalking,
            )
            if not state.battle_managed:
                skill_level = DEFINITION.action_level(request, "combat2")
                effects.followups.append(
                    FollowupAction(
                        source_id=ID,
                        reason=FROST_TERM,
                        phase="after_cast",
                        skill=skill_frost(level=skill_level, level_mode="final"),
                    )
                )
        return effects

    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        effects.damages = [factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        return effects

    if key == "skill":
        if state.pers_time:
            _cast_shattering_pressure(request, state, member, effects)
            return effects
        skill_level = DEFINITION.action_level(request, "combat2")
        effects.damages = [skill_upward_thrust(level=skill_level, level_mode="final")]
        state.pers_time = True
        state.skill_stacks = 0
        state_event(effects, "pers_time", "refresh", PERS_TIME_DURATION)
        record_rule("skill.pers_time", True, f"{SKILL_NAME}：上挑攻击并进入{PERS_TIME_TERM}", duration=PERS_TIME_DURATION)
        if not state.battle_managed:
            inputs = request.character_inputs.get(ID)
            ready = True if not isinstance(inputs, FreminetInputs) or inputs.spiritbreath_ready is None else inputs.spiritbreath_ready
            if ready:
                effects.followups.append(
                    FollowupAction(
                        source_id=ID,
                        reason=SPIRITBREATH_TERM,
                        phase="after_cast",
                        skill=skill_spiritbreath_thorn(level=skill_level, level_mode="final"),
                    )
                )
                record_rule("skill.spiritbreath_thorn", True, f"{SKILL_NAME}：释放{SPIRITBREATH_TERM}")
        return effects

    if key == "shattering_pressure":
        if not state.pers_time:
            raise ValueError("Freminet shattering_pressure requires active Pers Time")
        _cast_shattering_pressure(request, state, member, effects)
        return effects

    if key == "pers_frost":
        skill_level = DEFINITION.action_level(request, "combat2")
        effects.damages = [skill_frost(level=skill_level, level_mode="final")]
        return effects

    if key == "spiritbreath_thorn":
        skill_level = DEFINITION.action_level(request, "combat2")
        effects.damages = [skill_spiritbreath_thorn(level=skill_level, level_mode="final")]
        return effects

    if key == "burst":
        burst_level = DEFINITION.action_level(request, "combat3")
        effects.damages = [burst(level=burst_level, level_mode="final")]
        state.stalking = True
        state_event(effects, "stalking", "refresh", STALKING_DURATION)
        record_rule("burst.stalking", True, f"{BURST_NAME}：进入{STALKING_TERM}", duration=STALKING_DURATION)
        return effects

    raise ValueError(f"Unsupported freminet action: {key}")


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    owner_idx, member = owner(request)
    state = state_of(request)
    if owner_idx is None or member is None or state is None or index != owner_idx:
        return []
    cons = cons_of(member)
    result: list[Buff] = []
    if cons >= 4 and state.c4_stacks > 0:
        result.append(_buff("c4.reaction_atk", C4_NAME, attack_percent=C4_ATK_PER_STACK * state.c4_stacks))
    if cons >= 6 and state.c6_stacks > 0:
        result.append(_buff("c6.reaction_crit_damage", C6_NAME, crit_damage=C6_CD_PER_STACK * state.c6_stacks))
    return result


def before_hit(request: ActionRequest, resolution, hit_context, effects: ActionEffects) -> None:
    owner_idx, member = owner(request)
    state = state_of(request)
    if owner_idx is None or member is None or state is None or request.caster_index != owner_idx:
        return
    source = getattr(resolution.skill, "source", None)
    if source is None:
        return
    if source.key == "skill_frost":
        inputs = request.character_inputs.get(ID)
        cast_stalking = inputs.frost_stalking if isinstance(inputs, FreminetInputs) else None
        if not (state.stalking if cast_stalking is None else cast_stalking):
            return
        resolution.talent_multiplier *= STALKING_FROST_MULTIPLIER
        record_rule("burst.stalking_frost", True, f"{STALKING_TERM}：{FROST_TERM}伤害倍率翻倍", multiplier=STALKING_FROST_MULTIPLIER)
        return
    if source.key not in PRESSURE_KEYS:
        return
    if member.character.ascension >= 4 and state.a4_active:
        resolution.buffs.append(_buff("a4.shatter_bonus", A4_NAME, damage_bonus=A4_PRESSURE_DMG_BONUS))
        record_rule("a4.shatter_bonus", True, f"{A4_NAME}：{PRESSURE_TERM}伤害提高", bonus=A4_PRESSURE_DMG_BONUS)
    if cons_of(member) >= 1:
        resolution.buffs.append(_buff("c1.pressure_crit_rate", C1_NAME, crit_rate=C1_PRESSURE_CRIT_RATE))
        record_rule("c1.pressure_crit_rate", True, f"{C1_NAME}：{PRESSURE_TERM}暴击率提高", crit_rate=C1_PRESSURE_CRIT_RATE)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    if not isinstance(event, ReactionEvent) or event.source_id != ID or event.ongoing:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    if event.reaction == Reaction.SHATTER and member.character.ascension >= 4:
        state.a4_active = True
        state_event(effects, "a4", "refresh", A4_DURATION)
        record_rule("a4.shatter_bonus", True, f"{A4_NAME}：触发碎冰，激活{PRESSURE_TERM}增伤", duration=A4_DURATION)
    cons = cons_of(member)
    if cons >= 4 and event.reaction in C4_C6_REACTIONS and not state.c4_c6_icd_active:
        state.c4_c6_icd_active = True
        state_event(effects, "c4_c6_icd", "activate", C4_C6_ICD_FRAMES / 60.0)
        state.c4_stacks = min(C4_MAX_STACKS, state.c4_stacks + 1)
        state_event(effects, "c4", "refresh", C4_C6_DURATION)
        record_rule("c4.reaction_atk", True, f"{C4_NAME}：触发{event.reaction.value}叠层", stacks=state.c4_stacks)
        if cons >= 6:
            state.c6_stacks = min(C6_MAX_STACKS, state.c6_stacks + 1)
            state_event(effects, "c6", "refresh", C4_C6_DURATION)
            record_rule("c6.reaction_crit_damage", True, f"{C6_NAME}：触发{event.reaction.value}叠层", stacks=state.c6_stacks)
