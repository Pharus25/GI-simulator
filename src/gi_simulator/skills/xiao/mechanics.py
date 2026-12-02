"""魈：风轮两立、靖妖傩舞、降魔·平妖大圣、坏劫·国土碾尘与命座；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/xiao.json、constellations/xiao.json；时序按 gcsim。
突破三（攀爬体力）、空中施放位移与跳跃高度物理不模拟；单目标战斗下六命默认不触发，
显式接口与自定义输入可通过 ``XiaoInputs(plunge_targets=2)`` 声明多目标下落命中以验证六命。
"""
from enka.enums.gi import Element
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.health import settle_health
from gi_simulator.models.actions import ActionEffects, ActionRequest
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from .actions import NORMAL_KEYS
from .definition import (
    A1_MAX_STACKS,
    A1_NAME,
    A1_STEP_BONUS,
    A4_DURATION,
    A4_MAX_STACKS,
    A4_NAME,
    A4_STACK_BONUS,
    BURST_DURATION,
    BURST_NAME,
    C2_NAME,
    C2_OFF_FIELD_ER,
    C4_DEF_BONUS,
    C4_HP_THRESHOLD,
    C4_NAME,
    C6_DURATION,
    C6_MIN_TARGETS,
    C6_NAME,
    CHARACTER_ID,
    DEFINITION,
    MASK_TERM,
    SKILL_NAME,
)
from .models import XiaoInputs, XiaoState

ID = CHARACTER_ID
SOURCE = 'character:xiao'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
EXPIRY_KEYS = ('burst', 'a4', 'c6')
BURST_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> XiaoState | None:
    return request.character_states.get(ID)


def inputs_of(request: ActionRequest) -> XiaoInputs:
    value = request.character_inputs.get(ID)
    return value if isinstance(value, XiaoInputs) else XiaoInputs()


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def state_event(effects: ActionEffects, key: str, duration: float | None = None, operation: str = 'refresh') -> None:
    effects.state_events.append(StateEvent(source_id=ID, key=f'xiao.{key}', operation=operation, duration=duration))


def health_ratio(request: ActionRequest) -> float:
    health = request.health_states.get(ID)
    return 1.0 if health is None else health.current / health.maximum


def initialize_state(request: ActionRequest) -> None:
    idx, _ = owner(request)
    if idx is not None and ID not in request.character_states:
        request.character_states[ID] = XiaoState()


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'xiao collision param must be 0 or 1, got {value!r}')
    return bool(value)


def plunge_targets_param(params) -> int:
    value = params.get('targets', 1)
    if not isinstance(value, int) or isinstance(value, bool) or value < 1:
        raise ValueError(f'xiao targets param must be an integer >= 1, got {value!r}')
    return value


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """只读收集：靖妖傩舞伤害加成、突破一递增全伤、突破四战技增伤、二命后台充能、四命低血防御。"""
    state = state_of(request)
    own, member = owner(request)
    if member is None or index != own:
        return []
    result: list[Buff] = []
    if state is not None:
        if state.burst_active:
            bonus = DEFINITION.named_parameter('burst_damage_bonus', state.burst_level) * 100
            result.append(_buff('burst', name=MASK_TERM, damage_bonus=bonus, damage_types=BURST_DAMAGE_TYPES))
            if member.character.ascension >= 1 and state.a1_stacks > 0:
                result.append(_buff('a1', name=A1_NAME, damage_bonus=state.a1_stacks * A1_STEP_BONUS))
        if member.character.ascension >= 4 and state.a4_stacks > 0:
            result.append(_buff('a4', name=A4_NAME, damage_bonus=state.a4_stacks * A4_STACK_BONUS,
                                damage_types=('skill',)))
    cons = cons_of(member)
    if cons >= 2 and request.active_index != own:
        result.append(_buff('c2', name=C2_NAME, energy_recharge=C2_OFF_FIELD_ER))
    if cons >= 4 and health_ratio(request) < C4_HP_THRESHOLD / 100:
        result.append(_buff('c4', name=C4_NAME, defense_percent=C4_DEF_BONUS))
    return result


def gain_a4_stack(state: XiaoState, effects: ActionEffects | None = None) -> int:
    """突破四叠加一层（至多 3 层）并刷新 7 秒持续时间。"""
    state.a4_stacks = min(A4_MAX_STACKS, state.a4_stacks + 1)
    if effects is not None:
        state_event(effects, 'a4', A4_DURATION)
    record_rule('a4', True, f'{A4_NAME}：风轮两立伤害提高', stacks=state.a4_stacks,
                bonus=state.a4_stacks * A4_STACK_BONUS)
    return state.a4_stacks


def apply_burst_drain(request: ActionRequest, effects: ActionEffects):
    """靖妖傩舞每秒生命流失：扣除当前生命值的对应比例；未初始化生命状态时跳过。"""
    state = state_of(request)
    health = request.health_states.get(ID)
    if state is None or not state.burst_active or health is None:
        return []
    ratio = DEFINITION.named_parameter('burst_hp_drain', state.burst_level)
    cost = health.current * ratio
    if cost <= 0:
        return []
    events = settle_health(request, [HealthChange(source_id=ID, target_id=ID, amount=-cost, reason='drain')], effects)
    record_rule('burst', True, f'{BURST_NAME}：持续损失生命值', amount=cost, ratio=ratio)
    return events


def build_effects(request: ActionRequest) -> ActionEffects:
    key = request.action.key
    member = request.party[request.caster_index]
    state = request.character_states[ID]
    effects = ActionEffects()
    if key in NORMALS or key == 'charged_attack' or key in PLUNGES:
        level = DEFINITION.action_level(request, 'combat1')
        if key in NORMALS:
            damages = [DEFINITION.damage(comp, level, 'final') for comp in NORMALS[key]]
        elif key == 'charged_attack':
            damages = [DEFINITION.damage('charged_attack', level, 'final')]
        elif key in ('low_plunge', 'high_plunge'):
            plunge_targets_param(request.action.params)
            damages = []
            if plunge_collision_enabled(request.action.params):
                damages.append(DEFINITION.damage('plunge_collision', level, 'final'))
            damages.append(DEFINITION.damage(key, level, 'final'))
        else:
            damages = [DEFINITION.damage('plunge_collision', level, 'final')]
        if state.burst_active:
            # 夜叉傩面：普攻、重击与下落攻击转为风元素伤害，无法被附魔覆盖。
            damages = [d.model_copy(update={'element': Element.ANEMO}) for d in damages]
        effects.damages = damages
        return effects
    if key == 'skill':
        level = DEFINITION.action_level(request, 'combat2')
        effects.damages.append(DEFINITION.damage('skill', level, 'final'))
        record_rule('skill', True, f'施放{SKILL_NAME}', burst_active=state.burst_active, c6_free=state.c6_active)
        return effects
    if key == 'burst':
        level = DEFINITION.action_level(request, 'combat3')
        state.burst_active = True
        state.burst_level = level
        state.a1_stacks = 1 if member.character.ascension >= 1 else 0
        state_event(effects, 'burst', BURST_DURATION)
        record_rule('burst', True, f'进入{MASK_TERM}', burst_level=level, duration=BURST_DURATION)
        if state.a1_stacks:
            record_rule('a1', True, f'{A1_NAME}：获得初始伤害加成', stacks=state.a1_stacks, bonus=A1_STEP_BONUS)
        return effects
    if key == 'burst_drain':
        if not state.burst_active:
            raise ValueError('Bane of All Evil is not active')
        apply_burst_drain(request, effects)
        return effects
    raise ValueError(f'Unsupported Xiao action: {key}')


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """六命：靖妖傩舞状态下，低/高空下落攻击命中至少 2 个敌人时开启 1 秒无冷却窗口。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in ('low_plunge', 'high_plunge'):
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or cons_of(member) < 6 or not state.burst_active:
        return
    if state.c6_active:
        return
    params = getattr(request.action, 'params', {}) or {}
    targets = max(inputs_of(request).plunge_targets, plunge_targets_param(params))
    if targets < C6_MIN_TARGETS:
        record_rule('c6', False, f'{C6_NAME}：命中敌人数不足 {C6_MIN_TARGETS}', targets=targets)
        return
    state.c6_active = True
    state_event(effects, 'c6', C6_DURATION)
    record_rule('c6', True, f'{C6_NAME}：下落攻击命中至少 {C6_MIN_TARGETS} 名敌人，获得 1 次战技充能与无冷却窗口',
                targets=targets)


def after_action(request: ActionRequest, effects: ActionEffects) -> None:
    """显式接口：战技施放结束后叠加突破四（不影响本次战技伤害）。按帧战斗由适配器在第 15 帧处理。"""
    own, member = owner(request)
    state = state_of(request)
    if member is None or state is None or state.battle_managed:
        return
    if request.caster_index != own or getattr(request.action, 'key', None) != 'skill':
        return
    if member.character.ascension >= 4:
        gain_a4_stack(state, effects)


def end_burst(request: ActionRequest) -> ActionRequest:
    """显式接口：提前结束靖妖傩舞（如退场），清除夜叉傩面与突破一层数。"""
    updated = request.model_copy(deep=True)
    expire_in_place(updated, 'burst')
    return updated


def advance_a1(request: ActionRequest, steps: int = 1) -> ActionRequest:
    """显式接口：推进突破一每 3 秒一次的层数递增（最多至 5 层）。"""
    if steps < 0:
        raise ValueError(f'steps must be non-negative, got {steps!r}')
    updated = request.model_copy(deep=True)
    state = state_of(updated)
    _, member = owner(updated)
    if state is not None and member is not None and state.burst_active and member.character.ascension >= 1:
        state.a1_stacks = min(A1_MAX_STACKS, state.a1_stacks + steps)
    return updated


def expire_xiao(request: ActionRequest, key: str) -> ActionRequest:
    """显式接口：清除指定状态（burst / a4 / c6）。"""
    updated = request.model_copy(deep=True)
    expire_in_place(updated, key)
    return updated


def expire_in_place(request: ActionRequest, key: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if key == 'burst':
        state.burst_active = False
        state.a1_stacks = 0
    elif key == 'a4':
        state.a4_stacks = 0
    elif key == 'c6':
        state.c6_active = False
    else:
        raise ValueError(f'Unknown Xiao effect: {key}')
