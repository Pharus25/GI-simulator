"""卡维：动作效果与规则。"""
from enka.enums.gi import Element

from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    burst_initial, charged_attack, charged_attack_final, high_plunge, light, low_plunge, normal_attack_1,
    normal_attack_2, normal_attack_3, normal_attack_4, plunge_collision, skill_scan,
)
from .definition import (
    A1_HEAL_EM_PERCENT, A1_NAME, A4_MASTERY_PER_STACK, A4_MAX_STACKS, A4_NAME, BURST_NAME, C1_DURATION,
    C1_INCOMING_HEALING, C1_NAME, C4_CORE_BONUS, C4_NAME, C6_NAME, CHARACTER_ID as ID, DEFINITION,
    INFUSION_DAMAGE_TYPES,
)
from .models import KavehState

SOURCE = "character:kaveh"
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


def record_rule(rule: str, triggered: bool, reason: str, **details) -> None:
    emit_trace("character_rule", SOURCE, mechanism_id=f"{SOURCE}.{rule}", triggered=triggered, reason=reason, **details)


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> KavehState:
    existing = request.character_states.get(ID)
    if not isinstance(existing, KavehState):
        existing = request.character_states[ID] = KavehState()
    return existing


def initialize_state(request: ActionRequest) -> None:
    if owner(request)[1] is not None:
        state_of(request)


def _origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f"{SOURCE}.{rule}", owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def c1_effect(index: int) -> AppliedEffect:
    """一命：受治疗加成 +25%，持续 3 秒。"""
    return AppliedEffect(source_id=ID, effect_id="kaveh.c1", target="member", target_index=index, duration=C1_DURATION,
                         origin=_origin("c1"), buff=_buff("c1", name=C1_NAME, incoming_healing_bonus=C1_INCOMING_HEALING))


def a1_healing() -> HealingEffect:
    return HealingEffect(target="caster", healing=Healing(name=f"{A1_NAME} · 治疗", scaling_stat="elemental_mastery",
                                                          multiplier=A1_HEAL_EM_PERCENT))


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]])
    state = state_of(request)
    if key == "skill":
        level = DEFINITION.action_level(request, "combat2")
        effects = ActionEffects(damages=[skill_scan(level=level, level_mode="final")])
        if cons_of(member) >= 1 and not state.battle_managed:  # 按帧战斗在第 33 帧由适配器施加
            effects.applied_effects.append(c1_effect(request.caster_index))
        return effects
    if key == "burst":
        level = DEFINITION.action_level(request, "combat3")
        events = []
        if not state.battle_managed:  # 按帧战斗在命中帧由适配器开启
            state.burst_active, state.burst_level, state.mastery_stacks = True, level, 0
            events.append(StateEvent(source_id=ID, key="kaveh.burst", operation="refresh",
                                     duration=DEFINITION.named_parameter("burst_duration", level)))
        return ActionEffects(damages=[burst_initial(level=level, level_mode="final")], state_events=events)
    if key == "light":
        if cons_of(member) < 6:
            raise ValueError(f"{C6_NAME} 需要 6 命")
        return ActionEffects(damages=[light()])
    raise ValueError(f"Unsupported kaveh action: {key}")


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """突破四：繁绘隅穹期间按层数提升元素精通。"""
    state = request.character_states.get(ID)
    if (request.party[index].character.id != ID or not isinstance(state, KavehState)
            or not state.burst_active or not state.mastery_stacks):
        return []
    return [_buff("a4", name=A4_NAME, elemental_mastery=A4_MASTERY_PER_STACK * state.mastery_stacks)]


def own_basic_attack(skill) -> bool:
    return (skill.reaction_damage is None and skill.source is not None and skill.source.character_id == ID
            and skill.damage_type in INFUSION_DAMAGE_TYPES)


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """繁绘隅穹期间普攻、重击、下落攻击转为草元素伤害。"""
    state = request.character_states.get(ID)
    skill = resolution.skill
    if (request.party[request.caster_index].character.id != ID or not isinstance(state, KavehState)
            or not state.burst_active or not own_basic_attack(skill) or skill.element != Element.NONE):
        return
    resolution.skill = skill.model_copy(update={"element": Element.DENDRO})
    record_rule("burst_infusion", True, f"{BURST_NAME}：攻击转为草元素伤害")


def add_mastery_stack(request: ActionRequest) -> bool:
    """突破四：命中后叠加一层（按帧战斗由适配器限频）。"""
    state = state_of(request)
    _, member = owner(request)
    if not state.burst_active or member.character.ascension < 4 or state.mastery_stacks >= A4_MAX_STACKS:
        return False
    state.mastery_stacks += 1
    record_rule("a4", True, f"{A4_NAME}：命中叠层", stacks=state.mastery_stacks)
    return True


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if (context.hit and own_basic_attack(resolution.skill) and request.party[request.caster_index].character.id == ID
            and not state_of(request).battle_managed):
        add_mastery_stack(request)


def prepare_reaction_damage(request: ActionRequest, damage, effects: ActionEffects) -> None:
    """草原核（含丰穰之核）迸发：繁绘隅穹的全队增伤与四命对自己触发的草原核的增伤。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    if member is None or damage.reaction != Reaction.BLOOM:
        return
    bonuses = []
    if isinstance(state, KavehState) and state.burst_active:
        bonuses.append(("burst_core_bonus", BURST_NAME,
                        DEFINITION.named_parameter("core_damage_bonus", state.burst_level) * 100, None))
    if cons_of(member) >= 4:
        bonuses.append(("c4", C4_NAME, C4_CORE_BONUS, ID))
    for contribution in damage.contributors:
        for rule, name, bonus, only in bonuses:
            if only is None or contribution.source_id == only:
                contribution.modifiers.append(ReactionModifier(
                    name=name, origin=_origin(rule), reactions={Reaction.BLOOM}, damage_bonus=bonus))


def on_reaction_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """突破一：草原核迸发与烈绽放波及在场的卡维时治疗自己（按帧战斗由适配器限频并结算）。"""
    _, member = owner(request)
    if (member is None or member.character.ascension < 1 or request.party[request.active_index].character.id != ID
            or event.result.breakdown.reaction not in (Reaction.BLOOM, Reaction.BURGEON)):
        return
    effects.state_events.append(StateEvent(source_id=ID, key="kaveh.a1", operation="activate"))


def expire_kaveh(request: ActionRequest) -> ActionRequest:
    """显式接口：结束繁绘隅穹并返回新请求。"""
    request = request.model_copy(deep=True)
    expire_in_place(request)
    return request


def expire_in_place(request: ActionRequest) -> bool:
    state = request.character_states.get(ID)
    if not isinstance(state, KavehState) or not state.burst_active:
        return False
    state.burst_active, state.mastery_stacks = False, 0
    return True
