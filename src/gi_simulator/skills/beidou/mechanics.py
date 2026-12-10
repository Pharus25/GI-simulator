"""北斗：捉浪、斫雷、雷兽之盾、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/beidou.json、constellations/beidou.json；
帧数、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/beidou/。
重击与下落攻击在 gcsim 中未实现，按帧战斗使用暂定帧；突破三（游泳体力）与二命多目标弹跳在单目标下不产生额外效果。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_initial,
    c4_electro,
    charged_attack,
    charged_attack_final,
    high_plunge,
    lightning,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5,
    plunge_collision,
    skill_base,
)
from .definition import (
    A1_NAME,
    A4_DURATION,
    A4_NAME,
    A4_NORMAL_CHARGED_DMG_BONUS,
    BURST_DURATION,
    BURST_NAME,
    C1_NAME,
    C1_SHIELD_DURATION,
    C1_SHIELD_HP_PERCENT,
    C1_SHIELD_KEY,
    C4_DURATION,
    C4_NAME,
    C6_ELECTRO_SHRED,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    SKILL_HITMARK,
    SKILL_MAX_COUNTER,
    SKILL_NAME,
    SKILL_PARAMS,
    SKILL_SHIELD_KEY,
)
from .models import BeidouState

ID = CHARACTER_ID
SOURCE = "character:beidou"
EXPIRY_KEYS = frozenset(("burst", "a4", "c4"))

NORMALS = frozenset(f"normal_attack_{step}" for step in range(1, 6))
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
    "normal_attack_4": (normal_attack_4,),
    "normal_attack_5": (normal_attack_5,),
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


def is_caster(request: ActionRequest) -> bool:
    return request.party[request.caster_index].character.id == ID


def state_of(request: ActionRequest) -> BeidouState | None:
    return request.character_states.get(ID)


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
        request.character_states.setdefault(ID, BeidouState())


def parse_skill_counter(params, *, default: int = 0) -> int:
    unknown = set(params) - SKILL_PARAMS
    if unknown:
        raise ValueError(f"Beidou skill does not accept parameters: {', '.join(sorted(unknown))}")
    counter = params.get("counter", default)
    if type(counter) is not int or counter < 0:
        raise ValueError(f"Beidou skill counter param must be a non-negative integer, got {counter!r}")
    return min(SKILL_MAX_COUNTER, counter)


def c6_applied_effect(duration: float) -> AppliedEffect:
    """六命「北斗祓幽孽」：降低周围敌人 15% 雷元素抗性。"""
    return AppliedEffect(
        effect_id="beidou.c6_shred",
        source_id=ID,
        target="enemy",
        duration=duration,
        origin=_origin("c6"),
        buff=_buff("c6", name=C6_NAME, elemental_resistance_shred={Element.ELECTRO: C6_ELECTRO_SHRED}),
    )


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：突破四「霹雳连霄」15% 普攻与重击增伤。"""
    own, member = owner(request)
    if member is None or index != own or member.character.ascension < 4:
        return []
    state = state_of(request)
    if state is not None and state.a4_active:
        return [
            _buff(
                "a4",
                name=A4_NAME,
                damage_bonus=A4_NORMAL_CHARGED_DMG_BONUS,
                damage_types=("normal", "charged"),
            )
        ]
    return []


def cast_skill(request: ActionRequest) -> ActionEffects:
    """捉浪：生成保护北斗自身的护盾（持续至第 23 帧挥砍），造成基础 + counter × 受击提升雷伤。"""
    own, member = owner(request)
    key = request.action.key
    params = getattr(request.action, "params", None) or {}
    default_counter = SKILL_MAX_COUNTER if key == "skill_hold" else 0
    counter = parse_skill_counter(params, default=default_counter)
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, BeidouState())

    max_hp = resolve_member_stats(request, own)["hp"]
    absorption = (
        DEFINITION.named_parameter("shield_hp_percent", level) * max_hp
        + DEFINITION.named_parameter("shield_flat", level)
    )
    shield_duration = SKILL_HITMARK / 60.0

    state_events: list[StateEvent] = []
    if counter >= SKILL_MAX_COUNTER and member is not None and member.character.ascension >= 4:
        state.a4_active = True
        state_events.append(
            StateEvent(source_id=ID, key="beidou.a4", operation="refresh", duration=A4_DURATION)
        )
        record_rule("a4", True, f"{A4_NAME}：满反捉浪获得 10 秒普攻/重击增伤与攻速", duration=A4_DURATION)

    if counter >= SKILL_MAX_COUNTER and member is not None and member.character.ascension >= 1:
        record_rule("a1", True, f"{A1_NAME}：最高伤害加成捉浪", counter=counter)

    record_rule(
        "skill",
        True,
        f"施放{SKILL_NAME}",
        level=level,
        counter=counter,
        absorption=absorption,
    )
    return ActionEffects(
        damages=[skill_base(level=level, level_mode="final")],
        emitted_events=[
            ShieldEvent(
                source_id=ID,
                key=SKILL_SHIELD_KEY,
                element="electro",
                absorption=absorption,
                duration=shield_duration,
                protects="target",
                target_id=ID,
            )
        ],
        state_events=state_events,
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    """斫雷：造成初段 4U 雷伤，开启 15 秒雷兽之盾；一命生成 16% 生命护盾；六命降低雷抗。"""
    own, member = owner(request)
    level = DEFINITION.action_level(request, "combat3")
    cons = cons_of(member)
    state = request.character_states.setdefault(ID, BeidouState())

    state.burst_active = True
    state.burst_level = level

    emitted_events: list[ShieldEvent] = []
    if cons >= 1:
        max_hp = resolve_member_stats(request, own)["hp"]
        absorption = C1_SHIELD_HP_PERCENT * max_hp
        emitted_events.append(
            ShieldEvent(
                source_id=ID,
                key=C1_SHIELD_KEY,
                element="electro",
                absorption=absorption,
                duration=C1_SHIELD_DURATION,
                protects="active",
            )
        )
        record_rule("c1", True, f"{C1_NAME}：生成 16% 生命值上限雷元素护盾", absorption=absorption)

    applied_effects: list[AppliedEffect] = []
    if cons >= 6 and not state.battle_managed:
        applied_effects.append(c6_applied_effect(BURST_DURATION))
        record_rule("c6", True, f"{C6_NAME}：雷兽之盾期间降低周围敌人 15% 雷抗", duration=BURST_DURATION)

    record_rule("burst", True, f"施放{BURST_NAME}，开启雷兽之盾", level=level, duration=BURST_DURATION)
    return ActionEffects(
        damages=[burst_initial(level=level, level_mode="final")],
        applied_effects=applied_effects,
        emitted_events=emitted_events,
        state_events=[
            StateEvent(source_id=ID, key="beidou.burst", operation="refresh", duration=BURST_DURATION)
        ],
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(
            damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        )
    if key in ("skill", "skill_hold"):
        return cast_skill(request)
    if key == "burst":
        return cast_burst(request)
    if key == "lightning":
        state = state_of(request)
        if state is None or (not state.burst_active and not state.battle_managed):
            raise ValueError("Beidou lightning requires Stormbreaker (雷兽之盾) to be active")
        return ActionEffects(damages=[lightning(level=state.burst_level, level_mode="final")])
    if key == "c4_electro":
        return ActionEffects(damages=[c4_electro()])
    raise ValueError(f"Unsupported beidou action: {key}")


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """捉浪受击加成：按 counter=1/2 通过倍率系数叠加受击伤害提升，保持 skill_base 来源与等级解析一致。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key != "skill_base":
        return
    action = request.action
    action_key = getattr(action, "key", "")
    params = getattr(action, "params", None) or {}
    default_counter = SKILL_MAX_COUNTER if action_key == "skill_hold" else 0
    counter = parse_skill_counter(params, default=default_counter)
    if counter <= 0:
        return
    _, member = owner(request)
    level = DEFINITION.effective_level(resolution.skill, member.character, member.constellation) or source.level
    base_mult = DEFINITION.named_parameter("skill_base", level)
    bonus_mult = DEFINITION.named_parameter("skill_hit_bonus", level)
    resolution.talent_multiplier *= (base_mult + counter * bonus_mult) / base_mult


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """四命「牵星觅乡岸」：受击后 10 秒内，北斗普攻命中追加 20% 攻击力额外雷元素伤害。"""
    state = state_of(request)
    _, member = owner(request)
    skill = resolution.skill
    if (
        state is None
        or member is None
        or cons_of(member) < 4
        or not state.c4_active
        or not is_caster(request)
        or not context.hit
        or skill.source is None
        or skill.source.character_id != ID
        or skill.source.key not in NORMALS
    ):
        return
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            skill=c4_electro(),
            reason=C4_NAME,
            phase="after_hit",
        )
    )
    record_rule("c4", True, f"{C4_NAME}：普通攻击命中附带 20% 额外雷元素伤害")


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """显式接口：雷兽之盾持续期间，当前场上角色普攻或重击命中时追加闪雷（按帧战斗由 battle.py 限频并锁面板）。"""
    state = state_of(request)
    if state is None or state.battle_managed or not state.burst_active:
        return
    if event.source_id != event.active_id:
        return
    if event.skill.damage_type not in ("normal", "charged"):
        return
    effects.followups.append(
        FollowupAction(
            source_id=ID,
            skill=lightning(level=state.burst_level, level_mode="final"),
            reason=f"{BURST_NAME}·闪雷",
            phase="after_hit",
        )
    )
    record_rule("lightning", True, f"{BURST_NAME}：雷兽之盾触发闪雷", damage_type=event.skill.damage_type)


def _activate_c4(state: BeidouState, effects: ActionEffects) -> None:
    state.c4_active = True
    effects.state_events.append(
        StateEvent(source_id=ID, key="beidou.c4", operation="refresh", duration=C4_DURATION)
    )
    record_rule("c4", True, f"{C4_NAME}：北斗在场受到攻击，10 秒内普攻附带额外雷伤", duration=C4_DURATION)


def finalize_action(request: ActionRequest, effects: ActionEffects) -> None:
    """雷兽之盾伤害减免（先于护盾结算）与四命在场受击触发。"""
    own, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not request.incoming_damage:
        return
    if state.burst_active and request.caster_index == request.active_index:
        reduction = DEFINITION.named_parameter("burst_dmg_reduction", state.burst_level)
        effects.incoming_damage_multiplier *= 1.0 - reduction
        record_rule("burst_reduction", True, f"{BURST_NAME}：雷兽之盾降低受到的伤害", reduction=reduction)
    if cons_of(member) >= 4 and own == request.active_index:
        _activate_c4(state, effects)


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """四命「牵星觅乡岸」：外部伤害健康事件同样触发 10 秒额外雷伤窗口。"""
    own, member = owner(request)
    state = state_of(request)
    if member is None or state is None or cons_of(member) < 4 or own != request.active_index:
        return
    if any(e.target_id == ID and e.reason == "damage" for e in events):
        _activate_c4(state, effects)


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == "burst":
        if state.burst_active:
            state.burst_active = False
            record_rule("burst", True, "雷兽之盾状态结束")
    elif key == "a4":
        if state.a4_active:
            state.a4_active = False
            record_rule("a4", True, f"{A4_NAME}效果结束")
    elif key == "c4":
        if state.c4_active:
            state.c4_active = False
            record_rule("c4", True, f"{C4_NAME}效果结束")
    else:
        raise ValueError(f"Unknown beidou expiry key: {key}")
