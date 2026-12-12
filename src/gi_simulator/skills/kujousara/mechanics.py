"""九条裟罗：动作效果、天狗咒雷攻击力加成、突破天赋与命座规则。"""
from enka.enums.gi import FightPropType
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.equipment.weapons.builds import weapon_stats
from gi_simulator.models.actions import (
    ActionEffects,
    ActionRequest,
    AppliedEffect,
    EnergyEvent,
    FollowupAction,
)
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.skill import Element
from gi_simulator.models.trace import BuffOrigin
from .actions import (
    aimed_shot,
    charged_attack,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    normal_attack_5,
    plunge_collision,
    tengu_juurai_ambush,
    tengu_juurai_ambush_c2,
    tengu_juurai_stormcluster,
    tengu_juurai_titanbreaker,
)
from .definition import (
    A4_ENERGY_PER_100_ER,
    A4_NAME,
    AMBUSH_NAME,
    BURST_CLUSTER_HITMARKS,
    BURST_CLUSTER_STRANDS,
    BURST_CLUSTER_STRANDS_C4,
    BURST_NAME,
    C2_NAME,
    C6_ELECTRO_CRIT_DAMAGE,
    C6_NAME,
    CHARACTER_ID,
    COVER_DURATION_SECONDS,
    COVER_TERM,
    DEFAULT_TRAVEL,
    DEFINITION,
    SKILL_NAME,
)
from .models import KujousaraInputs, KujousaraState

ID = CHARACTER_ID
SOURCE = 'character:kujousara'
COVER_STATE_KEY = 'kujousara.cover'
ATK_BUFF_EFFECT_ID = 'kujousara.atk_buff'

BASIC_ATTACKS = {
    'normal_attack_1': (normal_attack_1,),
    'normal_attack_2': (normal_attack_2,),
    'normal_attack_3': (normal_attack_3,),
    'normal_attack_4': (normal_attack_4,),
    'normal_attack_5': (normal_attack_5,),
    'plunge_collision': (plunge_collision,),
    'low_plunge': (low_plunge,),
    'high_plunge': (high_plunge,),
}


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> KujousaraState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> KujousaraInputs | None:
    return request.character_inputs.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(key: str, applied: bool, message: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, message, mechanism_id=f'{SOURCE}.{key}',
               status='triggered' if applied else 'skipped', owner_id=ID, **details)


def _buff(rule: str, **fields) -> Buff:
    return register_buff_source(Buff(**fields), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def base_attack(member) -> float:
    """九条裟罗自身基础攻击力与武器基础攻击力之和。"""
    return (
        fight_value(member.character, FightPropType.FIGHT_PROP_BASE_ATTACK)
        + weapon_stats(member.character, member.weapon).get('base_attack', 0)
    )


def burst_cluster_strands(cons: int) -> int:
    """天狗咒雷·雷砾道数：0~3 命为 4 道，4 命及以上为 6 道。"""
    return BURST_CLUSTER_STRANDS_C4 if cons >= 4 else BURST_CLUSTER_STRANDS


def parse_travel(params: dict[str, int] | None, *, default: int = DEFAULT_TRAVEL) -> int:
    if not params or 'travel' not in params:
        return default
    travel = int(params['travel'])
    if travel < 0:
        raise ValueError(f'kujousara travel must be non-negative, got {travel}')
    return travel


def parse_aim_params(params: dict[str, int] | None) -> tuple[int, int]:
    hold = 1
    if params and 'hold' in params:
        hold = int(params['hold'])
    if hold not in (0, 1):
        raise ValueError(f'kujousara aimed hold must be 0 or 1, got {hold}')
    return hold, parse_travel(params)


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    request.character_states.setdefault(ID, KujousaraState())


def atk_buff_effect(request: ActionRequest, skill_level: int | None = None) -> AppliedEffect | None:
    """构造天狗咒雷攻击力加成效果，施加给当前场上角色。"""
    _, member = owner(request)
    if member is None:
        return None
    if skill_level is None:
        state = state_of(request)
        skill_level = state.skill_level if state is not None else DEFINITION.action_level(request, 'combat2')
    ratio = DEFINITION.named_parameter('atk_bonus_ratio', skill_level)
    duration = DEFINITION.named_parameter('atk_bonus_duration', skill_level)
    atk_bonus = ratio * base_attack(member)
    record_rule('skill', True, '天狗咒雷为当前场上角色提供攻击力加成',
                target=request.party[request.active_index].character.id, atk_bonus=atk_bonus, duration=duration)
    return AppliedEffect(
        effect_id=ATK_BUFF_EFFECT_ID,
        source_id=ID,
        target='member',
        target_index=request.active_index,
        duration=duration,
        origin=origin('skill'),
        buff=_buff('skill', name=f'{SKILL_NAME}·攻击力加成', flat_attack=atk_bonus, extra=True),
    )


def trigger_a4_energy(request: ActionRequest) -> list[EnergyEvent]:
    """突破二（御公仪）：天狗咒雷·伏命中敌人后，按非 Extra 元素充能效率为全队回能。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or member.character.ascension < 4:
        return []
    er = resolve_member_stats(request, own_idx, non_extra=True)['energy_recharge']
    amount = A4_ENERGY_PER_100_ER * er
    record_rule('a4', True, f'{A4_NAME}为全队恢复能量', er=er, energy=amount)
    return [
        EnergyEvent(kind='direct_energy', source_id=ID, target_id=party_member.character.id,
                    amount=amount, reason=f'{SOURCE}.a4')
        for party_member in request.party
    ]


def a4_effects(request: ActionRequest) -> ActionEffects:
    return ActionEffects(energy_events=trigger_a4_energy(request))


def atk_buff_effects(request: ActionRequest) -> ActionEffects:
    eff = atk_buff_effect(request)
    return ActionEffects(applied_effects=[eff] if eff is not None else [])


def ambush_c2_damage(level: int) -> object:
    return tengu_juurai_ambush_c2(level=level, level_mode='final')


def cast_skill(request: ActionRequest) -> ActionEffects:
    """施放鸦羽天狗霆雷召咒：获得「乌羽护持」，2 命在原位留下弱化乌羽。"""
    _, member = owner(request)
    level = DEFINITION.action_level(request, 'combat2')
    state = request.character_states.setdefault(ID, KujousaraState())
    state.cover_active = True
    state.skill_level = level
    record_rule('skill', True, f'施放{SKILL_NAME}，获得{COVER_TERM}', duration=COVER_DURATION_SECONDS)

    state_events = [StateEvent(key=COVER_STATE_KEY, source_id=ID, operation='refresh', duration=COVER_DURATION_SECONDS)]
    damages = []
    applied = []
    energy_events = []

    cons = cons_of(member) if member is not None else 0
    if not state.battle_managed and cons >= 2:
        damages.append(ambush_c2_damage(level))
        record_rule('c2', True, f'{C2_NAME}：在原位置留下弱化天狗咒雷·伏')
        inputs = inputs_of(request)
        if inputs is None or inputs.in_aoe:
            eff = atk_buff_effect(request, level)
            if eff is not None:
                applied.append(eff)
        if inputs is None or inputs.trigger_a4:
            energy_events.extend(trigger_a4_energy(request))

    return ActionEffects(
        damages=damages,
        applied_effects=applied,
        state_events=state_events,
        energy_events=energy_events,
    )


def cast_charged(request: ActionRequest) -> ActionEffects:
    """瞄准射击：hold=0 物理瞄准；hold=1 满蓄力雷箭，处于「乌羽护持」时消耗并留下乌羽。"""
    hold, _ = parse_aim_params(request.action.params)
    level = DEFINITION.action_level(request, 'combat1')
    if hold == 0:
        return ActionEffects(damages=[aimed_shot(level=level, level_mode='final')])

    damages = [charged_attack(level=level, level_mode='final')]
    state = state_of(request)
    followups = []
    state_events = []
    if state is not None and state.cover_active and not state.battle_managed:
        state.cover_active = False
        state_events.append(StateEvent(key=COVER_STATE_KEY, source_id=ID, operation='clear'))
        followups.append(FollowupAction(
            source_id=ID,
            reason=AMBUSH_NAME,
            phase='after_hit',
            skill=tengu_juurai_ambush(level=state.skill_level, level_mode='final'),
        ))
        record_rule('skill', True, f'满蓄力命中消耗{COVER_TERM}，留下乌羽')
    return ActionEffects(damages=damages, state_events=state_events, followups=followups)


def cast_ambush(request: ActionRequest, *, is_c2: bool = False) -> ActionEffects:
    """天狗咒雷·伏（或二命弱化版）结算。"""
    level = DEFINITION.action_level(request, 'combat2')
    damage = ambush_c2_damage(level) if is_c2 else tengu_juurai_ambush(level=level, level_mode='final')
    state = state_of(request)
    if state is not None and state.battle_managed:
        return ActionEffects(damages=[damage])

    inputs = inputs_of(request)
    applied = []
    energy_events = []
    if inputs is None or inputs.in_aoe:
        eff = atk_buff_effect(request, level)
        if eff is not None:
            applied.append(eff)
    if inputs is None or inputs.trigger_a4:
        energy_events.extend(trigger_a4_energy(request))
    return ActionEffects(damages=[damage], applied_effects=applied, energy_events=energy_events)


def cast_burst(request: ActionRequest) -> ActionEffects:
    """煌煌千道镇式：天狗咒雷·金刚坏 + 4 道（4 命 6 道）天狗咒雷·雷砾。"""
    _, member = owner(request)
    burst_level = DEFINITION.action_level(request, 'combat3')
    skill_level = DEFINITION.action_level(request, 'combat2')
    cons = cons_of(member) if member is not None else 0
    strands = burst_cluster_strands(cons)

    damages = [tengu_juurai_titanbreaker(level=burst_level, level_mode='final')]
    hit_count = strands * len(BURST_CLUSTER_HITMARKS)
    damages.extend(tengu_juurai_stormcluster(level=burst_level, level_mode='final') for _ in range(hit_count))
    record_rule('burst', True, f'施放{BURST_NAME}，产生 {strands} 道天狗咒雷·雷砾')

    state = state_of(request)
    if state is not None and state.battle_managed:
        return ActionEffects(damages=damages)

    inputs = inputs_of(request)
    applied = []
    if inputs is None or inputs.in_aoe:
        eff = atk_buff_effect(request, skill_level)
        if eff is not None:
            applied.append(eff)
    return ActionEffects(damages=damages, applied_effects=applied)


def apply_c6_crit_damage(request: ActionRequest, resolution, context, effects) -> None:
    """六命（我界）：处于天狗咒雷攻击力提升效果下的角色，其雷元素伤害的暴击伤害提高 60%。"""
    _, member = owner(request)
    if member is None or cons_of(member) < 6:
        return
    if resolution.skill.element != Element.ELECTRO:
        return
    attacker = request.party[request.caster_index]
    if not any(getattr(eff, 'effect_id', None) == ATK_BUFF_EFFECT_ID for eff in attacker.buffs):
        return
    resolution.buffs.append(_buff('c6', name=C6_NAME, elemental_crit_damage={Element.ELECTRO: C6_ELECTRO_CRIT_DAMAGE}))
    record_rule('c6', True, f'{C6_NAME}提高雷元素伤害暴击伤害', target=attacker.character.id, crit_damage=C6_ELECTRO_CRIT_DAMAGE)


def after_ambush_hit(request: ActionRequest, resolution, context, effects, health_events) -> None:
    """显式单段天狗咒雷·伏命中后（非按帧战斗）：施加攻击力加成与 A4 回能。"""
    state = state_of(request)
    if state is not None and state.battle_managed:
        return
    skill = resolution.skill
    if not context.hit or skill.source is None or skill.source.character_id != ID:
        return
    if skill.source.key != 'tengu_juurai_ambush':
        return
    # 若是由 cast_ambush(SkillAction) 触发的，cast_ambush 已在 ActionEffects 中处理
    if getattr(request.action, 'key', None) == 'ambush':
        return
    inputs = inputs_of(request)
    if inputs is None or inputs.in_aoe:
        eff = atk_buff_effect(request, state.skill_level if state is not None else None)
        if eff is not None:
            effects.applied_effects.append(eff)
    if inputs is None or inputs.trigger_a4:
        effects.energy_events.extend(trigger_a4_energy(request))


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key == 'aimed_shot':
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[aimed_shot(level=level, level_mode='final')])
    if key == 'charged_attack':
        return cast_charged(request)
    if key == 'skill':
        return cast_skill(request)
    if key == 'ambush':
        return cast_ambush(request, is_c2=False)
    if key == 'ambush_c2':
        return cast_ambush(request, is_c2=True)
    if key == 'burst':
        return cast_burst(request)
    raise ValueError(f'Unsupported kujousara action: {key}')
