"""重云：灵刃·重华叠霜（冰附魔领域）、灵刃·云开星落、突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/chongyun.json、constellations/chongyun.json；
帧数、快照时机、附着量、ICD 与产球参考 gcsim internal/characters/chongyun/。
重击在 gcsim 中未实现，按帧战斗使用暂定帧；突破三（探索派遣）不模拟。
四命能量回复按本地描述为 1 点（gcsim 代码为 2 点）。
"""
from enka.enums.gi import Element
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    a4_blade,
    burst_blade,
    c1_blade,
    charged_attack,
    charged_attack_final,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill,
)
from .definition import (
    A4_CRYO_SHRED,
    A4_NAME,
    A4_SHRED_DURATION,
    BURST_BLADES,
    BURST_BLADES_C6,
    BURST_NAME,
    C1_BLADES,
    C1_NAME,
    C4_ENERGY,
    C4_ICD,
    C4_NAME,
    C6_BURST_DMG_BONUS,
    C6_NAME,
    CHARACTER_ID,
    CRYO_AURAS,
    DEFINITION,
    FIELD_DURATION,
    MELEE_WEAPONS,
    SKILL_NAME,
)
from .models import ChongyunState

ID = CHARACTER_ID
SOURCE = "character:chongyun"
INFUSION_DAMAGE_TYPES = ("normal", "charged", "plunge")
EXPIRY_KEYS = frozenset(("field", "infusion", "c4_icd"))

BASIC_ATTACKS = {
    "normal_attack_1": (normal_attack_1,),
    "normal_attack_2": (normal_attack_2,),
    "normal_attack_3": (normal_attack_3,),
    "normal_attack_4": (normal_attack_4,),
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


def state_of(request: ActionRequest) -> ChongyunState | None:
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
        request.character_states.setdefault(ID, ChongyunState())


def a4_shred_effect() -> AppliedEffect:
    """突破四「追冰剑诀」：降低被击中敌人 10% 冰元素抗性，持续 8 秒。"""
    return AppliedEffect(
        effect_id="chongyun.a4_shred",
        source_id=ID,
        target="enemy",
        duration=A4_SHRED_DURATION,
        origin=_origin("a4"),
        buff=_buff("a4", name=A4_NAME, elemental_resistance_shred={Element.CRYO: A4_CRYO_SHRED}),
    )


def member_in_field(request: ActionRequest, state: ChongyunState, member_id: int) -> bool:
    """判断指定角色此刻是否享有重华叠霜领域效果（按帧看残留名单，显式另含激活期间当前场上角色）。"""
    if member_id in state.infused_members:
        return True
    if not state.battle_managed and state.field_active:
        return request.party[request.active_index].character.id == member_id
    return False


def cast_skill(request: ActionRequest) -> ActionEffects:
    """灵刃·重华叠霜：造成 2U 冰伤并展开 10 秒重华叠霜领域。"""
    _, member = owner(request)
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, ChongyunState())

    followups: list[FollowupAction] = []
    state_events: list[StateEvent] = []
    if not state.battle_managed:
        if state.field_active and member is not None and member.character.ascension >= 4:
            followups.append(
                FollowupAction(
                    source_id=ID,
                    skill=a4_blade(level=state.field_level, level_mode="final"),
                    reason=A4_NAME,
                    phase="after_cast",
                )
            )
            record_rule("a4", True, f"{A4_NAME}：重放战技替换旧领域，唤出灵刃", level=state.field_level)
        state.field_active = True
        state.field_level = level
        active_id = request.party[request.active_index].character.id
        if active_id not in state.infused_members:
            state.infused_members.append(active_id)
        state_events.append(
            StateEvent(source_id=ID, key="chongyun.field", operation="refresh", duration=FIELD_DURATION)
        )

    record_rule("skill", True, f"施放{SKILL_NAME}，展开重华叠霜领域", level=level, duration=FIELD_DURATION)
    return ActionEffects(
        damages=[skill(level=level, level_mode="final")],
        followups=followups,
        state_events=state_events,
    )


def cast_burst(request: ActionRequest) -> ActionEffects:
    """灵刃·云开星落：召唤 3 柄（六命 4 柄）巨大灵刃，每柄独立 1U 冰伤。"""
    _, member = owner(request)
    level = DEFINITION.action_level(request, "combat3")
    cons = cons_of(member) if member is not None else 0
    blades = BURST_BLADES_C6 if cons >= 6 else BURST_BLADES
    record_rule("burst", True, f"施放{BURST_NAME}", level=level, blades=blades)
    if cons >= 6:
        record_rule("c6", True, f"{C6_NAME}：额外召唤一柄灵刃", blades=blades)
    return ActionEffects(
        damages=[burst_blade(level=level, level_mode="final") for _ in range(blades)]
    )


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        effects = ActionEffects(
            damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]]
        )
        if key == "normal_attack_4" and cons >= 1:
            effects.followups.extend(
                FollowupAction(
                    source_id=ID,
                    skill=c1_blade(),
                    reason=C1_NAME,
                    phase="after_cast",
                )
                for _ in range(C1_BLADES)
            )
            record_rule("c1", True, f"{C1_NAME}：第四段普攻释放 {C1_BLADES} 道冰之刃", blades=C1_BLADES)
        return effects
    if key == "skill":
        return cast_skill(request)
    if key == "a4_blade":
        level = DEFINITION.action_level(request, "combat2")
        return ActionEffects(damages=[a4_blade(level=level, level_mode="final")])
    if key == "burst":
        return cast_burst(request)
    if key == "c1_blade":
        return ActionEffects(damages=[c1_blade()])
    raise ValueError(f"Unsupported chongyun action: {key}")


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """领域冰元素附魔（优先级低于班尼特六命、高于刻晴）与六命低血量爆发增伤。"""
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return

    attacker = request.party[request.caster_index]
    atk_skill = resolution.skill
    if (
        atk_skill.element == Element.NONE
        and atk_skill.reaction_damage is None
        and atk_skill.damage_type in INFUSION_DAMAGE_TYPES
        and atk_skill.source is not None
        and atk_skill.source.character_id == attacker.character.id
        and read_character_weapon_type(attacker.character.id, name=attacker.character.name) in MELEE_WEAPONS
        and member_in_field(request, state, attacker.character.id)
    ):
        resolution.skill = atk_skill.model_copy(update={"element": Element.CRYO})
        record_rule("infusion", True, "重华叠霜领域内的近战角色获得冰元素附魔", target=attacker.character.id)

    if (
        cons_of(member) >= 6
        and attacker.character.id == ID
        and resolution.skill.source is not None
        and resolution.skill.source.character_id == ID
        and resolution.skill.source.key == "burst_blade"
    ):
        inputs = request.character_inputs.get(ID)
        if inputs is not None and getattr(inputs, "enemy_lower_hp_ratio", False):
            resolution.buffs.append(_buff("c6", name=C6_NAME, damage_bonus=C6_BURST_DMG_BONUS))
            record_rule("c6", True, f"{C6_NAME}：敌人生命值百分比低于重云，爆发伤害提高 15%", bonus=C6_BURST_DMG_BONUS)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """突破四追冰剑诀减冰抗、四命命中受冰影响敌人恢复 1 点能量（2 秒冷却）。"""
    if not context.hit:
        return
    own, member = owner(request)
    state = state_of(request)
    if member is None or state is None or request.caster_index != own:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return

    if source.key == "a4_blade" and member.character.ascension >= 4:
        effects.applied_effects.append(a4_shred_effect())
        record_rule("a4", True, f"{A4_NAME}：灵刃命中降低敌人 10% 冰元素抗性", shred=A4_CRYO_SHRED, duration=A4_SHRED_DURATION)

    if cons_of(member) >= 4 and request.active_index == own:
        auras = set(context.auras_after_hit or ())
        if CRYO_AURAS & auras:
            hit_input = context.character_inputs.get(ID)
            ready = hit_input.c4_ready if (hit_input is not None and hit_input.c4_ready is not None) else state.c4_ready
            if ready:
                if not state.battle_managed:
                    state.c4_ready = False
                effects.energy_events.append(
                    EnergyEvent(
                        kind="direct_energy",
                        source_id=ID,
                        target_id=ID,
                        amount=C4_ENERGY,
                        reason=C4_NAME,
                    )
                )
                effects.state_events.append(
                    StateEvent(source_id=ID, key="chongyun.c4_icd", operation="refresh", duration=C4_ICD)
                )
                record_rule("c4", True, f"{C4_NAME}：命中受冰元素影响的敌人，恢复 {C4_ENERGY:g} 点能量", energy=C4_ENERGY)
            else:
                record_rule("c4", False, f"{C4_NAME}处于冷却中")


def expire_chongyun(request: ActionRequest, key: str) -> ActionRequest:
    """显式接口：结束指定状态并返回新请求（field / infusion / c4_icd）。"""
    request = request.model_copy(deep=True)
    expire_in_place(request, key)
    return request


def expire_in_place(request: ActionRequest, key: str) -> None:
    if key not in EXPIRY_KEYS:
        raise ValueError(f"Unknown chongyun expiry key: {key}")
    state = state_of(request)
    if state is None:
        return
    if key == "field":
        if state.field_active:
            state.field_active = False
            record_rule("skill", True, "重华叠霜领域消失")
    elif key == "infusion":
        if state.infused_members:
            state.infused_members.clear()
            record_rule("infusion", True, "重华叠霜领域残留附魔结束")
    elif key == "c4_icd":
        state.c4_ready = True
