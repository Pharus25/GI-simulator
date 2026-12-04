"""芭芭拉：动作效果、歌声之环、治疗与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/barbara.json、constellations/barbara.json；
命中帧、水珠数量、前摇缩短及部分触发条件参考 gcsim。
突破一（体力消耗降低 12%）与六命（后台队友倒下复苏）当前引擎不模拟，仅保留常量与注释。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, HealingEffect, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.healing import Healing
from .actions import (cast_melody_tick, cast_self_tick, charged_attack, high_plunge, low_plunge, melody_tick,
                      normal_attack_1, normal_attack_2, normal_attack_3, normal_attack_4, plunge_collision,
                      skill_droplet)
from .definition import (BURST_NAME, C2_HYDRO_BONUS, C2_NAME, C4_ENERGY, C4_MAX_ENERGY_PER_CA, C4_NAME,
                         CHARACTER_ID, DEFINITION, MELODY_LOOP_NAME, SKILL_DROPLET_COUNT, SKILL_HIT_HEAL_CHARGED_MULT,
                         SKILL_NAME)
from .models import BarbaraState

ID = CHARACTER_ID
SOURCE = "character:barbara"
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
EXPIRY_KEYS = ("melody_loop",)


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


def _buff(rule, **fields):
    return register_buff_source(Buff(**fields), SOURCE, f"{SOURCE}.{rule}", owner_id=ID)


def initialize_state(request):
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, BarbaraState())


def collect_buffs(request, index):
    """二命：歌声之环持续期间，当前场上自己的角色获得 15% 水元素伤害加成。只读查询。"""
    _, member = owner(request)
    state = request.character_states.get(ID)
    if (member is None or state is None or not state.melody_loop_active
            or cons_of(member) < 2 or index != request.active_index):
        return []
    return [_buff("c2", name=C2_NAME, elemental_damage_bonus={Element.HYDRO: C2_HYDRO_BONUS})]


def cast_skill(request: ActionRequest) -> ActionEffects:
    """演唱，开始♪：召唤 2 颗水珠造成水元素伤害，并开启歌声之环（持续治疗/自身附着与旋律附着）。"""
    level = DEFINITION.action_level(request, "combat2")
    state = request.character_states.setdefault(ID, BarbaraState())
    state.melody_loop_active = True
    state.skill_level = level
    state.a4_extensions = 0
    duration = DEFINITION.named_parameter("skill_duration", level)
    effects = ActionEffects(
        damages=[skill_droplet(level=level, level_mode="final") for _ in range(SKILL_DROPLET_COUNT)],
        state_events=[StateEvent(source_id=ID, key="barbara.melody_loop", operation="refresh", duration=duration)],
        periodic_effects=[
            PeriodicEffect(
                effect_id="barbara.self_tick", source_id=ID, name=f"{MELODY_LOOP_NAME}·持续治疗",
                target="active", duration=duration,
                action=cast_self_tick(level=level, level_mode="final"),
                interval=None, snapshot=True,
            ),
            PeriodicEffect(
                effect_id="barbara.melody_tick", source_id=ID, name=f"{MELODY_LOOP_NAME}·旋律附着",
                target="enemy", duration=duration,
                action=cast_melody_tick(level=level, level_mode="final"),
                interval=None,
            ),
        ],
    )
    record_rule("skill_droplet", True, "施放演唱，开始♪并开启歌声之环", level=level, duration=duration)
    return effects


def cast_burst(request: ActionRequest) -> ActionEffects:
    """闪耀奇迹♪：为全队恢复大量生命值。"""
    level = DEFINITION.action_level(request, "combat3")
    healing = HealingEffect(
        target="party",
        healing=Healing(
            name=BURST_NAME,
            scaling_stat=ScalingStat.HP,
            multiplier=DEFINITION.named_parameter("burst_heal_percent", level) * 100,
            flat=DEFINITION.named_parameter("burst_heal_flat", level),
        ),
    )
    record_rule("burst_heal", True, "施放闪耀奇迹♪治疗全队", level=level)
    return ActionEffects(healings=[healing])


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, "combat1")
        return ActionEffects(damages=[factory(level=level, level_mode="final") for factory in BASIC_ATTACKS[key]])
    if key == "skill":
        return cast_skill(request)
    if key == "burst":
        return cast_burst(request)
    if key == "self_tick":
        level = DEFINITION.action_level(request, "combat2")
        return ActionEffects(healings=[HealingEffect(
            target="active",
            healing=Healing(
                name=f"{MELODY_LOOP_NAME}·持续治疗",
                scaling_stat=ScalingStat.HP,
                multiplier=DEFINITION.named_parameter("skill_tick_heal_percent", level) * 100,
                flat=DEFINITION.named_parameter("skill_tick_heal_flat", level),
            ),
        )])
    if key == "melody_tick":
        return ActionEffects(damages=[melody_tick()])
    raise ValueError(f"Unsupported barbara action: {key}")


def on_hit_effects(request, resolution, context, effects):
    """歌声之环期间：普攻/重击命中治疗全队（重击 4 倍）；四命重击命中回能（至多 5 点）。"""
    state = request.character_states.get(ID)
    _, member = owner(request)
    skill = resolution.skill
    if (state is None or member is None or not state.melody_loop_active or not is_caster(request)
            or not context.hit or skill.source is None or skill.source.character_id != ID):
        return
    if skill.damage_type not in ("normal", "charged"):
        return

    heal_name = f"{MELODY_LOOP_NAME}·命中治疗"
    if not any(h.healing.name == heal_name for h in effects.healings):
        mult = SKILL_HIT_HEAL_CHARGED_MULT if skill.damage_type == "charged" else 1
        level = state.skill_level
        effects.healings.append(HealingEffect(
            target="party",
            healing=Healing(
                name=heal_name,
                scaling_stat=ScalingStat.HP,
                multiplier=DEFINITION.named_parameter("skill_hit_heal_percent", level) * 100 * mult,
                flat=DEFINITION.named_parameter("skill_hit_heal_flat", level) * mult,
            ),
        ))
        record_rule("hit_heal", True, "歌声之环期间普攻/重击命中治疗全队", damage_type=skill.damage_type, mult=mult)

    if skill.damage_type == "charged" and cons_of(member) >= 4:
        gained = sum(1 for e in effects.energy_events if e.reason == C4_NAME)
        if gained < C4_MAX_ENERGY_PER_CA:
            effects.energy_events.append(EnergyEvent(
                kind="direct_energy", source_id=ID, target_id=ID, amount=C4_ENERGY, reason=C4_NAME,
            ))
            record_rule("c4", True, "四命重击命中恢复元素能量", energy=C4_ENERGY)


def expire_in_place(request, key):
    state = request.character_states.get(ID)
    if state is None or key != "melody_loop":
        return
    if state.melody_loop_active:
        state.melody_loop_active = False
        record_rule("melody_loop", True, "歌声之环结束")
