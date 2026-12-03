"""神里绫人：神里流·镜花（泷廻鉴花、瞬水剑、浪闪、水影）、神里流·水囿（水花剑、普通攻击增伤）、
突破与命座规则；不推进时钟、不抽随机数。

规则来源：genshin-db ChineseSimplified/talents/kamisatoayato.json、constellations/kamisatoayato.json；
时序与水花剑单目标命中规则按 gcsim。
抗打断能力、重击体力消耗、水影嘲讽与突破三烹饪天赋不模拟（同 gcsim）。
一命（敌人生命值 ≤ 50%）无敌人生命值模型，由 ``KamisatoayatoState.c1_enemy_below_half`` 显式声明（默认关闭）。
"""
from gi_simulator.engine.action_log import emit_trace, register_buff_source
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models.actions import ActionEffects, ActionRequest, AppliedEffect, FollowupAction, PeriodicEffect
from gi_simulator.models.buffs import Buff
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.trace import BuffOrigin, BuffUsage
from .actions import NORMAL_KEYS, SHUNSUIKEN_STEPS
from .definition import (
    A1_INITIAL_STACKS,
    A1_NAME,
    A4_ENERGY_GAIN,
    A4_ENERGY_THRESHOLD,
    A4_NAME,
    BURST_BUFF_DURATION,
    BURST_BUFF_LINGER_FRAMES,
    BURST_NAME,
    BURST_START,
    BURST_TICK_COUNT,
    BURST_TICK_INTERVAL,
    C1_DAMAGE_BONUS,
    C1_NAME,
    C2_HP_BONUS,
    C2_MAX_STACKS,
    C2_MIN_STACKS,
    C2_NAME,
    C4_DURATION,
    C4_NAME,
    C6_EXTRA_STRIKES,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_ILLUSION_DELAY,
    DEFINITION,
    ILLUSION_TERM,
    MAX_ILLUSION_DELAY,
    NAMISEN_BASE_MAX,
    NAMISEN_STACK_ICD,
    NAMISEN_TERM,
    SHUNSUIKEN_TERM,
    SKILL_DURATION,
    SKILL_NAME,
    TAKIMEGURI_TERM,
)
from .models import KamisatoayatoState

ID = CHARACTER_ID
SOURCE = 'character:kamisatoayato'
NORMALS = {f'normal_attack_{step}': keys for step, keys in NORMAL_KEYS.items()}
SHUNSUIKEN_ACTIONS = {f'shunsuiken_normal_attack_{step}': key for step, key in SHUNSUIKEN_STEPS.items()}
SHUNSUIKEN_KEYS = frozenset(SHUNSUIKEN_STEPS.values())
PLUNGES = ('plunge_collision', 'low_plunge', 'high_plunge')
EXPIRY_KEYS = ('skill', 'namisen_icd', 'burst', 'c4')
# 水囿状态覆盖至最后一跳水花剑的普通攻击增伤到期。
BURST_STATE_SECONDS = (BURST_START + BURST_TICK_INTERVAL * (BURST_TICK_COUNT - 1) + BURST_BUFF_LINGER_FRAMES) / 60


def owner(request: ActionRequest):
    return next(((i, m) for i, m in enumerate(request.party) if m.character.id == ID), (None, None))


def cons_of(member) -> int:
    return constellation_level(member.character, member.constellation)


def state_of(request: ActionRequest) -> KamisatoayatoState | None:
    return request.character_states.get(ID)


def max_namisen_stacks(cons: int) -> int:
    return C2_MAX_STACKS if cons >= 2 else NAMISEN_BASE_MAX


def origin(rule: str) -> BuffOrigin:
    return BuffOrigin(source=SOURCE, mechanism_id=f'{SOURCE}.{rule}', owner_id=ID)


def _buff(rule: str, **values) -> Buff:
    return register_buff_source(Buff(**values), SOURCE, f'{SOURCE}.{rule}', owner_id=ID)


def record_rule(mechanism: str, triggered: bool, reason: str, **details) -> None:
    emit_trace('character_mechanism', SOURCE, reason, status='triggered' if triggered else 'skipped',
               mechanism_id=f'{SOURCE}.{mechanism}', owner_id=ID, **details)


def illusion_delay_frames(params) -> int:
    """解析水影破裂延迟帧数（默认 35，夹于 35～360 帧，同 gcsim）。"""
    raw = params.get('illusion_delay', DEFAULT_ILLUSION_DELAY)
    if type(raw) is not int or raw < 0:
        raise ValueError(f'kamisatoayato illusion_delay must be a non-negative integer, got {raw!r}')
    return min(MAX_ILLUSION_DELAY, max(DEFAULT_ILLUSION_DELAY, raw))


def plunge_collision_enabled(params) -> bool:
    value = params.get('collision', 0)
    if value not in (0, 1):
        raise ValueError(f'kamisatoayato collision param must be 0 or 1, got {value!r}')
    return bool(value)


def initialize_state(request: ActionRequest) -> None:
    _, member = owner(request)
    if member is None:
        return
    state = request.character_states.setdefault(ID, KamisatoayatoState())
    cons = cons_of(member)
    cap = max_namisen_stacks(cons)
    if state.namisen_stacks > cap:
        raise ValueError(f'Kamisato Ayato Namisen stacks exceed cap {cap} at C{cons}')
    if state.c4_active and cons < 4:
        raise ValueError('Kamisato Ayato C4 requires constellation 4')
    if state.c6_ready and cons < 6:
        raise ValueError('Kamisato Ayato C6 requires constellation 6')


def a4_energy_event(request: ActionRequest) -> EnergyEvent | None:
    """突破四：后台且元素能量低于 40 点时，每 1 秒为自己恢复 2 点元素能量。"""
    own_idx, member = owner(request)
    if own_idx is None or member is None or member.character.ascension < 4:
        return None
    if request.active_index == own_idx:
        return None
    equip = request.equipment_states.get(ID)
    energy = equip.energy if equip is not None and equip.energy is not None else 0.0
    if energy >= A4_ENERGY_THRESHOLD:
        return None
    record_rule('a4', True, f'{A4_NAME}：后台低能量恢复元素能量', amount=A4_ENERGY_GAIN, energy=energy)
    return EnergyEvent(kind='direct_energy', source_id=ID, target_id=ID, amount=A4_ENERGY_GAIN, reason=A4_NAME)


def bloomwater_tick(request: ActionRequest, effects: ActionEffects, state: KamisatoayatoState) -> None:
    """水花剑单跳：结算水花剑伤害，并立即为当时场上角色刷新 90 帧普通攻击增伤（gcsim）。"""
    if not state.burst_active:
        raise ValueError('Kamisato Art: Suiyuu is not active')
    state.burst_ticks += 1
    effects.damages.append(DEFINITION.damage('bloomwater_blade', state.burst_level, 'final'))
    bonus = DEFINITION.named_parameter('burst_normal_bonus', state.burst_level) * 100
    buff_effect = AppliedEffect(
        effect_id='kamisatoayato.burst_buff',
        source_id=ID,
        target='member',
        target_index=request.active_index,
        duration=BURST_BUFF_DURATION,
        origin=origin('burst_buff'),
        buff=_buff('burst_buff', name=BURST_NAME, damage_bonus=bonus, damage_types=['normal']),
    )
    # 领域增益在每跳开始（第 0 帧）立即施加并保留 90 帧，早于 38 帧后的水花剑命中（gcsim）。
    effects.applied_effects.append(buff_effect)
    effects.immediate_effects.append(buff_effect)
    record_rule('burst_buff', True, f'{BURST_NAME}：提高场上角色普通攻击伤害',
                bonus=bonus, target_index=request.active_index, duration=BURST_BUFF_DURATION)


def build_effects(request: ActionRequest) -> ActionEffects:
    action = request.action
    key, params = action.key, action.params
    _, member = owner(request)
    cons = cons_of(member) if member is not None else 0
    state = state_of(request)
    if state is None:
        state = KamisatoayatoState()
        request.character_states[ID] = state

    if key in NORMALS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage(name, level, 'final') for name in NORMALS[key]])

    if key in SHUNSUIKEN_ACTIONS:
        if not state.skill_active:
            raise ValueError(f'{key} requires {TAKIMEGURI_TERM} state')
        level = DEFINITION.action_level(request, 'combat2')
        state.skill_level = level
        return ActionEffects(damages=[DEFINITION.damage(SHUNSUIKEN_ACTIONS[key], level, 'final')])

    if key == 'charged_attack':
        if state.skill_active:
            raise ValueError(f'Cannot use charged_attack during {TAKIMEGURI_TERM}')
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[DEFINITION.damage('charged_attack', level, 'final')])

    if key in PLUNGES:
        if state.skill_active:
            raise ValueError(f'Cannot use {key} during {TAKIMEGURI_TERM}')
        level = DEFINITION.action_level(request, 'combat1')
        if key in ('low_plunge', 'high_plunge') and plunge_collision_enabled(params):
            return ActionEffects(damages=[
                DEFINITION.damage('plunge_collision', level, 'final'),
                DEFINITION.damage(key, level, 'final'),
            ])
        return ActionEffects(damages=[DEFINITION.damage(key, level, 'final')])

    if key == 'skill':
        delay = illusion_delay_frames(params)
        skill_level = DEFINITION.action_level(request, 'combat2')
        state.skill_active = True
        state.skill_level = skill_level
        state.namisen_icd_ready = True
        initial_stacks = A1_INITIAL_STACKS if member is not None and member.character.ascension >= 1 else 0
        state.namisen_stacks = initial_stacks
        state.c6_ready = cons >= 6
        effects = ActionEffects(
            state_events=[StateEvent(
                source_id=ID, key='kamisatoayato.skill', operation='refresh', duration=SKILL_DURATION,
            )],
            followups=[FollowupAction(
                source_id=ID, reason=ILLUSION_TERM, phase='after_cast',
                skill=DEFINITION.damage('water_illusion', skill_level, 'final'),
            )],
        )
        record_rule('skill', True, f'施放{SKILL_NAME}，进入{TAKIMEGURI_TERM}状态',
                    duration=SKILL_DURATION, illusion_delay=delay)
        if initial_stacks:
            record_rule('a1', True, f'{A1_NAME}：施放{SKILL_NAME}获得{NAMISEN_TERM}', stacks=initial_stacks)
        return effects

    if key == 'burst':
        burst_level = DEFINITION.action_level(request, 'combat3')
        state.burst_active = True
        state.burst_level = burst_level
        state.burst_ticks = 0
        effects = ActionEffects(
            state_events=[StateEvent(
                source_id=ID, key='kamisatoayato.burst', operation='refresh', duration=BURST_STATE_SECONDS,
            )],
            periodic_effects=[PeriodicEffect(
                effect_id='kamisatoayato.burst',
                source_id=ID,
                name=BURST_NAME,
                target='enemy',
                duration=(BURST_START + BURST_TICK_INTERVAL * BURST_TICK_COUNT) / 60,
                snapshot=True,
                action=DEFINITION.action('bloomwater_tick', burst_level, 'final'),
            )],
        )
        if cons >= 4:
            state.c4_active = True
            effects.state_events.append(StateEvent(
                source_id=ID, key='kamisatoayato.c4', operation='refresh', duration=C4_DURATION,
            ))
            record_rule('c4', True, f'{C4_NAME}：全队普通攻击攻击速度提升', duration=C4_DURATION)
        record_rule('burst', True, f'施放{BURST_NAME}，展开清净之园囿', level=burst_level)
        return effects

    if key == 'bloomwater_tick':
        effects = ActionEffects()
        bloomwater_tick(request, effects, state)
        return effects

    raise ValueError(f'Unknown Kamisato Ayato action {key!r}')


def collect_buffs(request: ActionRequest, index: int) -> list[Buff]:
    """二命：处于泷廻鉴花状态且至少拥有 3 层浪闪时，神里绫人生命值上限提升 50%。"""
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None or index != own_idx:
        return []
    if cons_of(member) >= 2 and state.skill_active and state.namisen_stacks >= C2_MIN_STACKS:
        return [_buff('c2', name=C2_NAME, hp_percent=C2_HP_BONUS)]
    return []


def before_hit(request: ActionRequest, resolution, context, effects: ActionEffects) -> None:
    """浪闪为瞬水剑按生命值上限附加基础伤害（不影响六命额外瞬水剑）；一命对 ≤50% 血量敌人 +40% 瞬水剑增伤。"""
    source = resolution.skill.source
    if source is None or source.character_id != ID:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return

    if source.key in SHUNSUIKEN_KEYS:
        hit_input = context.character_inputs.get(ID)
        if hit_input is not None and hit_input.namisen_stacks is not None:
            stacks = hit_input.namisen_stacks
        else:
            stacks = state.namisen_stacks if state.skill_active else 0
        if stacks > 0:
            level = DEFINITION.effective_level(resolution.skill, member.character, member.constellation) or state.skill_level
            hp_ratio = DEFINITION.named_parameter('namisen_hp_ratio', level)
            max_hp = resolve_member_stats(request, own_idx)['hp']
            addition = max_hp * hp_ratio * stacks
            resolution.additive_base_damage += addition
            resolution.modifier_usages.append(BuffUsage(
                name=NAMISEN_TERM, origin=origin('namisen'), recipient_id=ID,
                values={'additive_base_damage': addition}, category='modifier',
            ))
            record_rule('namisen', True, f'{NAMISEN_TERM}提升{SHUNSUIKEN_TERM}伤害',
                        stacks=stacks, addition=addition)

    if source.key in (*SHUNSUIKEN_KEYS, 'c6_shunsuiken') and cons_of(member) >= 1 and state.c1_enemy_below_half:
        resolution.buffs.append(_buff('c1', name=C1_NAME, damage_bonus=C1_DAMAGE_BONUS))
        record_rule('c1', True, f'{C1_NAME}：敌人生命值低于或等于 50%，{SHUNSUIKEN_TERM}伤害提升',
                    bonus=C1_DAMAGE_BONUS)


def after_hit(request: ActionRequest, resolution, context, effects: ActionEffects, health_events) -> None:
    """瞬水剑命中叠加浪闪；六命在施放战技后的首次瞬水剑命中触发 2 次额外瞬水剑攻击。"""
    if not context.hit:
        return
    source = resolution.skill.source
    if source is None or source.character_id != ID or source.key not in SHUNSUIKEN_KEYS:
        return
    own_idx, member = owner(request)
    state = state_of(request)
    if own_idx is None or member is None or state is None:
        return
    cons = cons_of(member)

    if state.skill_active:
        if state.namisen_icd_ready:
            state.namisen_icd_ready = False
            effects.state_events.append(StateEvent(
                source_id=ID, key='kamisatoayato.namisen_icd', operation='refresh', duration=NAMISEN_STACK_ICD,
            ))
            cap = max_namisen_stacks(cons)
            if state.namisen_stacks < cap:
                state.namisen_stacks += 1
                record_rule('namisen', True, f'{SHUNSUIKEN_TERM}命中获得{NAMISEN_TERM}',
                            stacks=state.namisen_stacks)
        else:
            record_rule('namisen', False, f'{NAMISEN_TERM}叠层间隔中')

    if cons >= 6 and state.c6_ready and request.active_index == own_idx:
        state.c6_ready = False
        extra = DEFINITION.damage('c6_shunsuiken', 1, 'final')
        for _ in range(C6_EXTRA_STRIKES):
            effects.followups.append(FollowupAction(
                source_id=ID, reason=C6_NAME, phase='after_hit', skill=extra,
            ))
        record_rule('c6', True, f'{C6_NAME}：触发 {C6_EXTRA_STRIKES} 次额外{SHUNSUIKEN_TERM}攻击')


def after_damage_phase(request: ActionRequest, effects: ActionEffects) -> None:
    """突破一：水影破裂后（无论是否命中），处于泷廻鉴花状态的神里绫人获得上限层数的浪闪。"""
    if not any(skill.source is not None and skill.source.character_id == ID and skill.source.key == 'water_illusion'
               for skill in effects.damages):
        return
    _, member = owner(request)
    state = state_of(request)
    if member is None or state is None or member.character.ascension < 1 or not state.skill_active:
        return
    cap = max_namisen_stacks(cons_of(member))
    state.namisen_stacks = cap
    record_rule('a1', True, f'{A1_NAME}：{ILLUSION_TERM}破裂，{NAMISEN_TERM}叠至上限', stacks=cap)


def exit_skill(state: KamisatoayatoState) -> None:
    state.skill_active = False
    state.namisen_stacks = 0
    state.namisen_icd_ready = True
    state.c6_ready = False


def expire_in_place(request: ActionRequest, window: str) -> None:
    state = state_of(request)
    if state is None:
        return
    if window == 'skill':
        exit_skill(state)
    elif window == 'namisen_icd':
        state.namisen_icd_ready = True
    elif window == 'burst':
        state.burst_active = False
        state.burst_ticks = 0
    elif window == 'c4':
        state.c4_active = False
    else:
        raise ValueError(f'Unknown Kamisato Ayato expiry window {window!r}')


def expire(request: ActionRequest, window: str) -> ActionRequest:
    if window not in EXPIRY_KEYS:
        raise ValueError(f'Unknown Kamisato Ayato expiry window {window!r}')
    updated = request.model_copy(deep=True)
    expire_in_place(updated, window)
    return updated
