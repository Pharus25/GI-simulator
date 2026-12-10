"""丽莎：动作效果、引雷层数、苍雷、蔷薇的雷光与命座天赋规则。

规则来源：genshin-db ChineseSimplified/talents/lisa.json、constellations/lisa.json；
命中帧、附着 ICD、产球、锁面板时机与前摇缩短参考 gcsim。
二命抗打断、四命多目标额外闪电与生活天赋（药剂通识）当前引擎不模拟，仅保留注释与机制说明。
"""
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_initial,
    discharge_tick,
    cast_discharge_tick,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill_hold_0,
    skill_hold_1,
    skill_hold_2,
    skill_hold_3,
    skill_press,
)
from .definition import (
    A1_NAME,
    A4_DEFENSE_SHRED,
    A4_DURATION_SECONDS,
    A4_NAME,
    BURST_INTERVAL_SECONDS,
    BURST_NAME,
    C1_ENERGY_PER_TARGET,
    C1_NAME,
    C2_DEFENSE_PERCENT,
    C2_DURATION_SECONDS,
    C2_NAME,
    CHARACTER_ID,
    DEFINITION,
    MAX_CONDUCTIVE_STACKS,
    SKILL_NAME,
)
from .models import LisaState

ID = CHARACTER_ID
SOURCE = "character:lisa"
BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
    "normal_attack_4": (normal_attack_4,),
    "charged_attack": (charged_attack,),
    "plunge_collision": (plunge_collision,),
    "low_plunge": (low_plunge,),
    "high_plunge": (high_plunge,),
}
SKILL_HOLD_FACTORIES = (skill_hold_0, skill_hold_1, skill_hold_2, skill_hold_3)


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def is_caster(request):
    return request.party[request.caster_index].character.id == ID


def record_rule(key, applied, message, **details):
    """仅在业务规则判断之后记录实际效果；不将阶段调用视为触发。"""
    from gi_simulator.engine.action_log import emit_trace
    emit_trace("character_mechanism", SOURCE, message, mechanism_id=f"{SOURCE}.{key}",
               status="triggered" if applied else "skipped", owner_id=ID, **details)


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.{rule}", owner_id=ID)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, LisaState())


def cast_skill_press(request: ActionRequest) -> ActionEffects:
    """苍雷·点按：造成雷元素伤害，命中时为敌人施加 1 层引雷（不产球）。"""
    level = DEFINITION.action_level(request, "combat2")
    record_rule("skill_press", True, f"施放{SKILL_NAME}·点按", level=level)
    return ActionEffects(damages=[skill_press(level=level, level_mode="final")])


def cast_skill_hold(request: ActionRequest) -> ActionEffects:
    """苍雷·长按：按引雷层数造成雷元素范围伤害；二命提供 25% 防御力加成。"""
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, LisaState())
    stacks = min(max(state.conductive_stacks, 0), MAX_CONDUCTIVE_STACKS)
    effects = ActionEffects(damages=[SKILL_HOLD_FACTORIES[stacks](level=level, level_mode="final")])
    owner_index, member = owner(request)
    if member is not None and cons_of(member) >= 2:
        effects.applied_effects.append(AppliedEffect(
            source_id=ID,
            effect_id="lisa.c2",
            target="member",
            target_index=owner_index,
            duration=C2_DURATION_SECONDS,
            origin=_origin("c2"),
            buff=_buff("c2", name=C2_NAME, defense_percent=C2_DEFENSE_PERCENT),
        ))
        record_rule("c2", True, f"{C2_NAME}：长按{SKILL_NAME}提升防御力",
                    defense_percent=C2_DEFENSE_PERCENT, duration=C2_DURATION_SECONDS)
    record_rule("skill_hold", True, f"施放{SKILL_NAME}·长按", level=level, stacks=stacks)
    return effects


def cast_burst(request: ActionRequest) -> ActionEffects:
    """蔷薇的雷光：召唤雷光造成初始伤害，并周期性放电攻击敌人。"""
    level = DEFINITION.action_level(request, "combat3")
    duration = DEFINITION.named_parameter("burst_duration", level)
    effects = ActionEffects(
        damages=[burst_initial()],
        periodic_effects=[
            PeriodicEffect(
                effect_id="lisa.discharge_tick",
                source_id=ID,
                name=f"{BURST_NAME}·放电",
                target="enemy",
                duration=duration,
                action=cast_discharge_tick(level=level, level_mode="final"),
                interval=BURST_INTERVAL_SECONDS,
                snapshot=True,
            ),
        ],
    )
    record_rule("burst", True, f"施放{BURST_NAME}", level=level, duration=duration)
    return effects


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]])
    if key == "skill":
        if request.action.params.get("hold", 0):
            return cast_skill_hold(request)
        return cast_skill_press(request)
    if key == "skill_hold":
        return cast_skill_hold(request)
    if key == "burst":
        return cast_burst(request)
    if key == "discharge_tick":
        level = DEFINITION.action_level(request, "combat3")
        return ActionEffects(damages=[discharge_tick(level=level, level_mode="final")])
    raise ValueError(f"Unsupported lisa action: {key}")


def on_hit_effects(request, resolution, context, effects):
    """命中后处理：点按/重击叠引雷、长按消耗引雷与一命回能、爆发放电触发突破四降防。"""
    if not is_caster(request):
        return
    source = getattr(resolution.skill, "source", None)
    source_key = getattr(source, "key", "") if source is not None else ""
    if not source_key:
        return
    owner_index, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, LisaState())

    if source_key == "skill_press":
        if request.active_index == owner_index and state.conductive_stacks < MAX_CONDUCTIVE_STACKS:
            state.conductive_stacks += 1
            record_rule("skill_press", True, f"{SKILL_NAME}点按命中叠加引雷", stacks=state.conductive_stacks)
        return

    if source_key == "charged_attack":
        if member.character.ascension >= 1 and state.conductive_stacks < MAX_CONDUCTIVE_STACKS:
            state.conductive_stacks += 1
            record_rule("a1", True, f"{A1_NAME}：重击命中叠加引雷", stacks=state.conductive_stacks)
        return

    if source_key.startswith("skill_hold_"):
        consumed = state.conductive_stacks
        state.conductive_stacks = 0
        record_rule("skill_hold", True, f"{SKILL_NAME}长按命中清除引雷", consumed_stacks=consumed)
        if cons_of(member) >= 1 and not state.battle_managed:
            effects.energy_events.append(EnergyEvent(
                kind="direct_energy",
                source_id=ID,
                target_id=ID,
                amount=C1_ENERGY_PER_TARGET,
                reason=C1_NAME,
            ))
            record_rule("c1", True, f"{C1_NAME}：长按命中恢复能量", energy=C1_ENERGY_PER_TARGET)
        return

    if source_key == "discharge_tick" and member.character.ascension >= 4:
        effects.applied_effects.append(AppliedEffect(
            source_id=ID,
            effect_id="lisa.a4",
            target="enemy",
            duration=A4_DURATION_SECONDS,
            origin=_origin("a4"),
            buff=_buff("a4", name=A4_NAME, defense_shred=A4_DEFENSE_SHRED),
        ))
        record_rule("a4", True, f"{A4_NAME}：放电命中降低敌人防御力",
                    defense_shred=A4_DEFENSE_SHRED, duration=A4_DURATION_SECONDS)
