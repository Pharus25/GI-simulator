"""凝光：动作效果与规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/ningguang.json、constellations/ningguang.json；
帧数、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/ningguang/。
突破一（有星璇时重击不耗体力）、一命（普攻范围伤害，单目标不影响）、四命（屏风附近抗性）和生活天赋（矿脉显示）不参与输出模拟，在 MECHANISMS 与注释中说明。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack,
    plunge_collision,
    screen_gem,
    skill,
    star_jade,
)
from .definition import (
    A1_NAME,
    A4_DURATION,
    A4_GEO_DMG_BONUS,
    A4_NAME,
    BURST_BASE_JADES,
    BURST_SCREEN_JADES,
    C2_NAME,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    MAX_STAR_JADES_C6,
    MAX_STAR_JADES_NORMAL,
    NORMAL_GEMS,
    SCREEN_DURATION,
)
from .models import NingguangInputs, NingguangState

ID = CHARACTER_ID
SOURCE = "character:ningguang"
EXPIRY_KEYS = frozenset(("screen", "c2_icd"))

PLUNGE_ATTACKS = {
    "plunge_collision": plunge_collision,
    "low_plunge": low_plunge,
    "high_plunge": high_plunge,
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> NingguangState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> NingguangInputs | None:
    raw = request.character_inputs.get(ID)
    if raw is None:
        return None
    return raw if isinstance(raw, NingguangInputs) else NingguangInputs.model_validate(raw)


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.{rule}", owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    emit_trace(
        "character_mechanism",
        SOURCE,
        message,
        mechanism_id=f"{SOURCE}.{key}",
        status="triggered" if applied else "skipped",
        owner_id=ID,
        **details,
    )


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, NingguangState())


def parse_travel(params: dict[str, int] | None, *, default: int) -> int:
    if not params or "travel" not in params:
        return default
    value = int(params["travel"])
    if value < 0:
        raise ValueError(f"ningguang travel must be >= 0, got {value}")
    return value


def parse_noscreen(params: dict[str, int] | None) -> int:
    if not params or "noscreen" not in params:
        return 0
    value = int(params["noscreen"])
    if value not in (0, 1):
        raise ValueError(f"ningguang skill noscreen must be 0 or 1, got {value}")
    return value


def parse_burst_params(params: dict[str, int] | None) -> tuple[int, int, int]:
    jade = int(params.get("jade", BURST_BASE_JADES)) if params else BURST_BASE_JADES
    screen = int(params.get("screen", BURST_SCREEN_JADES)) if params else BURST_SCREEN_JADES
    travel = int(params.get("travel", 0)) if params else 0
    if not 0 <= jade <= BURST_BASE_JADES:
        raise ValueError(f"ningguang burst jade must be in 0..{BURST_BASE_JADES}, got {jade}")
    if not 0 <= screen <= BURST_SCREEN_JADES:
        raise ValueError(f"ningguang burst screen must be in 0..{BURST_SCREEN_JADES}, got {screen}")
    if travel < 0:
        raise ValueError(f"ningguang burst travel must be >= 0, got {travel}")
    return jade, screen, travel


def a4_applied_effect(target_index: int) -> AppliedEffect:
    """突破四「储之千日，用之一刻」：穿过璇玑屏的角色获得 12% 岩元素伤害加成，持续 10 秒。"""
    return AppliedEffect(
        effect_id="ningguang.a4",
        source_id=ID,
        target="member",
        target_index=target_index,
        duration=A4_DURATION,
        origin=_origin("a4"),
        buff=_buff("a4", name=A4_NAME, elemental_damage_bonus={Element.GEO: A4_GEO_DMG_BONUS}),
    )


def award_star_jade(state: NingguangState | None, *, on_field: bool) -> int | None:
    """普攻命中赋予 1 枚星璇；常规上限 3 枚，六命已有 7 枚时保持 7 枚。"""
    if state is None or not on_field:
        return None
    if state.star_jades == MAX_STAR_JADES_C6:
        return state.star_jades
    state.star_jades = min(MAX_STAR_JADES_NORMAL, state.star_jades + 1)
    record_rule("normal_star_jade", True, f"千金掷：普攻命中赋予星璇（当前 {state.star_jades} 枚）", star_jades=state.star_jades)
    return state.star_jades


def expire_in_place(state: NingguangState, key: str) -> None:
    if key == "screen":
        state.screen_active = False
    elif key == "c2_icd":
        state.c2_ready = True


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    params = getattr(request.action, "params", None) or {}
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    ascension = member.character.ascension if member is not None else 6
    state = state_of(request)
    inputs = inputs_of(request)

    if key in PLUNGE_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[PLUNGE_ATTACKS[key](level=level, level_mode="final")])

    if key == "normal_attack_1":
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(
            damages=[normal_attack(level=level, level_mode="final") for _ in range(NORMAL_GEMS)]
        )

    if key == "charged_attack":
        level = DEFINITION.action_level(request, "combat1")
        jades = state.star_jades if state is not None else 0
        if state is not None and jades > 0:
            if ascension >= 1:
                record_rule("a1", True, f"{A1_NAME}：持有星璇施放重击（不耗体力，仅记录说明）", star_jades=jades)
            state.star_jades = 0
            record_rule("charged_star_jade", True, f"千金掷：重击发射 {jades} 枚星璇", star_jades=jades)
        damages = [charged_attack(level=level, level_mode="final")]
        damages.extend(star_jade(level=level, level_mode="final") for _ in range(jades))
        return ActionEffects(damages=damages)

    if key == "skill":
        noscreen = inputs.noscreen if inputs is not None and inputs.noscreen is not None else parse_noscreen(params)
        level = DEFINITION.action_level(request, "combat2")
        damages = [skill(level=level, level_mode="final")]
        if state is not None and not state.battle_managed:
            was_active = state.screen_active
            if was_active and cons >= 2 and state.c2_ready:
                state.c2_ready = False
                record_rule("c2", True, f"{C2_NAME}：璇玑屏被替换碎裂，清除战技冷却")
            if noscreen == 0:
                state.screen_active = True
                record_rule("jade_screen", True, "璇玑屏：展开（持续 30 秒）", duration=SCREEN_DURATION)
            else:
                state.screen_active = False
                if cons >= 2 and state.c2_ready:
                    state.c2_ready = False
                    record_rule("c2", True, f"{C2_NAME}：noscreen=1 碎裂，清除战技冷却")
        return ActionEffects(damages=damages)

    if key == "burst":
        jade, screen, _ = parse_burst_params(params)
        if inputs is not None:
            if inputs.jade is not None:
                jade = inputs.jade
            if inputs.screen is not None:
                screen = inputs.screen
        level = DEFINITION.action_level(request, "combat3")
        damages = [burst(level=level, level_mode="final") for _ in range(jade)]
        if state is not None and not state.battle_managed:
            if state.screen_active:
                state.screen_active = False
                damages.extend(burst(level=level, level_mode="final") for _ in range(screen))
                record_rule("starshatter", True, f"天权崩玉：消耗璇玑屏额外发射 {screen} 枚宝石")
                if cons >= 2 and state.c2_ready:
                    state.c2_ready = False
                    record_rule("c2", True, f"{C2_NAME}：爆发消耗璇玑屏，清除战技冷却")
        if cons >= 6 and state is not None:
            state.star_jades = MAX_STAR_JADES_C6
            record_rule("c6", True, f"{C6_NAME}：施放天权崩玉获得 7 枚星璇")
        return ActionEffects(damages=damages)

    if key == "screen_gem":
        _, screen, _ = parse_burst_params(params)
        level = DEFINITION.action_level(request, "combat3")
        return ActionEffects(damages=[screen_gem(level=level, level_mode="final") for _ in range(screen)])

    raise ValueError(f"Unsupported ningguang action: {key}")


def handle_state_event(request: ActionRequest, event: StateEvent) -> None:
    if event.source_id != ID:
        return
    state = state_of(request)
    if state is None:
        return
    if event.operation == "expire" and event.key in EXPIRY_KEYS:
        expire_in_place(state, event.key)
