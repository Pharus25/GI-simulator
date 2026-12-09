"""烟绯：火漆制印、丹书立约、凭此结契、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/yanfei.json、constellations/yanfei.json；
帧数、前摇缩减、投射物延迟、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/yanfei/。
体力消耗降低（普通丹火印与一命）、一命抗打断与突破三探索天赋在战斗模拟中不建模。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import Element, ShieldEvent, StateEvent
from .actions import (
    a4_blazing_eye,
    burst_damage,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_damage,
)
from .definition import (
    A1_DURATION,
    A1_NAME,
    A1_PYRO_BONUS_PER_SEAL,
    A4_NAME,
    BASE_MAX_SEALS,
    BURST_DURATION,
    BURST_NAME,
    C2_CRIT_RATE_BONUS,
    C2_NAME,
    C4_NAME,
    C4_SHIELD_DURATION,
    C4_SHIELD_HP_PERCENT,
    C4_SHIELD_KEY,
    C6_EXTRA_SEALS,
    CHARACTER_ID,
    DEFINITION,
    NORMAL_TRAVEL_DEFAULT,
    SCARLET_BRILLIANCE_NAME,
    SEAL_DURATION,
    SEAL_NAME,
    SKILL_NAME,
    TRAVEL_PARAMS,
)
from .models import YanfeiState

ID = CHARACTER_ID
SOURCE = "character:yanfei"
EXPIRY_KEYS = frozenset(("seals", "a1", "burst"))

NORMALS = frozenset(("normal_attack_1", "normal_attack_2", "normal_attack_3"))
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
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


def state_of(request: ActionRequest) -> YanfeiState | None:
    return request.character_states.get(ID)


def max_seals(member) -> int:
    return BASE_MAX_SEALS + (C6_EXTRA_SEALS if cons_of(member) >= 6 else 0)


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
        request.character_states.setdefault(ID, YanfeiState())


def parse_travel(params: dict[str, int]) -> int:
    unknown = set(params) - TRAVEL_PARAMS
    if unknown:
        raise ValueError(f"Yanfei attack does not accept parameters: {', '.join(sorted(unknown))}")
    travel = params.get("travel", NORMAL_TRAVEL_DEFAULT)
    if type(travel) is not int or travel < 0:
        raise ValueError("Yanfei travel must be a nonnegative integer")
    return travel


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：突破一火元素伤害加成与爆发「灼灼」重击伤害加成。"""
    own, member = owner(request)
    if member is None or index != own:
        return []
    state = state_of(request)
    if state is None:
        return []

    buffs: list[Buff] = []
    if member.character.ascension >= 1 and state.a1_stacks > 0:
        buffs.append(
            _buff(
                "a1",
                name=A1_NAME,
                elemental_damage_bonus={Element.PYRO: state.a1_stacks * A1_PYRO_BONUS_PER_SEAL},
            )
        )
    if state.burst_active:
        bonus = DEFINITION.named_parameter("burst_charged_bonus", state.burst_level) * 100.0
        buffs.append(
            _buff(
                "burst",
                name=SCARLET_BRILLIANCE_NAME,
                damage_bonus=bonus,
                damage_types=("charged",),
            )
        )
    return buffs


def cast_charged_attack(request: ActionRequest) -> ActionEffects:
    """重击：消耗全部丹火印按层数结算倍率，并在解锁突破一时刷新火元素伤害加成。"""
    _, member = owner(request)
    if member is None:
        raise ValueError("Yanfei must belong to party")
    state = state_of(request)
    if state is None:
        state = YanfeiState()
        request.character_states[ID] = state

    seals = min(state.seal_count, max_seals(member))
    level = DEFINITION.action_level(request, "combat1")
    state_events: list[StateEvent] = []

    if state.seal_count > 0:
        state.seal_count = 0
        state_events.append(StateEvent(source_id=ID, key="yanfei.seals", operation="clear"))

    if member.character.ascension >= 1:
        state.a1_stacks = seals
        if seals > 0:
            state_events.append(
                StateEvent(source_id=ID, key="yanfei.a1", operation="refresh", duration=A1_DURATION)
            )
            record_rule(
                "a1",
                True,
                f"{A1_NAME}：消耗 {seals} 枚{SEAL_NAME}，火元素伤害加成 +{seals * A1_PYRO_BONUS_PER_SEAL:.0f}%",
                seals=seals,
                duration=A1_DURATION,
            )
        else:
            state_events.append(StateEvent(source_id=ID, key="yanfei.a1", operation="clear"))

    record_rule("charged_attack", True, f"施放重击，消耗 {seals} 枚{SEAL_NAME}", seals=seals, level=level)
    return ActionEffects(
        damages=[charged_attack(seals, level=level, level_mode="final")],
        state_events=state_events,
    )


def cast_skill(request: ActionRequest) -> ActionEffects:
    """丹书立约：造成火元素范围伤害，命中后赋予最大数量丹火印。"""
    level = DEFINITION.action_level(request, "combat2")
    record_rule("skill", True, f"施放{SKILL_NAME}", level=level)
    return ActionEffects(damages=[skill_damage(level=level, level_mode="final")])


def cast_burst(request: ActionRequest) -> ActionEffects:
    """凭此结契：造成火元素范围伤害，开启「灼灼」状态并在 4 命时生成火元素护盾。"""
    _, member = owner(request)
    if member is None:
        raise ValueError("Yanfei must belong to party")
    state = state_of(request)
    if state is None:
        state = YanfeiState()
        request.character_states[ID] = state

    level = DEFINITION.action_level(request, "combat3")
    cons = cons_of(member)
    state.burst_active = True
    state.burst_level = level

    emitted_events: list[ShieldEvent] = []
    if cons >= 4:
        max_hp = resolve_member_stats(request, request.caster_index)["hp"]
        absorption = max_hp * C4_SHIELD_HP_PERCENT
        emitted_events.append(
            ShieldEvent(
                source_id=ID,
                key=C4_SHIELD_KEY,
                element="pyro",
                absorption=absorption,
                duration=C4_SHIELD_DURATION,
                protects="active",
            )
        )
        record_rule("c4", True, f"{C4_NAME}：生成 45% 生命值上限火元素护盾", absorption=absorption)

    record_rule("burst", True, f"施放{BURST_NAME}，开启{SCARLET_BRILLIANCE_NAME}", level=level, duration=BURST_DURATION)
    return ActionEffects(
        damages=[burst_damage(level=level, level_mode="final")],
        emitted_events=emitted_events,
        state_events=[
            StateEvent(source_id=ID, key="yanfei.burst", operation="refresh", duration=BURST_DURATION)
        ],
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(
            damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        )
    if key == "charged_attack":
        return cast_charged_attack(request)
    if key == "skill":
        return cast_skill(request)
    if key == "burst":
        return cast_burst(request)
    if key == "a4_blazing_eye":
        return ActionEffects(damages=[a4_blazing_eye()])
    raise ValueError(f"Unsupported yanfei action: {key}")


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """二命「最终解释权」：对生命值低于 50% 的敌人重击暴击率提高 20%。"""
    own, member = owner(request)
    if member is None or cons_of(member) < 2 or not is_caster(request):
        return
    if resolution.skill.damage_type != "charged":
        return
    inputs = request.character_inputs.get(ID)
    if inputs is None or not getattr(inputs, "enemy_below_half_hp", False):
        return
    resolution.buffs.append(_buff("c2", name=C2_NAME, crit_rate=C2_CRIT_RATE_BONUS))
    record_rule("c2", True, f"{C2_NAME}：敌人生命值低于 50%，重击暴击率 +{C2_CRIT_RATE_BONUS:.0f}%")


def _grant_seals(state: YanfeiState, member, amount: int, effects: ActionEffects, reason: str) -> None:
    cap = max_seals(member)
    state.seal_count = min(cap, state.seal_count + amount)
    effects.state_events.append(
        StateEvent(source_id=ID, key="yanfei.seals", operation="refresh", duration=SEAL_DURATION)
    )
    record_rule("seals", True, f"{reason}，当前{SEAL_NAME} {state.seal_count}/{cap} 枚", seals=state.seal_count)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """普攻/战技/爆发命中获得丹火印；重击暴击触发突破四「法兽灼眼」。"""
    own, member = owner(request)
    state = state_of(request)
    skill = resolution.skill
    if (
        member is None
        or state is None
        or not is_caster(request)
        or not context.hit
        or skill.source is None
        or skill.source.character_id != ID
    ):
        return

    comp = skill.source.key
    if comp in NORMALS:
        if request.active_index == own:
            _grant_seals(state, member, 1, effects, "普通攻击命中")
    elif comp in ("skill", "burst"):
        _grant_seals(state, member, max_seals(member), effects, f"{SKILL_NAME if comp == 'skill' else BURST_NAME}命中")
    elif comp.startswith("charged_attack_"):
        if member.character.ascension >= 4 and context.critical and request.active_index == own:
            effects.followups.append(
                FollowupAction(
                    source_id=ID,
                    skill=a4_blazing_eye(),
                    reason=A4_NAME,
                    phase="after_hit",
                )
            )
            record_rule("a4", True, f"{A4_NAME}：重击暴击，追加火元素范围伤害")


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == "seals":
        if state.seal_count > 0:
            state.seal_count = 0
            record_rule("seals", True, f"{SEAL_NAME}持续时间结束")
    elif key == "a1":
        if state.a1_stacks > 0:
            state.a1_stacks = 0
            record_rule("a1", True, f"{A1_NAME}效果结束")
    elif key == "burst":
        if state.burst_active:
            state.burst_active = False
            record_rule("burst", True, f"{SCARLET_BRILLIANCE_NAME}状态结束")
    else:
        raise ValueError(f"Unknown yanfei expiry key: {key}")
