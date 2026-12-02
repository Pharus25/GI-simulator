"""七七：寒病鬼差、救苦度厄与度厄真符、延命妙法、玉签偶开及命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/qiqi.json、constellations/qiqi.json；时序按 gcsim。
本地描述为原版技能；「启示」变体（协同攻击、15 秒冷却、产球、辉映·星耀反应增伤、爆发星超导伤害与突破四、命座的改动）
倍率取本地数值表，其余取自 gcsim，成员以 ``PartyMember.revelation`` 开启（gcsim ``revelation=1``），默认按原版（对照时
gcsim 设 ``revelation=0``）。显式接口不推进时钟：辉映状态由调用方写入 ``QiqiState.radiance``；协同攻击的触发、产球、
启示一命回能与突破四抽样只在按帧战斗中由适配器处理。体力、四命降低敌人攻击力、六命复苏倒下角色与探索天赋不模拟。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, HealingEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from enka.enums.gi import Element
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.enums import Reaction, ScalingStat
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.healing import Healing
from gi_simulator.models.reactions import ReactionModifier
from .actions import CHARGED_KEYS, NORMAL_KEYS
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BURST_NAME, A1_NAME, A4_NAME, C1_NAME, C2_NAME,
                         C4_NAME, C6_NAME, HERALD_NAME, TALISMAN_NAME, HERALD_DURATION, TALISMAN_DURATION,
                         A1_INCOMING_HEALING, A1_DURATION, A4_DURATION, C1_ENERGY, C2_BONUS, REVELATION_NAME,
                         RADIANCE_NAME, RADIANCE_REACTION_BONUS, C2_REV_ATTACK, C4_REV_HEAL_ATTACK, C6_REV_STACKS,
                         C6_REV_DURATION, C6_REV_FLAT_ATTACK)
from .models import QiqiHitInputs, QiqiInputs, QiqiState

ID = CHARACTER_ID
SOURCE = 'character:qiqi'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
EXPIRY_KEYS = ('herald', 'talisman', 'c6')
HERALD_HITS = ('herald_tick', 'coordinated')
STELLAR_DIRECT = frozenset({Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL})


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def state_of(request):
    return request.character_states.get(ID)


def revealed(member):
    """该成员使用启示版技能。"""
    return member is not None and member.revelation


def _buff(rule, **values):
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def stellar_skill(key, level, mode):
    return DEFINITION.damage(key, level, mode).model_copy(update={'reaction_damage': Reaction.STELLAR_CONDUCT})


def record_rule(mechanism, triggered, reason, **details):
    emit_trace(mechanism, SOURCE, status='triggered' if triggered else 'skipped', reason=reason,
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def initialize_state(request):
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = QiqiState()


def on_hit_heal_effect(level: int) -> HealingEffect:
    pct = DEFINITION.named_parameter('skill_hit_heal_percent', level) * 100
    flat = DEFINITION.named_parameter('skill_hit_heal_flat', level)
    return HealingEffect(target='party', healing=Healing(
        name=f'{HERALD_NAME}·命中治疗', scaling_stat=ScalingStat.ATTACK, multiplier=pct, flat=flat))


def continuous_heal_effect(level: int) -> HealingEffect:
    pct = DEFINITION.named_parameter('skill_cont_heal_percent', level) * 100
    flat = DEFINITION.named_parameter('skill_cont_heal_flat', level)
    return HealingEffect(target='active', healing=Healing(
        name=f'{HERALD_NAME}·持续治疗', scaling_stat=ScalingStat.ATTACK, multiplier=pct, flat=flat))


def talisman_heal_effect(level: int, target_index: int | None = None) -> HealingEffect:
    pct = DEFINITION.named_parameter('burst_heal_percent', level) * 100
    flat = DEFINITION.named_parameter('burst_heal_flat', level)
    target = 'member' if target_index is not None else 'active'
    return HealingEffect(target=target, target_index=target_index, healing=Healing(
        name=f'{BURST_NAME}·{TALISMAN_NAME}', scaling_stat=ScalingStat.ATTACK, multiplier=pct, flat=flat))


def a1_effect(target_index: int) -> AppliedEffect:
    buff = register_buff_source(
        Buff(name=A1_NAME, incoming_healing_bonus=A1_INCOMING_HEALING),
        SOURCE, f'{SOURCE}.a1', owner_id=ID)
    return AppliedEffect(effect_id='qiqi.a1', source_id=ID, target='member', target_index=target_index,
                         buff=buff, duration=A1_DURATION)


def radiance_modifiers(radiance: str) -> list[ReactionModifier]:
    """辉映·星耀：辉映·星超导时超导与星超导伤害 +50%，辉映·星扩散时冰扩散与星扩散伤害 +50%（gcsim ReactBonusMod）。"""
    name = f'{RADIANCE_NAME}·{REVELATION_NAME}'
    if radiance == 'stellar_conduct':
        return [ReactionModifier(name=name, reactions={Reaction.SUPERCONDUCT, Reaction.STELLAR_CONDUCT},
                                 damage_bonus=RADIANCE_REACTION_BONUS)]
    if radiance == 'stellar_swirl':
        return [ReactionModifier(name=name, reactions={Reaction.STELLAR_SWIRL}, damage_bonus=RADIANCE_REACTION_BONUS),
                ReactionModifier(name=name, reactions={Reaction.SWIRL}, elements={Element.CRYO},
                                 damage_bonus=RADIANCE_REACTION_BONUS)]
    return []


def collect_buffs(request, index):
    """启示版：寒病鬼差存在时按七七的辉映状态提升全队对应反应伤害；二命处于辉映时七七攻击力 +50%。只读。"""
    own, member = owner(request)
    state = state_of(request)
    if not revealed(member) or state is None or state.radiance == 'none':
        return []
    result = []
    if state.herald_active:
        result.append(_buff('radiance', name=RADIANCE_NAME, reaction_modifiers=radiance_modifiers(state.radiance)))
    if index == own and cons_of(member) >= 2:
        result.append(_buff('c2_revelation', name=f'{C2_NAME}·{REVELATION_NAME}', attack_percent=C2_REV_ATTACK))
    return result


def lowest_health_index(request, own_index):
    """生命值百分比最低的角色：从七七开始，只有严格更低时才替换（gcsim 同；未跟踪生命值视为全满）。"""
    def ratio(index):
        health = request.health_states.get(request.party[index].character.id)
        return 1.0 if health is None else health.current / health.maximum
    lowest = own_index
    for index in range(len(request.party)):
        if ratio(index) < ratio(lowest):
            lowest = index
    return lowest


def c4_heal_effect(request) -> HealingEffect | None:
    """启示版四命：度厄真符治疗触发时，另为生命值百分比最低的角色恢复七七攻击力 180% 的生命值。"""
    own, member = owner(request)
    if not revealed(member) or cons_of(member) < 4:
        return None
    target = lowest_health_index(request, own)
    record_rule('c4_revelation', True, f'{C4_NAME}·{REVELATION_NAME}：治疗生命值百分比最低的角色',
                target_id=request.party[target].character.id)
    return HealingEffect(target='member', target_index=target, healing=Healing(
        name=f'{C4_NAME}·{REVELATION_NAME}', scaling_stat=ScalingStat.ATTACK, multiplier=C4_REV_HEAL_ATTACK))


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'qiqi plunge collision must be 0 or 1, got {value!r}')
    return bool(value)


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, level, mode = action.key, action.level, action.level_mode
    params = action.params
    state = state_of(request)
    if state is None:
        state = QiqiState()
        request.character_states[ID] = state
    if key in NORMALS:
        return ActionEffects(damages=[DEFINITION.damage(name, level, mode) for name in NORMALS[key]])
    if key == 'charged_attack':
        return ActionEffects(damages=[DEFINITION.damage(name, level, mode) for name in CHARGED_KEYS])
    if key in PLUNGES:
        damages = []
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(params):
            damages.append(DEFINITION.damage('plunge_collision', level, mode))
        damages.append(DEFINITION.damage(key, level, mode))
        return ActionEffects(damages=damages)
    if key == 'skill':
        state.herald_active = True
        eff_level = _action_level(request, 'combat2', level, mode)
        record_rule('skill', True, f'召唤{HERALD_NAME}', duration=HERALD_DURATION)
        return ActionEffects(
            damages=[DEFINITION.damage('skill', level, mode)],
            healings=[continuous_heal_effect(eff_level)],
            state_events=[StateEvent(source_id=ID, key='qiqi.herald', operation='refresh', duration=HERALD_DURATION)],
        )
    if key == 'herald_tick':
        return ActionEffects(damages=[DEFINITION.damage('herald_tick', level, mode)])
    if key == 'coordinated':
        _, member = owner(request)
        if not revealed(member):
            raise ValueError('Qiqi coordinated attack requires the Revelation variant')
        record_rule('coordinated', True, f'{HERALD_NAME}协同攻击')
        return ActionEffects(damages=[DEFINITION.damage('coordinated', level, mode)])
    if key == 'herald_heal':
        eff_level = _action_level(request, 'combat2', level, mode)
        return ActionEffects(healings=[continuous_heal_effect(eff_level)])
    if key == 'burst':
        state.talisman_active = True
        record_rule('burst', True, f'施加{TALISMAN_NAME}', duration=TALISMAN_DURATION)
        effects = ActionEffects(
            damages=[DEFINITION.damage('burst', level, mode)],
            state_events=[StateEvent(source_id=ID, key='qiqi.talisman', operation='refresh', duration=TALISMAN_DURATION)],
        )
        _, member = owner(request)
        inputs = request.character_inputs.get(ID)
        if inputs is not None and not isinstance(inputs, QiqiInputs):
            raise ValueError(f'Qiqi inputs must be QiqiInputs, got {type(inputs).__name__}')
        stellar = inputs.burst_stellar if inputs is not None and inputs.burst_stellar is not None else (
            state.radiance == 'stellar_conduct')
        if revealed(member) and stellar:
            effects.damages.append(stellar_skill('burst_stellar', level, mode))
            record_rule('burst_stellar', True, '辉映·星超导：追加星超导伤害')
        if revealed(member) and cons_of(member) >= 6:
            state.c6_stacks = C6_REV_STACKS
            effects.state_events.append(StateEvent(source_id=ID, key='qiqi.c6', operation='refresh',
                                                   duration=C6_REV_DURATION))
            record_rule('c6_revelation', True, f'{C6_NAME}·{REVELATION_NAME}：获得 4 层', stacks=C6_REV_STACKS)
        return effects
    if key == 'talisman_heal':
        eff_level = _action_level(request, 'combat3', level, mode)
        return ActionEffects(healings=[talisman_heal_effect(eff_level)])
    raise ValueError(f'Unknown Qiqi action {key!r}')


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """二命：七七的普通攻击与重击命中受冰元素或冻结影响的敌人时，造成的伤害提升 15%；启示版六命。"""
    own, member = owner(request)
    if member is None:
        return
    if request.party[request.caster_index].character.id != ID:
        apply_c6(request, resolution, own, member)
        return
    if cons_of(member) < 2:
        return
    if resolution.skill.damage_type not in ('normal', 'charged'):
        return
    auras = context.enemy_auras
    if auras is None or ('cryo' not in auras and 'frozen' not in auras):
        return
    record_rule('c2', True, f'{C2_NAME}：命中受冰元素影响敌人', bonus=C2_BONUS)
    resolution.buffs.append(
        register_buff_source(Buff(name=C2_NAME, damage_bonus=C2_BONUS), SOURCE, f'{SOURCE}.c2', owner_id=ID))


def apply_c6(request, resolution, own, member) -> None:
    """启示版六命：七七以外的当前场上角色造成星超导 / 星扩散伤害（直接）时消耗 1 层，伤害增加七七攻击力的 600%。"""
    state = state_of(request)
    if (not revealed(member) or cons_of(member) < 6 or state is None or state.c6_stacks <= 0
            or request.caster_index != request.active_index or resolution.skill.reaction_damage not in STELLAR_DIRECT):
        return
    state.c6_stacks -= 1
    addition = C6_REV_FLAT_ATTACK / 100 * resolve_member_stats(request, own)['attack']
    name = f'{C6_NAME}·{REVELATION_NAME}'
    resolution.buffs.append(_buff('c6_revelation', name=name, reaction_modifiers=[ReactionModifier(
        name=name, reactions=set(STELLAR_DIRECT), origins={'direct'}, additive_base_damage=addition)]))
    record_rule('c6_revelation', True, f'{name}：消耗 1 层，伤害增加', addition=addition, remaining=state.c6_stacks)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    if not context.hit:
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    skill = resolution.skill
    source = skill.source
    # 一命：寒病鬼差（周期伤害、启示版协同攻击）命中被度厄真符标记的敌人时，为七七恢复 2 点元素能量。
    if source is not None and source.character_id == ID and source.key in HERALD_HITS:
        if cons_of(member) >= 1 and state.talisman_active:
            effects.energy_events.append(EnergyEvent(
                kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY, reason=C1_NAME))
            record_rule('c1', True, f'{C1_NAME}：{HERALD_NAME}命中{TALISMAN_NAME}敌人恢复能量', energy=C1_ENERGY)
        return
    if request.party[request.caster_index].character.id != ID or skill.damage_type not in ('normal', 'charged'):
        return
    inputs = context.character_inputs.get(ID)
    if inputs is not None and not isinstance(inputs, QiqiHitInputs):
        raise ValueError(f'Qiqi hit inputs must be QiqiHitInputs, got {type(inputs).__name__}')
    # 寒病鬼差期间普攻/重击命中全队治疗（单步显式默认按当前属性；按帧战斗由适配器按锁面板快照结算）。
    if state.herald_active and not (inputs is not None and inputs.battle_managed_heals):
        skill_level = _member_talent_level(member, 'combat2')
        effects.healings.append(on_hit_heal_effect(skill_level))
        record_rule('skill_on_hit_heal', True, f'{HERALD_NAME}：普攻/重击命中为全队治疗')
    # 突破四：普通攻击/重击命中 50% 几率施加 6 秒度厄真符（显式接口由 a4_trigger 指定）。
    if member.character.ascension >= 4 and inputs is not None and inputs.a4_trigger:
        state.talisman_active = True
        effects.state_events.append(StateEvent(
            source_id=ID, key='qiqi.talisman', operation='refresh', duration=A4_DURATION))
        record_rule('a4', True, f'{A4_NAME}：施加{TALISMAN_NAME}', duration=A4_DURATION)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """突破一：寒病鬼差存在期间，当前场上角色触发元素反应后受治疗加成提升 20%，持续 8 秒。"""
    if not isinstance(event, ReactionEvent):
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.herald_active or member.character.ascension < 1:
        return
    active_id = request.party[request.active_index].character.id
    if event.source_id != active_id:
        return
    effects.applied_effects.append(a1_effect(request.active_index))
    record_rule('a1', True, f'{A1_NAME}：触发元素反应，受治疗加成提升', bonus=A1_INCOMING_HEALING, duration=A1_DURATION)


def _member_talent_level(member, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(member.talents, attr) if member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, cons_of(member), 'base')


def _action_level(request: ActionRequest, slot: str, level: int, mode: str) -> int:
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    return DEFINITION.talent_level(slot, level, cons, mode)


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'herald':
        state.herald_active = False
    elif window == 'talisman':
        state.talisman_active = False
    elif window == 'c6':
        state.c6_stacks = 0
    else:
        raise ValueError(f'Unknown Qiqi expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Qiqi expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
