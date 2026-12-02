"""优菈：冰潮的涡旋（冷酷之心、冰涡之剑、双减抗）、凝浪之光剑（光降之剑充能与引爆）、突破与命座；
不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/eula.json、constellations/eula.json；时序按 gcsim。
抗打断能力、重击体力消耗与旋转次数、突破三合成天赋不模拟（同 gcsim）。
四命（敌人生命值低于 50%）无敌人生命值模型，由 ``EulaState.c4_enemy_below_half`` 显式声明（默认关闭）。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import NORMAL_KEYS
from .definition import (
    A1_NAME,
    A4_NAME,
    BURST_NAME,
    C1_BASE_DURATION,
    C1_MAX_DURATION,
    C1_NAME,
    C1_PER_STACK_DURATION,
    C1_PHYSICAL_BONUS,
    C4_DAMAGE_BONUS,
    C4_NAME,
    C6_INITIAL_STACKS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    GRIMHEART_DEF_PER_STACK,
    GRIMHEART_DURATION,
    GRIMHEART_ICD,
    GRIMHEART_MAX_STACKS,
    GRIMHEART_TERM,
    ICEWHIRL_TERM,
    LIGHTFALL_DURATION,
    LIGHTFALL_MAX_STACKS,
    LIGHTFALL_STACK_ICD,
    LIGHTFALL_TERM,
    RES_SHRED_DURATION,
    SKILL_NAME,
)
from .models import EulaState

ID = CHARACTER_ID
SOURCE = 'character:eula'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
ALL_NORMAL_KEYS = frozenset(key for keys in NORMAL_KEYS.values() for key in keys)
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
# 优菈自己的普通攻击、元素战技或元素爆发造成伤害时为光降之剑积蓄能量（不含爆发初段、光降之剑自身、重击与下落）。
LIGHTFALL_STACK_KEYS = frozenset((*ALL_NORMAL_KEYS, 'skill', 'skill_hold', 'icewhirl_brand', 'shattered_lightfall_sword'))
EXPIRY_KEYS = ('grimheart', 'grimheart_icd', 'lightfall', 'lightfall_stack_icd')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> EulaState | None:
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
        request.character_states[ID] = EulaState()


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'eula collision param must be 0 or 1, got {value!r}')
    return bool(value)


def _gain_grimheart(state: EulaState, effects: ActionEffects, mechanism: str, reason: str) -> None:
    state.grimheart_stacks = min(GRIMHEART_MAX_STACKS, state.grimheart_stacks + 1)
    effects.state_events.append(StateEvent(
        source_id=ID, key='eula.grimheart', operation='refresh', duration=GRIMHEART_DURATION,
    ))
    record_rule(mechanism, True, reason, stacks=state.grimheart_stacks, duration=GRIMHEART_DURATION)


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    own_idx, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = state_of(request)
    if state is None:
        state = EulaState()
        request.character_states[ID] = state

    if key in NORMALS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in NORMALS[key]])
    if key in ('charged_attack', 'charged_spin'):
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])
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
        record_rule('skill', True, f'点按施放{SKILL_NAME}')
        return ActionEffects(damages=[DEFINITION.damage('skill', level, 'final')])
    if key == 'skill_hold':
        skill_level = DEFINITION.action_level(request, 'combat2')
        consumed = state.grimheart_stacks
        state.grimheart_stacks = 0
        effects = ActionEffects(damages=[DEFINITION.damage('skill_hold', skill_level, 'final')])
        record_rule('skill_hold', True, f'长按施放{SKILL_NAME}', consumed_grimheart=consumed)
        if consumed > 0:
            effects.state_events.append(StateEvent(source_id=ID, key='eula.grimheart', operation='clear'))
            brand = DEFINITION.damage('icewhirl_brand', skill_level, 'final')
            for _ in range(consumed):
                effects.followups.append(FollowupAction(
                    source_id=ID, reason=ICEWHIRL_TERM, phase='after_cast', skill=brand,
                ))
            if cons >= 1 and own_idx is not None:
                duration = min(C1_MAX_DURATION, C1_BASE_DURATION + C1_PER_STACK_DURATION * consumed)
                c1_effect = AppliedEffect(
                    effect_id='eula.c1', source_id=ID, target='member', target_index=own_idx,
                    duration=duration, origin=origin('c1'),
                    buff=_buff('c1', name=C1_NAME, elemental_damage_bonus={'none': C1_PHYSICAL_BONUS}),
                )
                effects.applied_effects.append(c1_effect)
                effects.immediate_effects.append(c1_effect)
                record_rule('c1', True, f'{C1_NAME}：消耗{GRIMHEART_TERM}提高物理伤害',
                            bonus=C1_PHYSICAL_BONUS, duration=duration)
            if consumed == GRIMHEART_MAX_STACKS and member is not None and member.character.ascension >= 1:
                burst_level = DEFINITION.action_level(request, 'combat3')
                effects.followups.append(FollowupAction(
                    source_id=ID, reason=A1_NAME, phase='after_cast',
                    skill=DEFINITION.damage('shattered_lightfall_sword', burst_level, 'final'),
                ))
                record_rule('a1', True, f'{A1_NAME}：一次性消耗 2 层{GRIMHEART_TERM}，创造残缺{LIGHTFALL_TERM}')
        return effects
    if key == 'icewhirl_brand':
        level = DEFINITION.action_level(request, 'combat2')
        return ActionEffects(damages=[DEFINITION.damage('icewhirl_brand', level, 'final')])
    if key == 'shattered_lightfall_sword':
        level = DEFINITION.action_level(request, 'combat3')
        return ActionEffects(damages=[DEFINITION.damage('shattered_lightfall_sword', level, 'final')])
    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        state.lightfall_level = burst_level
        effects = ActionEffects(damages=[DEFINITION.damage('burst', burst_level, 'final')])
        if member is not None and member.character.ascension >= 4:
            _gain_grimheart(state, effects, 'a4', f'{A4_NAME}：重置战技冷却并获得{GRIMHEART_TERM}')
        if not state.battle_managed:
            initial = C6_INITIAL_STACKS if cons >= 6 else 0
            state.lightfall_active = True
            state.lightfall_stacks = initial
            state.lightfall_stack_ready = True
            effects.state_events.append(StateEvent(
                source_id=ID, key='eula.lightfall', operation='refresh', duration=LIGHTFALL_DURATION,
            ))
            if cons >= 6:
                record_rule('c6', True, f'{C6_NAME}：{LIGHTFALL_TERM}初始获得能量层数', stacks=initial)
        record_rule('burst', True, f'施放{BURST_NAME}', lightfall_level=burst_level)
        return effects
    if key == 'lightfall_sword':
        burst_level = DEFINITION.action_level(request, 'combat3')
        effects = ActionEffects(damages=[DEFINITION.damage('lightfall_sword', burst_level, 'final')])
        if 'stacks' in params:
            stacks = params['stacks']
            if type(stacks) is not int or not 0 <= stacks <= LIGHTFALL_MAX_STACKS:
                raise ValueError(f'Eula lightfall stacks must be 0..{LIGHTFALL_MAX_STACKS}, got {stacks!r}')
            state.lightfall_detonate_stacks = stacks
        else:
            state.lightfall_detonate_stacks = min(LIGHTFALL_MAX_STACKS, state.lightfall_stacks)
            state.lightfall_active = False
            state.lightfall_stacks = 0
            state.lightfall_stack_ready = True
            effects.state_events.append(StateEvent(source_id=ID, key='eula.lightfall', operation='clear'))
        record_rule('burst', True, f'{LIGHTFALL_TERM}爆发', stacks=state.lightfall_detonate_stacks)
        return effects
    raise ValueError(f'Unknown Eula action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """冷酷之心：每层使优菈的防御力提高 30%（至多 60%）。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None or index != own_idx or not state.grimheart_stacks:
        return []
    return [_buff('grimheart', name=GRIMHEART_TERM, defense_percent=GRIMHEART_DEF_PER_STACK * state.grimheart_stacks)]


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """光降之剑按层数附加攻击力倍率；四命对生命值低于 50% 敌人提高光降之剑伤害 25%。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    if source.key == 'lightfall_sword' and state.lightfall_detonate_stacks > 0:
        level = DEFINITION.effective_level(resolution.skill, member.character, member.constellation) or source.level
        per_stack = DEFINITION.named_parameter('lightfall_stack_multiplier', level)
        addition = per_stack * state.lightfall_detonate_stacks * resolve_member_stats(request, own_idx)['attack']
        resolution.additive_base_damage += addition
        resolution.modifier_usages.append(BuffUsage(
            name=f'{LIGHTFALL_TERM}·能量层数', origin=origin('burst'), recipient_id=ID,
            values={'additive_base_damage': addition}, category='modifier',
        ))
    if source.key in ('lightfall_sword', 'shattered_lightfall_sword') and cons_of(member) >= 4:
        if state.c4_enemy_below_half:
            resolution.buffs.append(_buff('c4', name=C4_NAME, damage_bonus=C4_DAMAGE_BONUS))
            record_rule('c4', True, f'{C4_NAME}：敌人生命值低于 50%，{LIGHTFALL_TERM}伤害提高',
                        bonus=C4_DAMAGE_BONUS)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """点按战技命中获得冷酷之心；冰涡之剑命中降低物理与冰抗；光降之剑充能叠层（含六命 50% 额外层）。"""
    if not context.hit:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    cons = cons_of(member)

    if source.key == 'skill':
        if state.grimheart_icd_ready:
            state.grimheart_icd_ready = False
            effects.state_events.append(StateEvent(
                source_id=ID, key='eula.grimheart_icd', operation='refresh', duration=GRIMHEART_ICD,
            ))
            _gain_grimheart(state, effects, 'skill', f'{SKILL_NAME}点按命中获得{GRIMHEART_TERM}')
        else:
            record_rule('skill', False, f'{GRIMHEART_TERM}获取冷却中')

    if source.key == 'icewhirl_brand':
        level = DEFINITION.effective_level(resolution.skill, member.character, member.constellation) or source.level
        phys_shred = DEFINITION.named_parameter('physical_res_shred', level) * 100
        cryo_shred = DEFINITION.named_parameter('cryo_res_shred', level) * 100
        effects.applied_effects.append(AppliedEffect(
            effect_id='eula.res_shred', source_id=ID, target='enemy', duration=RES_SHRED_DURATION,
            origin=origin('skill_hold'),
            buff=_buff('skill_hold', name=f'{SKILL_NAME}·{ICEWHIRL_TERM}',
                       elemental_resistance_shred={'none': phys_shred, 'cryo': cryo_shred}),
        ))
        record_rule('skill_hold', True, f'{ICEWHIRL_TERM}命中降低物理与冰元素抗性',
                    physical_res_shred=phys_shred, cryo_res_shred=cryo_shred, duration=RES_SHRED_DURATION)

    if (
        state.lightfall_active
        and request.active_index == own_idx
        and source.key in LIGHTFALL_STACK_KEYS
        and resolution.skill.multiplier > 0
    ):
        if not state.lightfall_stack_ready:
            record_rule('burst', False, f'{LIGHTFALL_TERM}叠层间隔中')
            return
        state.lightfall_stack_ready = False
        effects.state_events.append(StateEvent(
            source_id=ID, key='eula.lightfall_stack_icd', operation='refresh', duration=LIGHTFALL_STACK_ICD,
        ))
        gained = 1
        hit_input = context.character_inputs.get(ID)
        extra = cons >= 6 and hit_input is not None and hit_input.c6_extra_stack
        if extra:
            gained = 2
        state.lightfall_stacks = min(LIGHTFALL_MAX_STACKS, state.lightfall_stacks + gained)
        record_rule('burst', True, f'{LIGHTFALL_TERM}积蓄能量', gained=gained, stacks=state.lightfall_stacks)
        if extra:
            record_rule('c6', True, f'{C6_NAME}：额外积蓄 1 层{LIGHTFALL_TERM}能量', stacks=state.lightfall_stacks)


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'grimheart':
        state.grimheart_stacks = 0
    elif window == 'grimheart_icd':
        state.grimheart_icd_ready = True
    elif window == 'lightfall':
        state.lightfall_active = False
        state.lightfall_stacks = 0
        state.lightfall_stack_ready = True
    elif window == 'lightfall_stack_icd':
        state.lightfall_stack_ready = True
    else:
        raise ValueError(f'Unknown Eula expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Eula expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
