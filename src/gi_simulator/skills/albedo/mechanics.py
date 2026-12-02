"""阿贝多：创生法·拟造阳华（阳华与刹那之花）、诞生式·大地之潮（生灭之花）、白垩色的威压、瓶中人的天慧与命座；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/albedo.json、constellations/albedo.json；时序按 gcsim。
长按调整位置、晶台升降与突破三合成天赋不模拟（同 gcsim）；爆发伤害与生灭之花按天赋描述不触发刹那之花。
突破一（敌人生命值低于 50%）无敌人生命值模型，由 ``AlbedoState.a1_enemy_below_half`` 显式声明（默认关闭）。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, ShieldEndEvent, ShieldEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import CHARGED_KEYS, NORMAL_KEYS
from .definition import (CHARACTER_ID, DEFINITION, SKILL_NAME, BURST_NAME, A1_NAME, A4_NAME,
                         C1_NAME, C2_NAME, C4_NAME, C6_NAME, BLOSSOM_TERM, FATAL_BLOSSOM_TERM,
                         SKILL_DURATION, BLOSSOM_ICD, FATAL_BLOSSOM_COUNT, A1_DAMAGE_BONUS, A4_EM, A4_DURATION,
                         C1_ENERGY, C2_DEF_RATIO, C2_DURATION, C2_MAX_STACKS, C4_PLUNGE_BONUS, C6_DAMAGE_BONUS)
from .models import AlbedoState

ID = CHARACTER_ID
SOURCE = 'character:albedo'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
# 按天赋描述：阳华初始伤害、爆发伤害与生灭之花伤害（以及刹那之花自身）不触发刹那之花。
BLOSSOM_EXCLUDED = frozenset(('skill', 'burst', 'fatal_blossom', 'transient_blossom'))
EXPIRY_KEYS = ('isotoma', 'blossom_icd', 'c2')


def owner(request):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member):
    return constellation_level(member.character, member.constellation)


def state_of(request):
    return request.character_states.get(ID)


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = AlbedoState()


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'albedo collision param must be 0 or 1, got {value!r}')
    return bool(value)


def a4_effects(request: ActionRequest) -> list[AppliedEffect]:
    """突破四：施放诞生式·大地之潮后，队伍中所有角色元素精通 +125，持续 10 秒。"""
    _, member = owner(request)
    if member is None or member.character.ascension < 4:
        return []
    buff = _buff('a4', name=A4_NAME, elemental_mastery=A4_EM)
    record_rule('a4', True, f'{A4_NAME}：队伍角色元素精通提升', elemental_mastery=A4_EM, duration=A4_DURATION)
    return [
        AppliedEffect(effect_id='albedo.a4', source_id=ID, target='member', target_index=i,
                      duration=A4_DURATION, origin=origin('a4'), buff=buff)
        for i in range(len(request.party))
    ]


def c4_effect(target_index: int, duration: float) -> AppliedEffect:
    """四命：阳华领域中的当前场上角色下落攻击伤害提高 30%（按帧战斗每 18 帧施加 1 秒）。"""
    return AppliedEffect(
        effect_id='albedo.c4', source_id=ID, target='member', target_index=target_index,
        duration=duration, origin=origin('c4'),
        buff=_buff('c4', name=C4_NAME, damage_bonus=C4_PLUNGE_BONUS, damage_types=['plunge']),
    )


def c6_effect(target_index: int, duration: float) -> AppliedEffect:
    """六命：阳华领域中的当前场上角色受结晶护盾庇护或存在月笼时伤害提高 17%（按帧战斗每 18 帧施加 1 秒）。"""
    return AppliedEffect(
        effect_id='albedo.c6', source_id=ID, target='member', target_index=target_index,
        duration=duration, origin=origin('c6'),
        buff=_buff('c6', name=C6_NAME, damage_bonus=C6_DAMAGE_BONUS),
    )


def _live_defense(request: ActionRequest, index: int) -> float:
    if request.stat_snapshot is not None:
        request = request.model_copy(update={'stat_snapshot': None})
    return resolve_member_stats(request, index)['defense']


def _trigger_blossom(request: ActionRequest, effects: ActionEffects) -> None:
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or not state.isotoma_active:
        return
    if not state.blossom_ready:
        record_rule('transient_blossom', False, f'{BLOSSOM_TERM}触发间隔中')
        return
    state.blossom_ready = False
    effects.state_events.append(StateEvent(source_id=ID, key='albedo.blossom_icd', operation='refresh',
                                           duration=BLOSSOM_ICD))
    effects.followups.append(FollowupAction(
        source_id=ID, reason=BLOSSOM_TERM, phase='after_hit',
        skill=DEFINITION.damage('transient_blossom', state.skill_level, 'final'),
    ))
    record_rule('transient_blossom', True, f'阳华生成{BLOSSOM_TERM}')
    cons = cons_of(member)
    if cons >= 1:
        effects.energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=ID, target_id=ID, amount=C1_ENERGY, reason=C1_NAME))
        record_rule('c1', True, f'{C1_NAME}：{BLOSSOM_TERM}绽放回复元素能量', energy=C1_ENERGY)
    if cons >= 2:
        state.c2_stacks = min(state.c2_stacks + 1, C2_MAX_STACKS)
        effects.state_events.append(StateEvent(source_id=ID, key='albedo.c2', operation='refresh',
                                               duration=C2_DURATION))
        record_rule('c2', True, f'{C2_NAME}：获得生灭计数', stacks=state.c2_stacks)


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    own_idx, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = state_of(request)
    if state is None:
        state = AlbedoState()
        request.character_states[ID] = state
    if key in NORMALS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in NORMALS[key]])
    if key == 'charged_attack':
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in CHARGED_KEYS])
    if key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(params):
            return ActionEffects(damages=[
                DEFINITION.damage('plunge_collision', level, 'final'),
                DEFINITION.damage(key, level, 'final'),
            ])
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])
    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        state.isotoma_active = True
        state.skill_level = level
        state.blossom_ready = True
        record_rule('skill', True, f'施放{SKILL_NAME}，炼成阳华', duration=SKILL_DURATION)
        return ActionEffects(
            damages=[DEFINITION.damage('skill', level, 'final')],
            state_events=[
                StateEvent(source_id=ID, key='albedo.isotoma', operation='refresh', duration=SKILL_DURATION),
                StateEvent(source_id=ID, key='albedo.blossom_icd', operation='clear'),
            ],
        )
    if key == 'transient_blossom':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[DEFINITION.damage('transient_blossom', level, 'final')])
    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[DEFINITION.damage('burst', level, 'final')])
        if cons >= 2 and state.c2_stacks > 0:
            consumed = state.c2_stacks
            state.c2_stacks = 0
            state.c2_burst_stacks = consumed
            state.c2_flat_damage = (
                _live_defense(request, own_idx) * consumed * C2_DEF_RATIO
                if state.battle_managed and own_idx is not None else None
            )
            effects.state_events.append(StateEvent(source_id=ID, key='albedo.c2', operation='clear'))
            record_rule('c2', True, f'{C2_NAME}：清除生灭计数，提高爆发与生灭之花伤害', stacks=consumed)
        else:
            state.c2_burst_stacks = 0
            state.c2_flat_damage = 0.0 if state.battle_managed else None
        record_rule('burst', True, f'施放{BURST_NAME}', isotoma_active=state.isotoma_active)
        if not state.battle_managed:
            effects.applied_effects.extend(a4_effects(request))
            if state.isotoma_active:
                blossom = DEFINITION.damage('fatal_blossom', level, 'final')
                for _ in range(FATAL_BLOSSOM_COUNT):
                    effects.followups.append(FollowupAction(
                        source_id=ID, reason=FATAL_BLOSSOM_TERM, phase='after_hit', skill=blossom))
        return effects
    if key == 'fatal_blossom':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[DEFINITION.damage('fatal_blossom', level, 'final')])
    raise ValueError(f'Unknown Albedo action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """显式接口下的四命与六命（按帧战斗改由适配器按 18 帧周期施加 1 秒 AppliedEffect，同 gcsim）。"""
    state = state_of(request)
    _, member = owner(request)
    if state is None or member is None or state.battle_managed or not state.isotoma_active:
        return []
    if index != request.active_index:
        return []
    cons = cons_of(member)
    result = []
    if cons >= 4:
        result.append(_buff('c4', name=C4_NAME, damage_bonus=C4_PLUNGE_BONUS, damage_types=['plunge']))
    if cons >= 6 and (state.c6_crystallize_shield or getattr(request, 'moondrift', False)):
        result.append(_buff('c6', name=C6_NAME, damage_bonus=C6_DAMAGE_BONUS))
    return result


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """突破一：刹那之花对生命值低于 50% 敌人增伤 +25%；二命：爆发与生灭之花按生灭计数附加防御力伤害。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if member is None or state is None:
        return
    if source.key == 'transient_blossom':
        if member.character.ascension >= 1 and state.a1_enemy_below_half:
            resolution.buffs.append(_buff('a1', name=A1_NAME, damage_bonus=A1_DAMAGE_BONUS))
            record_rule('a1', True, f'{A1_NAME}：敌人生命值低于 50%，{BLOSSOM_TERM}伤害提升', bonus=A1_DAMAGE_BONUS)
    elif source.key in ('burst', 'fatal_blossom') and cons_of(member) >= 2:
        if state.c2_flat_damage is not None:
            flat = state.c2_flat_damage
        elif state.c2_burst_stacks > 0:
            flat = _live_defense(request, own_idx) * state.c2_burst_stacks * C2_DEF_RATIO
        else:
            flat = 0.0
        if flat > 0:
            resolution.additive_base_damage += flat
            resolution.modifier_usages.append(BuffUsage(
                name=C2_NAME, origin=origin('c2'), recipient_id=ID,
                values={'additive_base_damage': flat}, category='modifier'))


def on_party_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """敌人受到非零伤害时触发刹那之花（不含阳华初始、爆发与生灭之花）。"""
    if event.result.expected <= 0:
        return
    if event.source_id == ID and event.skill.source is not None and event.skill.source.key in BLOSSOM_EXCLUDED:
        return
    _trigger_blossom(request, effects)


def on_reaction_damage(request: ActionRequest, event, effects: ActionEffects) -> None:
    """剧变与直接月/星反应伤害同样使敌人受到伤害，可触发刹那之花（同 gcsim OnEnemyDamage）。"""
    if event.result.expected <= 0:
        return
    _trigger_blossom(request, effects)


def on_event(request: ActionRequest, event, effects: ActionEffects) -> None:
    """显式接口：追踪结晶护盾以判定六命。"""
    state = state_of(request)
    if state is None:
        return
    if isinstance(event, ShieldEvent) and event.shield_type == 'crystallize':
        state.c6_crystallize_shield = True
    elif isinstance(event, ShieldEndEvent) and event.key == 'crystallize':
        state.c6_crystallize_shield = False


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'isotoma':
        state.isotoma_active = False
    elif window == 'blossom_icd':
        state.blossom_ready = True
    elif window == 'c2':
        state.c2_stacks = 0
    else:
        raise ValueError(f'Unknown Albedo expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Albedo expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
