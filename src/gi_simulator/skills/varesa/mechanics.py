"""瓦雷莎：夜魂加持、炽热激情、逐击、极限驱动、突破天赋与命座规则；不推进时钟、不抽随机数。"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import (
    CombatStatus,
    EnergyEvent,
    NightsoulBurstEvent,
    NightsoulConsumeEvent,
    StateEvent,
)
from .actions import (
    burst_kablam,
    burst_kick,
    charged_attack,
    fiery_burst_kick,
    fiery_charged_attack,
    fiery_high_plunge,
    fiery_low_plunge,
    fiery_normal_attack_1,
    fiery_normal_attack_2,
    fiery_normal_attack_3,
    fiery_plunge_collision,
    fiery_skill_rush,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_rush,
)
from .definition import (
    A1_BASE_MULT,
    A1_BLESSING_MULT,
    A1_DURATION,
    A1_STATUS_NAME,
    A4_ATK_BONUS,
    A4_DURATION,
    A4_MAX_STACKS,
    A4_NAME,
    APEX_DRIVE_DURATION,
    BLESSING_DURATION,
    C2_ENERGY,
    C2_NAME,
    C4_BURST_BONUS,
    C4_DURATION,
    C4_FLAT_CAP,
    C4_FLAT_MULT,
    C4_NAME,
    C4_STATUS_NAME,
    C6_CRIT_DAMAGE,
    C6_CRIT_RATE,
    C6_ENERGY,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    FOLLOW_UP_DURATION,
    NIGHTSOUL_MAX,
    PLUNGE_NIGHTSOUL,
    SKILL_NIGHTSOUL,
)
from .models import VaresaState

ID = CHARACTER_ID
SOURCE = "character:varesa"

EXPIRY_KEYS = ("blessing", "follow_up", "rainbow_crash", "apex_drive", "a4", "c4_plunge_buff")

NORMAL_ATTACKS = {
    "normal_attack_1": normal_attack_1,
    "normal_attack_2": normal_attack_2,
    "normal_attack_3": normal_attack_3,
    "fiery_normal_attack_1": fiery_normal_attack_1,
    "fiery_normal_attack_2": fiery_normal_attack_2,
    "fiery_normal_attack_3": fiery_normal_attack_3,
    "plunge_collision": plunge_collision,
    "fiery_plunge_collision": fiery_plunge_collision,
}

PLUNGE_IMPACTS = {
    "low_plunge": (low_plunge, plunge_collision),
    "high_plunge": (high_plunge, plunge_collision),
    "fiery_low_plunge": (fiery_low_plunge, fiery_plunge_collision),
    "fiery_high_plunge": (fiery_high_plunge, fiery_plunge_collision),
}

PLUNGE_HIT_KEYS = frozenset({"low_plunge", "high_plunge", "fiery_low_plunge", "fiery_high_plunge"})
BURST_HIT_KEYS = frozenset({"burst_kick", "fiery_burst_kick", "burst_kablam"})


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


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


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def state_event(effects: ActionEffects, key: str, operation: str = "refresh", duration: float | None = None) -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f"varesa.{key}", operation=operation, duration=duration))


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, VaresaState())


def statuses(request: ActionRequest) -> list[CombatStatus]:
    state = request.character_states.get(ID)
    if state is None or not state.blessing:
        return []
    return [CombatStatus(source_id=ID, target_id=ID, key="nightsoul_blessing")]


def _context(request: ActionRequest):
    _, member = owner(request)
    state = request.character_states.get(ID)
    if state is None and member is not None:
        state = VaresaState()
        request.character_states[ID] = state
    return member, state


def plunge_collision_enabled(params: dict[str, int] | None) -> bool:
    return bool(params and params.get("collision", 0) > 0)


def gain_nightsoul(state: VaresaState, amount: float) -> float:
    before = state.nightsoul
    state.nightsoul = min(NIGHTSOUL_MAX, before + amount)
    return state.nightsoul - before


def enter_blessing(state: VaresaState, effects: ActionEffects) -> None:
    state.blessing = True
    state.free_skill = True
    state.exit_ns = False
    state_event(effects, "blessing", duration=BLESSING_DURATION)
    record_rule("fiery_passion", True, "进入炽热激情状态，获得免费短按战技")


def exit_blessing(state: VaresaState) -> None:
    state.blessing = False
    state.free_skill = False
    state.exit_ns = False


def generate_plunge_nightsoul(state: VaresaState, effects: ActionEffects) -> None:
    gain_nightsoul(state, PLUNGE_NIGHTSOUL)
    if not state.blessing and state.nightsoul >= NIGHTSOUL_MAX:
        enter_blessing(state, effects)


def consume_all_nightsoul(state: VaresaState, effects: ActionEffects) -> float:
    used = state.nightsoul
    state.nightsoul = 0.0
    if used > 0:
        effects.emitted_events.append(NightsoulConsumeEvent(source_id=ID, amount=used))
    return used


def activate_apex_drive(member, state: VaresaState, effects: ActionEffects) -> None:
    if member is None or (not state.blessing and cons_of(member) < 2):
        return
    state.apex_drive = True
    state_event(effects, "apex_drive", duration=APEX_DRIVE_DURATION)
    record_rule("apex_drive", True, "进入极限驱动状态")
    if cons_of(member) >= 6:
        effects.energy_events.append(
            EnergyEvent(kind="direct_energy", source_id=ID, target_id=ID, amount=C6_ENERGY, reason=C6_NAME)
        )
        record_rule("c6", True, "进入极限驱动：恢复元素能量", energy=C6_ENERGY)


def expire_in_place(world, name: str) -> bool:
    state = world.character_states.get(ID)
    if state is None:
        return False
    if name == "blessing":
        exit_blessing(state)
    elif name == "follow_up":
        state.follow_up = False
    elif name == "rainbow_crash":
        state.rainbow_crash = False
    elif name == "apex_drive":
        state.apex_drive = False
    elif name == "a4":
        state.a4_stacks = max(0, state.a4_stacks - 1)
    elif name == "c4_plunge_buff":
        state.c4_plunge_buff = False
    else:
        return False
    return True


def buffs(request: ActionRequest, index: int) -> list[Buff]:
    idx, member = owner(request)
    if idx != index or member is None or member.character.ascension < 4:
        return []
    state = request.character_states.get(ID)
    if state is None or state.a4_stacks <= 0:
        return []
    return [_buff("a4", name=A4_NAME, attack_percent=A4_ATK_BONUS * state.a4_stacks)]


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    member, state = _context(request)
    if member is None or state is None or member.character.ascension < 4:
        return
    if not isinstance(event, NightsoulBurstEvent):
        return
    state.a4_stacks = min(A4_MAX_STACKS, state.a4_stacks + 1)
    state_event(effects, "a4", duration=A4_DURATION)
    record_rule("a4", True, f"夜魂迸发：获得{A4_NAME}", stacks=state.a4_stacks)


def _compute_plunge_flat(request: ActionRequest, member, state: VaresaState, *, include_c4: bool) -> float:
    if member is None:
        return 0.0
    cons = cons_of(member)
    idx, _ = owner(request)
    atk = resolve_member_stats(request, idx)["attack"]
    flat = 0.0
    if state.rainbow_crash and member.character.ascension >= 1:
        mult = A1_BLESSING_MULT if (cons >= 1 or state.blessing) else A1_BASE_MULT
        a1_flat = atk * mult
        flat += a1_flat
        record_rule("a1", True, f"{A1_STATUS_NAME}：附加坠地冲击伤害", flat_damage=a1_flat)
    if include_c4 and state.c4_plunge_buff and cons >= 4:
        c4_flat = min(atk * C4_FLAT_MULT, C4_FLAT_CAP)
        flat += c4_flat
        record_rule("c4", True, f"{C4_STATUS_NAME}：附加坠地冲击伤害", flat_damage=c4_flat)
    return flat


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    member, state = _context(request)
    if member is None or state is None:
        return
    key = source.key
    cons = cons_of(member)

    if key in PLUNGE_HIT_KEYS or key == "burst_kablam":
        if state.pending_plunge_flat > 0:
            resolution.additive_base_damage += state.pending_plunge_flat
        elif state.rainbow_crash or (state.c4_plunge_buff and key != "burst_kablam"):
            resolution.additive_base_damage += _compute_plunge_flat(
                request, member, state, include_c4=(key != "burst_kablam")
            )

        if cons >= 6:
            resolution.buffs.append(_buff("c6", name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))

    if key in BURST_HIT_KEYS:
        if cons >= 4 and (state.blessing or state.apex_drive):
            resolution.buffs.append(_buff("c4_dmg", name=C4_NAME, damage_bonus=C4_BURST_BONUS))
        if cons >= 6 and key != "burst_kablam":
            resolution.buffs.append(_buff("c6", name=C6_NAME, crit_rate=C6_CRIT_RATE, crit_damage=C6_CRIT_DAMAGE))


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if not context.hit:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    member, state = _context(request)
    if member is None or state is None:
        return
    key = source.key
    cons = cons_of(member)

    if key in PLUNGE_HIT_KEYS:
        state.pending_plunge_flat = 0.0
        if state.rainbow_crash:
            state.rainbow_crash = False
            state_event(effects, "rainbow_crash", "clear")
        if state.c4_plunge_buff:
            state.c4_plunge_buff = False
            state_event(effects, "c4_plunge_buff", "clear")
        if cons >= 2:
            effects.energy_events.append(
                EnergyEvent(kind="direct_energy", source_id=ID, target_id=ID, amount=C2_ENERGY, reason=C2_NAME)
            )
            record_rule("c2", True, "坠地冲击命中：恢复元素能量", energy=C2_ENERGY)
    elif key == "burst_kablam":
        state.pending_plunge_flat = 0.0
        if state.rainbow_crash:
            state.rainbow_crash = False
            state_event(effects, "rainbow_crash", "clear")
        if state.apex_drive:
            state.apex_drive = False
            state_event(effects, "apex_drive", "clear")


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member, state = _context(request)
    effects = ActionEffects()

    if key in NORMAL_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        effects.damages = [NORMAL_ATTACKS[key](level=level, level_mode="final")]
        return effects

    if key in ("charged_attack", "fiery_charged_attack"):
        level = DEFINITION.action_level(request, "combat1")
        if state is not None and state.follow_up:
            state.follow_up = False
            state_event(effects, "follow_up", "clear")
            record_rule("skill", True, "消耗「逐击」施放快速重击")
        fn = fiery_charged_attack if key == "fiery_charged_attack" else charged_attack
        effects.damages = [fn(level=level, level_mode="final")]
        return effects

    if key in PLUNGE_IMPACTS:
        level = DEFINITION.action_level(request, "combat1")
        impact_fn, collision_fn = PLUNGE_IMPACTS[key]
        if plunge_collision_enabled(getattr(request.action, "params", None)):
            effects.damages = [
                collision_fn(level=level, level_mode="final"),
                impact_fn(level=level, level_mode="final"),
            ]
        else:
            effects.damages = [impact_fn(level=level, level_mode="final")]
        if state is not None:
            state.pending_plunge_flat = _compute_plunge_flat(request, member, state, include_c4=True)
            activate_apex_drive(member, state, effects)
            if not state.battle_managed:
                if state.blessing:
                    consume_all_nightsoul(state, effects)
                    exit_blessing(state)
                    state_event(effects, "blessing", "clear")
                else:
                    generate_plunge_nightsoul(state, effects)
        return effects

    if key in ("skill", "fiery_skill", "fiery_skill_free"):
        level = DEFINITION.action_level(request, "combat2")
        is_fiery = key in ("fiery_skill", "fiery_skill_free")
        if state is not None:
            if key == "fiery_skill_free":
                state.free_skill = False
            state.follow_up = True
            state_event(effects, "follow_up", duration=FOLLOW_UP_DURATION)
            if member is not None and member.character.ascension >= 1:
                state.rainbow_crash = True
                state_event(effects, "rainbow_crash", duration=A1_DURATION)
            if state.apex_drive:
                state.apex_drive = False
                state_event(effects, "apex_drive", "clear")
            if not state.battle_managed:
                gain_nightsoul(state, SKILL_NIGHTSOUL)
        fn = fiery_skill_rush if is_fiery else skill_rush
        effects.damages = [fn(level=level, level_mode="final")]
        return effects

    if key in ("burst", "fiery_burst"):
        level = DEFINITION.action_level(request, "combat3")
        if state is not None:
            if member is not None and cons_of(member) >= 4 and not state.blessing and not state.apex_drive:
                state.c4_plunge_buff = True
                state_event(effects, "c4_plunge_buff", duration=C4_DURATION)
                record_rule("c4", True, f"非炽热激情施放爆发：获得{C4_STATUS_NAME}")
            if not state.battle_managed:
                state.nightsoul = NIGHTSOUL_MAX
                if not state.blessing:
                    enter_blessing(state, effects)
        fn = fiery_burst_kick if key == "fiery_burst" else burst_kick
        effects.damages = [fn(level=level, level_mode="final")]
        return effects

    if key == "burst_kablam":
        level = DEFINITION.action_level(request, "combat3")
        if state is not None and member is not None:
            if cons_of(member) >= 1 and member.character.ascension >= 1:
                state.rainbow_crash = True
                state_event(effects, "rainbow_crash", duration=A1_DURATION)
            state.pending_plunge_flat = _compute_plunge_flat(request, member, state, include_c4=False)
        effects.damages = [burst_kablam(level=level, level_mode="final")]
        return effects

    raise ValueError(f"Unsupported varesa action: {key}")
