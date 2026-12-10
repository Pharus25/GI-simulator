"""诺艾尔：护心铠、大扫除、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/noelle.json、constellations/noelle.json；
帧数、快照时机、大扫除无附着冷却、四命爆炸与协同延迟参考 gcsim。
突破一（后台低血自动护盾）在无敌方扣血的战斗中仅通过健康事件可触发；
突破三（烹饪双倍）、二命重击体力消耗降低 20% 与六命击杀延长时间不模拟（按帧战斗支持 burst[extend=0..10]）。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction, HealingEffect, SkillAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import ShieldEndEvent, ShieldEvent, StateEvent
from gi_simulator.models.healing import Healing
from .actions import (
    burst_damage,
    burst_skill_damage,
    c4_shield_explode,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_damage,
)
from .definition import (
    A1_COOLDOWN,
    A1_DEF_RATIO,
    A1_DURATION,
    A1_HP_THRESHOLD,
    A1_NAME,
    A1_SHIELD_KEY,
    BURST_EXTRA_FRAMES,
    BURST_NAME,
    BURST_PARAMS,
    C1_HEAL_CHANCE,
    C1_NAME,
    C2_CHARGED_DAMAGE_BONUS,
    C2_NAME,
    C4_NAME,
    C6_EXTRA_DEF_TO_ATK,
    C6_MAX_EXTEND_SECONDS,
    C6_NAME,
    CHARACTER_ID,
    CHARGED_PARAMS,
    DEFINITION,
    SHIELD_KEY,
    SKILL_NAME,
)
from .models import NoelleHitInputs, NoelleState

ID = CHARACTER_ID
SOURCE = "character:noelle"
EXPIRY_KEYS = ("shield", "burst", "a1_icd")

BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
    "normal_attack_4": (normal_attack_4,),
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


def state_of(request: ActionRequest) -> NoelleState | None:
    return request.character_states.get(ID)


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


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is not None:
        request.character_states.setdefault(ID, NoelleState())


def parse_charged_params(params) -> tuple[bool, bool]:
    for key in params:
        if key not in CHARGED_PARAMS:
            raise ValueError(f"Unsupported noelle charged_attack param: {key}")
    final = params.get("final", 0)
    if not isinstance(final, int) or isinstance(final, bool) or final not in (0, 1):
        raise ValueError(f"noelle charged_attack final param must be 0 or 1, got {final!r}")
    no_limit = params.get("no_limit", 0)
    if not isinstance(no_limit, int) or isinstance(no_limit, bool) or no_limit not in (0, 1):
        raise ValueError(f"noelle charged_attack no_limit param must be 0 or 1, got {no_limit!r}")
    return bool(final), bool(no_limit)


def parse_burst_extend(params) -> int:
    for key in params:
        if key not in BURST_PARAMS:
            raise ValueError(f"Unsupported noelle burst param: {key}")
    extend = params.get("extend", C6_MAX_EXTEND_SECONDS)
    if not isinstance(extend, int) or isinstance(extend, bool):
        raise ValueError(f"noelle burst extend param must be an integer, got {extend!r}")
    return max(0, min(C6_MAX_EXTEND_SECONDS, extend))


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：大扫除防御转攻击（Extra）、二命重击伤害提升。"""
    own, member = owner(request)
    if member is None or index != own:
        return []
    state = state_of(request)
    buffs: list[Buff] = []
    if state is not None and state.burst_active and state.burst_flat_attack > 0:
        buffs.append(_buff("burst", name=BURST_NAME, flat_attack=state.burst_flat_attack, extra=True))
    if cons_of(member) >= 2:
        buffs.append(
            _buff("c2", name=C2_NAME, damage_bonus=C2_CHARGED_DAMAGE_BONUS, damage_types=("charged",))
        )
    return buffs


def _apply_geo_infusion(state: NoelleState | None, damages: list) -> list:
    """大扫除期间普攻、重击、下落攻击转为无法被附魔覆盖的岩元素伤害。"""
    if state is not None and state.burst_active:
        return [d.model_copy(update={"element": Element.GEO}) for d in damages]
    return damages


def heal_probability(member, state: NoelleState) -> float:
    if cons_of(member) >= 1 and state.burst_active:
        return C1_HEAL_CHANCE
    return DEFINITION.named_parameter("heal_chance", state.skill_level)


def _c4_explode_followup() -> FollowupAction:
    return FollowupAction(
        source_id=ID,
        skill=c4_shield_explode(),
        reason=C4_NAME,
        phase="after_cast",
    )


def cast_skill(request: ActionRequest) -> ActionEffects:
    """护心铠：造成防御力岩伤并生成持续 12 秒的岩元素护盾；四命被覆盖时先触发旧盾爆炸。"""
    own, member = owner(request)
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, NoelleState())

    followups: list[FollowupAction] = []
    if state.shield_active and member is not None and cons_of(member) >= 4:
        followups.append(_c4_explode_followup())
        record_rule("c4", True, "护心铠被新护心铠覆盖，触发四命岩元素爆炸")

    defense = resolve_member_stats(request, own)["defense"]
    absorption = (
        DEFINITION.named_parameter("shield_flat", level)
        + DEFINITION.named_parameter("shield_def_percent", level) * defense
    )
    duration = DEFINITION.named_parameter("skill_duration", level)

    state.shield_active = True
    state.skill_level = level
    state.a4_hits = 0

    record_rule("skill", True, "施放护心铠，生成岩元素护盾", level=level, absorption=absorption, duration=duration)
    return ActionEffects(
        damages=[skill_damage(level=level, level_mode="final")],
        emitted_events=[
            ShieldEvent(
                source_id=ID,
                key=SHIELD_KEY,
                element="geo",
                absorption=absorption,
                duration=duration,
                protects="active",
            )
        ],
        state_events=[StateEvent(source_id=ID, key="noelle.shield", operation="refresh", duration=duration)],
        followups=followups,
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    """大扫除：第 0 帧按非 Extra 防御力快照转化为 Extra 攻击力，造成两段岩伤并开启岩附魔。"""
    own, member = owner(request)
    level = DEFINITION.action_level(request, "combat3")
    cons = cons_of(member)
    params = getattr(request.action, "params", {}) or {}
    extend = parse_burst_extend(params) if cons >= 6 else 0

    defense = resolve_member_stats(request, own, non_extra=True)["defense"]
    ratio = DEFINITION.named_parameter("burst_def_to_atk", level)
    if cons >= 6:
        ratio += C6_EXTRA_DEF_TO_ATK

    state = request.character_states.setdefault(ID, NoelleState())
    state.burst_active = True
    state.burst_flat_attack = defense * ratio

    duration = DEFINITION.named_parameter("burst_duration", level) + BURST_EXTRA_FRAMES / 60.0 + extend
    record_rule(
        "burst",
        True,
        "施放大扫除，快照防御力转化为攻击力并开启岩元素附魔",
        level=level,
        defense=defense,
        ratio=ratio,
        flat_attack=state.burst_flat_attack,
        duration=duration,
    )
    if cons >= 6:
        record_rule("c6", True, "六命提高防御力转攻击力比例并设置延长时间", extend_seconds=extend)

    return ActionEffects(
        damages=[
            burst_damage(level=level, level_mode="final"),
            burst_skill_damage(level=level, level_mode="final"),
        ],
        state_events=[StateEvent(source_id=ID, key="noelle.burst", operation="refresh", duration=duration)],
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    state = state_of(request)
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        damages = [factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        return ActionEffects(damages=_apply_geo_infusion(state, damages))
    if key == "charged_attack":
        params = getattr(request.action, "params", {}) or {}
        final, _ = parse_charged_params(params)
        level = DEFINITION.action_level(request, "combat1")
        if final:
            damages = [charged_attack_final(level=level, level_mode="final")]
        else:
            damages = [
                charged_attack(level=level, level_mode="final"),
                charged_attack_final(level=level, level_mode="final"),
            ]
        return ActionEffects(damages=_apply_geo_infusion(state, damages))
    if key == "skill":
        return cast_skill(request)
    if key == "burst":
        return cast_burst(request)
    if key == "c4_shield_explode":
        return ActionEffects(damages=[c4_shield_explode()])
    raise ValueError(f"Unsupported noelle action: {key}")


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """护心铠存在期间，诺艾尔普攻或重击命中按概率治疗全队。"""
    state = state_of(request)
    _, member = owner(request)
    skill = resolution.skill
    if (
        state is None
        or member is None
        or not state.shield_active
        or not is_caster(request)
        or not context.hit
        or skill.source is None
        or skill.source.character_id != ID
    ):
        return
    if skill.damage_type not in ("normal", "charged"):
        return

    prob = heal_probability(member, state)
    hit_input = context.character_inputs.get(ID)
    if isinstance(hit_input, NoelleHitInputs) and hit_input.heal_triggered is not None:
        triggered = hit_input.heal_triggered
    else:
        triggered = prob >= 1.0

    if not triggered:
        record_rule("skill_heal", False, "护心铠命中治疗未触发", probability=prob)
        return

    level = state.skill_level
    effects.healings.append(
        HealingEffect(
            target="party",
            healing=Healing(
                name=SKILL_NAME,
                scaling_stat=ScalingStat.DEFENSE,
                multiplier=DEFINITION.named_parameter("heal_def_percent", level) * 100,
                flat=DEFINITION.named_parameter("heal_flat", level),
            ),
        )
    )
    record_rule("skill_heal", True, "护心铠期间普攻/重击命中治疗全队", probability=prob, damage_type=skill.damage_type)


def on_health_events(request: ActionRequest, events, effects: ActionEffects) -> None:
    """突破一「全心全意」：诺艾尔在后台且当前场上角色生命值低于 30% 时生成 400% 防御力护盾（60 秒冷却）。"""
    own, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1 or own == request.active_index:
        return
    if state.a1_icd_active:
        return
    active_id = request.party[request.active_index].character.id
    active_event = next(
        (
            e
            for e in events
            if e.target_id == active_id
            and e.maximum > 0
            and (e.after / e.maximum) < A1_HP_THRESHOLD
        ),
        None,
    )
    if active_event is None:
        return

    defense = resolve_member_stats(request, own)["defense"]
    absorption = A1_DEF_RATIO * defense
    state.a1_icd_active = True
    effects.emitted_events.append(
        ShieldEvent(
            source_id=ID,
            key=A1_SHIELD_KEY,
            element="geo",
            absorption=absorption,
            duration=A1_DURATION,
            protects="active",
        )
    )
    effects.state_events.append(
        StateEvent(source_id=ID, key="noelle.a1_icd", operation="refresh", duration=A1_COOLDOWN)
    )
    record_rule("a1", True, "突破一自动生成护盾", absorption=absorption, duration=A1_DURATION)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """护心铠结束或被击破：更新状态，四命造成 400% 攻击力岩元素范围伤害。"""
    state = state_of(request)
    _, member = owner(request)
    if not isinstance(event, ShieldEndEvent) or event.source_id != ID or event.key != SHIELD_KEY or state is None:
        return
    state.shield_active = False
    if member is not None and cons_of(member) >= 4:
        effects.followups.append(_c4_explode_followup())
        record_rule("c4", True, f"护心铠因 {event.reason} 结束，触发四命岩元素爆炸", reason=event.reason)


def expire_shield(request: ActionRequest) -> ActionEffects:
    """显式接口：护心铠到期，更新状态并在四命时返回四命爆炸伤害。"""
    effects = ActionEffects()
    on_event(
        request,
        ShieldEndEvent(source_id=ID, key=SHIELD_KEY, reason="expired"),
        effects,
    )
    if effects.followups:
        effects.damages.append(c4_shield_explode())
        effects.followups.clear()
    return effects


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == "shield":
        if state.shield_active:
            state.shield_active = False
            record_rule("skill", True, "护心铠状态结束")
    elif key == "burst":
        if state.burst_active:
            state.burst_active = False
            state.burst_flat_attack = 0.0
            record_rule("burst", True, "大扫除状态结束")
    elif key == "a1_icd":
        state.a1_icd_active = False
